"""Single-process run orchestration; immutable commits are the recovery ledger."""
from collections import Counter
from contextlib import ExitStack
from .execution_backend import ExecutionBackendConfig
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import os
import re
import sqlite3
import subprocess
import time
from .dataset_schema import adapt_sample, dataset_schema, deterministic_split, SOFTWARE_VERSION, SCHEMA_VERSION
from .parquet_writer import StreamingParquetWriter, StorageIntegrityError, exclusive_lock, atomic_json, read_json, read_commit, ensure_directory, fsync_directory
from .random_generator import SamplingConfig, generate_sample, canonical_json
from .targeted_generator import TargetedSamplingConfig, generate_targeted_sample
from .slocc_classifier import classify_generated_sample
from .observables import compute_pauli_expectations, pauli_specification


def validate_run_config(config: dict) -> dict:
    """JSON configuration, explicit finite request budgets; no production row cap."""
    config=json.loads(canonical_json(config))
    required={'master_seed','jobs','rows_per_batch','rows_per_shard','row_group_size','split_proportions'}
    if 'execution_backend' in config:
        config['execution_backend']=ExecutionBackendConfig(**config['execution_backend']).to_record()
        required.add('execution_backend')
    if set(config)!=required: raise ValueError(f'Configuration fields must be {sorted(required)}')
    if type(config['master_seed']) is not int or not 0<=config['master_seed']<2**64: raise ValueError('Invalid master seed')
    for key in ('rows_per_batch','rows_per_shard','row_group_size'):
        if type(config[key]) is not int or config[key]<=0: raise ValueError('Invalid storage size')
    deterministic_split('validation',config['split_proportions'])
    if not config['jobs']: raise ValueError('At least one job required')
    ids=set(); domains=[]
    for job in config['jobs']:
        job.setdefault('index_step',1)
        if set(job)!={'job_id','engine','config','count','start_index','max_requests','index_step'}: raise ValueError('Invalid job fields')
        if not isinstance(job['job_id'],str) or not re.fullmatch(r'[A-Za-z0-9_-]+',job['job_id']) or job['job_id'] in ids: raise ValueError('Invalid/duplicate job ID')
        ids.add(job['job_id'])
        if job['engine'] not in ('exploratory','targeted'): raise ValueError('Unknown engine')
        cls=SamplingConfig if job['engine']=='exploratory' else TargetedSamplingConfig
        cfg=cls(**job['config']); job['config']=cfg.to_record()
        for key in ('count','start_index','max_requests','index_step'):
            if type(job[key]) is not int or job[key]<0: raise ValueError('Nonnegative integer work bounds required')
        if job['index_step']<1: raise ValueError('Positive index_step required')
        if job['max_requests']<job['count'] or job['start_index']+max(0,job['max_requests']-1)*job['index_step']>=2**64: raise ValueError('Invalid request budget')
        if job['engine']=='exploratory' and job['count']!=job['max_requests']: raise ValueError('Exploratory count is attempted indices')
        lo,hi=job['start_index'],job['start_index']+job['max_requests']*job['index_step']
        for digest,a,b in domains:
            if digest==cfg.digest and max(a,lo)<min(b,hi): raise ValueError('Overlapping sample identity domains')
        domains.append((cfg.digest,lo,hi))
    return config


_SOURCE_ROOT = Path(__file__).resolve().parent


def source_digest() -> str:
    """Deterministic fingerprint of the package's own Python sources.

    Hashes the sorted direct ``*.py`` files of ``xpookynet_slocc`` only:
    the files whose change invalidates a recorded generation snapshot.
    Subdirectories (examples/), configuration, tests, documentation, generated
    output directories, virtual environments and caches are deliberately
    excluded so the fingerprint describes source identity, not the runtime
    workspace. Stable across machines when these files are identical.
    """
    digest = sha256()
    for path in sorted(_SOURCE_ROOT.glob('*.py')):
        digest.update(path.name.encode()); digest.update(path.read_bytes())
    return digest.hexdigest()


