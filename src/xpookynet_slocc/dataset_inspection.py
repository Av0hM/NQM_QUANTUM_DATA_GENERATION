"""Read-only verification for any configured run, including small partial-class jobs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile
import pyarrow.parquet as pq
from .dataset_pipeline import validate_run_config, _scan
from .dataset_schema import dataset_schema, validate_record, SCHEMA_VERSION
from .observables import pauli_specification
from .parquet_writer import read_commit, file_sha256, StorageIntegrityError
from .random_generator import canonical_json, SamplingConfig
from .targeted_generator import TargetedSamplingConfig


def inspect_dataset(root) -> dict:
    """Manifest summary only; never implies that scientific verification ran."""
    root=Path(root); manifest=json.loads((root/'manifest.json').read_text())
    return {'verification':'NOT_PERFORMED', 'manifest':manifest,
            'disk_bytes':sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),
            'shard_count':len(manifest.get('shards',[]))}


def verify_dataset(root) -> dict:
    """Validate committed evidence in disposable SQLite; never resume/mutate a run."""
    root=Path(root).resolve(); m=inspect_dataset(root)['manifest']
    def require(condition,reason):
        if not condition: raise StorageIntegrityError(reason)
    require(m.get('manifest_sha256')==sha256(canonical_json({k:v for k,v in m.items() if k!='manifest_sha256'}).encode()).hexdigest(),'MANIFEST_DIGEST_MISMATCH')
    require(m.get('manifest_version')=='slocc_manifest_v1' and m.get('schema_version')==SCHEMA_VERSION,'UNSUPPORTED_MANIFEST_OR_SCHEMA')
    require(m.get('observable_specifications')=={str(n):pauli_specification(n).to_record() for n in (2,3)},'MANIFEST_OBSERVABLE_ORDERING_MISMATCH')
    cfg=validate_run_config(m['configuration'])
    require(m['configuration_hash']==sha256(canonical_json(cfg).encode()).hexdigest(),'CONFIGURATION_DIGEST_MISMATCH')
    require(m['status']=='COMPLETE','RUN_NOT_COMPLETE_RESUME_FIRST')
    require(not list(root.glob('*/*q/*.intent.json')) and not list(root.glob('*/*q/.shard-*.tmp')),'UNRECONCILED_TRANSACTION')
    jobs={j['job_id']:j for j in cfg['jobs']}
    config_digests={key:(SamplingConfig(**j['config']).digest if j['engine']=='exploratory' else TargetedSamplingConfig(**j['config']).digest) for key,j in jobs.items()}
    rows=0; classes=Counter()
    with tempfile.TemporaryDirectory(prefix='slocc-verify-') as tmp:
        db=sqlite3.connect(Path(tmp)/'verify.sqlite')
        db.execute('CREATE TABLE work(work_id TEXT PRIMARY KEY,job_id TEXT,sample_index TEXT,accepted INT)')
        recovered=_scan(root,db,cfg)
        for key,value in recovered.items():require(m.get(key)==value,'MANIFEST_'+key.upper()+'_MISMATCH')
        db.execute('CREATE TABLE samples(id TEXT PRIMARY KEY,digest TEXT)')
        db.execute('CREATE TABLE rejects(v TEXT PRIMARY KEY)')
        declared={s['path'] for s in m['shards']}
        require(declared=={str(p.relative_to(root)) for p in root.glob('*/*q/*.parquet')},'SHARD_CATALOG_MISMATCH')
        for c in m['commits']:
            path=(root/c['path']).resolve();require(path.is_relative_to(root),'UNSAFE_COMMIT_PATH')
            entry=read_commit(path);require(entry['entry_sha256']==c['sha256'],'COMMIT_DIGEST_MISMATCH')
            accepted={}
            for u in entry['work_units']:
                j=jobs[u['job_id']]
                require(u['work_id']==f"{u['job_id']}:{u['sample_index']}" and u['engine']==j['engine'],'WORK_IDENTITY_MISMATCH')
                offset=u['sample_index']-j['start_index'];step=j.get('index_step',1)
                require(offset>=0 and offset%step==0 and offset//step<j['max_requests'],'WORK_INDEX_OUT_OF_RANGE')
                require(u['attempts']==int(u['accepted'])+u['rejected_attempts'] and sum(u['rejection_reasons'].values())==u['rejected_attempts'],'ATTEMPT_ACCOUNTING')
                require(len(u['rejected_diagnostics'])==u['rejected_attempts'],'REJECTION_EVIDENCE_MISMATCH')
                for d in u['rejected_diagnostics']:
                    db.execute('INSERT INTO rejects VALUES (?)',(canonical_json({'work_id':u['work_id'],'sample_id':u['sample_id'],'configuration_job':u['job_id'],'sample_index':u['sample_index'],'diagnostic':d}),))
                if u['accepted']:accepted[u['sample_id']]=u
            if not entry['filename']:require(not accepted,'MISSING_ACCEPTED_PAYLOAD');continue
            shard=(path.parent/entry['filename']).resolve();require(shard.parent==path.parent,'UNSAFE_SHARD_PATH')
            require(file_sha256(shard)==entry['sha256'] and shard.stat().st_size==entry['bytes'],'SHARD_CHECKSUM_MISMATCH')
            n=int(path.parent.name[0]);file=pq.ParquetFile(shard)
            require(file.metadata.num_rows==entry['rows'] and file.schema_arrow.equals(dataset_schema(n),check_metadata=True),'SCHEMA_OR_ROW_COUNT_MISMATCH')
            for batch in file.iter_batches(batch_size=32):
                for row in batch.to_pylist():
                    validate_record(row,n)
                    require(row['sample_id'] in accepted,'UNCOMMITTED_SAMPLE')
                    u=accepted.pop(row['sample_id'])
                    require(row['configuration_hash']==config_digests[u['job_id']],'JOB_CONFIGURATION_MISMATCH')
                    require(row['verified_slocc_class']==u['verified_class'] and row['generator_engine']==u['engine'] and row['sample_index']==u['sample_index'],'WORK_RECORD_MISMATCH')
                    require(row['run_id']==m['run_id'] and row['master_seed']==cfg['master_seed'],'RUN_PROVENANCE_MISMATCH')
                    require(json.loads(row['split_policy_json'])=={'version':'slocc_split_v1','proportions':cfg['split_proportions']},'SPLIT_POLICY_MISMATCH')
                    db.execute('INSERT INTO samples VALUES (?,?)',(row['sample_id'],sha256(canonical_json(row).encode()).hexdigest()))
                    rows+=1;classes[row['verified_slocc_class']]+=1
            require(not accepted,'MISSING_ACCEPTED_RECORD')
        with (root/'diagnostics/rejected_attempts.jsonl').open() as stream:
            for line in stream:require(db.execute('DELETE FROM rejects WHERE v=?',(canonical_json(json.loads(line)),)).rowcount==1,'REJECTION_DIAGNOSTICS_MISMATCH')
        require(db.execute('SELECT count(*) FROM rejects').fetchone()[0]==0,'MISSING_REJECTION_DIAGNOSTICS')
        for ident,j in jobs.items():
            stats=m['jobs'][ident]
            require(stats['accepted']==j['count'] if j['engine']=='targeted' else stats['requests']==j['count'],'INCOMPLETE_JOB')
        require(rows==m['committed_samples'] and dict(classes)==m['classes'],'ACCEPTED_ACCOUNTING_MISMATCH')
        h=sha256()
        for row in db.execute('SELECT id,digest FROM samples ORDER BY id'):h.update(canonical_json(list(row)).encode())
        db.close()
    return {'status':'PASS','verified_rows':rows,'classes':dict(classes),'rejected_attempts':m['rejected_attempts'],
            'logical_hash':h.hexdigest(),'configuration_hash':m['configuration_hash'],'environment':m['environment']}