def _git_run(args: list[str], cwd: Path) -> subprocess.CompletedProcess | None:
    """Run a git command; None when git is unavailable or not a repository."""
    try:
        return subprocess.run(['git'] + args, cwd=str(cwd), capture_output=True,
                              text=True)
    except (OSError, FileNotFoundError):
        return None


def _git_repo_root() -> Path | None:
    """Return the repository root if the source tree lives inside Git."""
    result = _git_run(['rev-parse', '--show-toplevel'], _SOURCE_ROOT)
    if result is None or result.returncode != 0:
        return None
    return Path(result.stdout.strip())


def git_provenance() -> dict:
    """Git revision and working-tree state, never silently fabricated.

    Returns ``code_revision`` (HEAD commit hash or None when unavailable),
    ``code_revision_note`` describing the detection outcome, ``git_dirty``
    (working tree modified), ``git_tracked_modified`` (tracked paths with
    unstaged/staged changes) and ``git_untracked`` (untracked paths).

    An unavailable Git revision is recorded as None with an explicit note; it
    is never treated as a matching revision.
    """
    result = {'code_revision': None,
              'code_revision_note': 'no Git repository detected at the source tree',
              'git_dirty': False,
              'git_tracked_modified': [],
              'git_untracked': []}
    root = _git_repo_root()
    if root is None:
        return result
    head = _git_run(['rev-parse', 'HEAD'], root)
    if head is None or head.returncode != 0 or not head.stdout.strip():
        result['code_revision_note'] = 'Git repository detected but HEAD revision unavailable'
        return result
    result['code_revision'] = head.stdout.strip()
    status = _git_run(['status', '--porcelain', '--untracked-files=all'], root)
    if status is None or status.returncode != 0:
        result['code_revision_note'] = f'HEAD {result["code_revision"]}; working-tree state unreadable'
        return result
    tracked_modified: list[str] = []
    untracked: list[str] = []
    for line in status.stdout.splitlines():
        if not line:
            continue
        xy, path = line[:2], line[3:]
        if xy == '??':
            untracked.append(path)
        elif xy.strip():
            tracked_modified.append(path)
    dirty = bool(tracked_modified or untracked)
    result['git_dirty'] = dirty
    result['git_tracked_modified'] = tracked_modified
    result['git_untracked'] = untracked
    if dirty:
        result['code_revision_note'] = (f'HEAD {result["code_revision"]}; '
                                        'working tree dirty (tracked modifications '
                                        f'{len(tracked_modified)}, untracked {len(untracked)})')
    else:
        result['code_revision_note'] = f'HEAD {result["code_revision"]}; working tree clean'
    return result


def environment() -> dict:
    """Runtime environment fingerprint.

    Distinguishes source identity (``source_sha256``), Git revision and
    working-tree state, dependency versions and the storage software version.
    """
    git = git_provenance()
    return {'python': platform.python_version(),
            **{name: version(name) for name in ('numpy', 'qiskit', 'pyarrow')},
            'software_version': SOFTWARE_VERSION,
            'source_sha256': source_digest(),
            **git}


def publish_manifest(path: Path, manifest: dict) -> None:
    manifest.pop('manifest_sha256',None)
    manifest['manifest_sha256']=sha256(canonical_json(manifest).encode()).hexdigest()
    atomic_json(path,manifest)


def export_rejection_diagnostics(root: Path) -> None:
    """Derived JSONL projection; commit evidence remains the durable authority."""
    directory=root/'diagnostics'; ensure_directory(directory)
    tmp=directory/'.rejected_attempts.tmp'
    with tmp.open('w') as stream:
        for path in sorted(root.glob('*/*q/shard-*.commit.json')):
            for unit in read_commit(path)['work_units']:
                for diagnostic in unit['rejected_diagnostics']:
                    stream.write(canonical_json({'work_id':unit['work_id'],'sample_id':unit['sample_id'],
                        'configuration_job':unit['job_id'],'sample_index':unit['sample_index'],
                        'diagnostic':diagnostic})+'\n')
        stream.flush(); os.fsync(stream.fileno())
    os.replace(tmp,directory/'rejected_attempts.jsonl'); fsync_directory(directory)


def _scan(root: Path, db, config: dict) -> dict:
    """Rebuild disposable disk work index and aggregate manifest from commits."""
    db.execute('DELETE FROM work')
    counts={key:Counter() for key in ('classes','engines','families','rejection_reasons')}
    shards=[]; commits=[]; jobs={j['job_id']:{'requests':0,'accepted':0,'rejected_attempts':0,'attempts':0} for j in config['jobs']}
    for commit in sorted(root.glob('*/*q/shard-*.commit.json')):
        entry=read_commit(commit)
        commits.append({'path':str(commit.relative_to(root)),'sha256':entry['entry_sha256']})
        if entry['filename']:
            shards.append({'path':str(commit.parent.relative_to(root)/entry['filename']),
                           **{k:entry[k] for k in ('rows','sha256','bytes')},'commit':str(commit.relative_to(root))})
        accepted=0
        for unit in entry['work_units']:
            try: db.execute('INSERT INTO work VALUES (?,?,?,?)',(unit['work_id'],unit['job_id'],str(unit['sample_index']),int(unit['accepted'])))
            except sqlite3.IntegrityError as exc: raise StorageIntegrityError('DUPLICATE_WORK_UNIT') from exc
            if unit['job_id'] not in jobs: raise StorageIntegrityError('UNKNOWN_JOB_IN_COMMIT')
            stats=jobs[unit['job_id']]; stats['requests']+=1; stats['accepted']+=int(unit['accepted']); stats['attempts']+=unit['attempts']; stats['rejected_attempts']+=unit['rejected_attempts']
            counts['rejection_reasons'].update(unit['rejection_reasons'])
            if unit['accepted']:
                accepted+=1; counts['classes'][unit['verified_class']]+=1; counts['engines'][unit['engine']]+=1
                if unit['family']: counts['families'][unit['family']]+=1
        if accepted!=entry['rows']: raise StorageIntegrityError('WORK_SHARD_ROW_MISMATCH')
    db.commit()
    return {'jobs':jobs,'shards':shards,'commits':commits,**{k:dict(v) for k,v in counts.items()},
            'committed_samples':sum(s['accepted'] for s in jobs.values()),
            'accepted_attempts':sum(s['accepted'] for s in jobs.values()),
            'rejected_attempts':sum(s['rejected_attempts'] for s in jobs.values()),
            'attempts':sum(s['attempts'] for s in jobs.values())}


def _generate(job,seed,index,timings):
    start=time.perf_counter()
    backend=ExecutionBackendConfig(**job.get('_execution_backend',{}))
    if job['engine']=='targeted':
        sample=generate_targeted_sample(TargetedSamplingConfig(**job['config']),seed,index,observables_backend=backend.observables_backend)
        timings['targeted_combined_seconds']+=time.perf_counter()-start
        classification,reference=sample.classification,sample.pauli_reference
        accepted=sample.accepted
        attempts=sample.record['attempt_counts']
        reasons=attempts['rejection_reasons']; history=[h for h in sample.record['attempt_history'] if h['status']=='REJECTED']
    else:
        sample=generate_sample(SamplingConfig(**job['config']),seed,index)
        timings['exploratory_generation_seconds']+=time.perf_counter()-start
        start=time.perf_counter(); classification=classify_generated_sample(sample)
        timings['exploratory_classification_seconds']+=time.perf_counter()-start
        start=time.perf_counter()
        reference=backend.observable_function(sample.statevector) if classification.validation_status=='ACCEPTED' else None
        timings['exploratory_pauli_seconds']+=time.perf_counter()-start
        accepted=reference is not None and reference.validation_status=='VALIDATED'
        reason=classification.rejection_reason if reference is None else reference.rejection_reason
        reasons={} if accepted else {reason:1}
        attempts={'attempted':1,'rejected':int(not accepted)}
        history=[] if accepted else [{'attempt_index':None,'reason':reason,'classification':classification.to_record()}]
    return sample,classification,reference,accepted,attempts,reasons,history


def run_dataset(config: dict, output_dir, run_id: str, *, resume=False, dry_run=False,
                fault=None, stop_after_commits: int | None = None) -> dict:
    """Run finite work requests, resume committed units, return atomic manifest.

    stop_after_commits is a controlled interruption facility, never marks complete.
    A targeted job count is an accepted quota; max_requests is its explicit bounded
    outer budget, in addition to the generator's per-request attempt budget.
    """
    config=validate_run_config(config)
    if not re.fullmatch(r'[A-Za-z0-9_-]+',run_id): raise ValueError('Unsafe run ID')
    digest=sha256(canonical_json(config).encode()).hexdigest()
    if dry_run: return {'valid':True,'configuration_hash':digest,'configuration':config}
    root=Path(output_dir)/run_id
    if root.exists() and not resume: raise FileExistsError('Run already exists; explicit resume required')
    ensure_directory(root)
    fault=fault or (lambda stage:None)
    timings=Counter(); started=time.perf_counter(); commits=0
    with exclusive_lock(root/'.run.lock'):
        manifest_path=root/'manifest.json'
        if manifest_path.exists():
            manifest=read_json(manifest_path)
            recorded_digest=manifest.get('manifest_sha256')
            if recorded_digest!=sha256(canonical_json({k:v for k,v in manifest.items() if k!='manifest_sha256'}).encode()).hexdigest():
                raise StorageIntegrityError('MANIFEST_DIGEST_MISMATCH')
            if manifest.get('manifest_version')!='slocc_manifest_v1' or manifest.get('run_id')!=run_id: raise StorageIntegrityError('INVALID_MANIFEST')
            if sha256(canonical_json(manifest['configuration']).encode()).hexdigest()!=manifest.get('configuration_hash'): raise StorageIntegrityError('MANIFEST_CONFIGURATION_CORRUPT')
            if manifest['configuration_hash']!=digest or manifest['environment']!=environment(): raise StorageIntegrityError('INCOMPATIBLE_RESUME')
        else:
            if any(root.glob('*/*q/*.commit.json')): raise StorageIntegrityError('MISSING_MANIFEST')
            manifest={'manifest_version':'slocc_manifest_v1','run_id':run_id,'configuration_hash':digest,'configuration':config,
                'environment':environment(),'execution_backend':ExecutionBackendConfig(**config.get('execution_backend',{})).provenance(),'generator_versions':['exploratory_v1','targeted_v1'],'classifier_version':'pure_slocc_v1','certificate_policy':'preserved attached audit evidence; W_ROTATION_TEMPLATE_V1 and existing circuit/reference types','schema_version':SCHEMA_VERSION,'observable_specifications':{str(n):pauli_specification(n).to_record() for n in (2,3)},
                'expected_work':{'exploratory_requests':sum(j['count'] for j in config['jobs'] if j['engine']=='exploratory'), 'targeted_accepted_quota':sum(j['count'] for j in config['jobs'] if j['engine']=='targeted'), 'maximum_requests':sum(j['max_requests'] for j in config['jobs'])},
                'split_policy':{'version':'slocc_split_v1','proportions':config['split_proportions'],'default_group':'sample_id; explicit lineage supported by adapter'},
                'started_utc':datetime.now(timezone.utc).isoformat(),'status':'RUNNING'}
            publish_manifest(manifest_path,manifest)
        with ExitStack() as writer_stack:
            writers={}
            for engine,n in sorted({(j['engine'],j['config']['n_qubits']) for j in config['jobs']}):
                writers[engine,n]=writer_stack.enter_context(StreamingParquetWriter(root/engine/f'{n}q',dataset_schema(n),rows_per_batch=config['rows_per_batch'],rows_per_shard=config['rows_per_shard'],row_group_size=config['row_group_size'],fault=fault))
            db=sqlite3.connect(root/'.work.sqlite')
            try:
                db.execute('CREATE TABLE IF NOT EXISTS work (work_id TEXT PRIMARY KEY, job_id TEXT, sample_index TEXT, accepted INTEGER)')
                recovered=_scan(root,db,config)
                recovered_commits={c['path']:c['sha256'] for c in recovered['commits']}
                if any(recovered_commits.get(c['path'])!=c['sha256'] for c in manifest.get('commits',[])):
                    raise StorageIntegrityError('COMMITTED_WORK_MISSING_OR_CHANGED')
                manifest.update(recovered); manifest['status']='RUNNING'; publish_manifest(manifest_path,manifest)
                for job in config['jobs']:
                    n=job['config']['n_qubits']; stats=manifest['jobs'][job['job_id']]
                    accepted_count=stats['accepted']; pending=[]
                    writer=writers[job['engine'],n]
                    for offset in range(job['max_requests']):
                        index=job['start_index']+offset*job['index_step']
                        if job['engine']=='targeted' and accepted_count>=job['count']: break
                        work_id=f"{job['job_id']}:{index}"
                        if db.execute('SELECT 1 FROM work WHERE work_id=?',(work_id,)).fetchone(): continue
                        sample,c,p,accepted,attempts,reasons,history=_generate({**job,'_execution_backend':config.get('execution_backend',{})},config['master_seed'],index,timings)
                        slot=accepted_count if job['engine']=='targeted' else None
                        if accepted:
                            t=time.perf_counter(); row=adapt_sample(sample,c,p,run_id=run_id,split_proportions=config['split_proportions']); timings['adapter_seconds']+=time.perf_counter()-t
                            t=time.perf_counter(); writer.write_record(row); timings['writer_seconds']+=time.perf_counter()-t
                            accepted_count+=1
                        pending.append({'work_id':work_id,'job_id':job['job_id'],'sample_index':index,'requested_slot':slot,
                            'sample_id':sample.record['sample_id'],'accepted':accepted,'attempts':attempts['attempted'],
                            'rejected_attempts':attempts['rejected'],'rejection_reasons':reasons,'rejected_diagnostics':history,
                            'verified_class':c.verified_slocc_class if accepted else None,'engine':job['engine'],'family':sample.record.get('family')})
                        if len(pending)==config['rows_per_shard'] or offset==job['max_requests']-1 or (job['engine']=='targeted' and accepted_count>=job['count']):
                            t=time.perf_counter(); writer.commit(pending); timings['writer_seconds']+=time.perf_counter()-t; pending=[]; commits+=1
                            fault('before_manifest_update')
                            manifest.update(_scan(root,db,config)); publish_manifest(manifest_path,manifest)
                            if stop_after_commits is not None and commits>=stop_after_commits:
                                manifest['status']='INTERRUPTED'; manifest['last_execution_timings']=dict(timings); publish_manifest(manifest_path,manifest); export_rejection_diagnostics(root); return manifest
                    if pending: raise RuntimeError('Uncommitted work must not escape job')
                manifest.update(_scan(root,db,config))
                complete=all((manifest['jobs'][j['job_id']]['accepted']>=j['count'] if j['engine']=='targeted' else manifest['jobs'][j['job_id']]['requests']==j['count']) for j in config['jobs'])
                manifest['status']='COMPLETE' if complete else 'BUDGET_EXHAUSTED'
                timings['end_to_end_seconds']=time.perf_counter()-started
                manifest['last_execution_timings']=dict(timings)
                manifest['completed_utc']=datetime.now(timezone.utc).isoformat() if complete else None
                publish_manifest(manifest_path,manifest)
                export_rejection_diagnostics(root)
                return manifest
            finally: db.close()
