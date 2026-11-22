"""Read-only, bounded-batch release audit with disposable disk-backed indices."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sqlite3
import tempfile
import numpy as np
import pyarrow.parquet as pq
from .coverage_metrics import CoverageMetrics, state_metrics
from .dataset_schema import validate_record, dataset_schema, CLASSES
from .duplicate_audit import DuplicateIndex, held_out_family_analysis
from .observables import pauli_specification
from .parquet_writer import read_commit, file_sha256, StorageIntegrityError
from .random_generator import canonical_json
from .release_specification import validate_release, release_digest
from .sampling import INITIAL_LABEL_ORDER


def quality_gates(failures: list[str], warnings: list[str]) -> dict:
    return {'status':'FAIL' if failures else 'WARN' if warnings else 'PASS',
            'failures':sorted(set(failures)),'warnings':sorted(set(warnings))}

# Provenance fields compared field-by-field. ``source_sha256`` is source
# identity; ``code_revision``/``git_*`` describe Git revision and working-tree
# state; ``python``/``numpy``/``qiskit``/``pyarrow`` are dependencies;
# ``software_version`` is the storage format. A spec/manifest pair recorded
# under the legacy pre-Git format simply lacks the ``git_*`` keys on both
# sides and is compared on the fields it actually records.
_PROVENANCE_FIELD_CODES = {
    'source_sha256': 'RELEASE_SOURCE_MISMATCH',
    'python': 'RELEASE_DEPENDENCY_MISMATCH', 'numpy': 'RELEASE_DEPENDENCY_MISMATCH',
    'qiskit': 'RELEASE_DEPENDENCY_MISMATCH', 'pyarrow': 'RELEASE_DEPENDENCY_MISMATCH',
    'software_version': 'RELEASE_SOFTWARE_VERSION_MISMATCH',
    'code_revision': 'RELEASE_GIT_REVISION_MISMATCH',
}
_MISSING = object()


def _provenance_field_code(field: str) -> str:
    return _PROVENANCE_FIELD_CODES.get(field, 'RELEASE_PROVENANCE_MISMATCH')


def _validate_provenance(manifest_env: dict, spec_prov: dict,
                         failures: list[str], warnings: list[str]) -> None:
    """Field-by-field provenance validation with actionable diagnostics.

    Only fields actually recorded on either side are compared. Missing
    provenance fields never silently pass: a field recorded in one side but
    absent from the other is reported. The legacy pre-Git format (no Git
    fields on either side) is compared on its recorded fields. A dirty working
    tree is recorded as a non-blocking warning.
    """
    manifest_env = manifest_env or {}
    spec_prov = spec_prov or {}
    all_fields = sorted(set(spec_prov) | set(manifest_env))
    for field in all_fields:
        expected = spec_prov.get(field, _MISSING)
        actual = manifest_env.get(field, _MISSING)
        if expected is _MISSING or actual is _MISSING:
            failures.append(f'MISSING_PROVENANCE_FIELD:{field}'
                            f' (expected={expected!r}, actual={actual!r})')
        elif expected != actual:
            failures.append(f'{_provenance_field_code(field)}:{field}'
                            f' (expected={expected!r}, actual={actual!r})')
    if (manifest_env or {}).get('git_dirty') or (spec_prov or {}).get('git_dirty'):
        warnings.append('DIRTY_WORKING_TREE')


def _safe_path(root: Path, relative: str) -> Path:
    path=(root/relative).resolve()
    if not path.is_relative_to(root.resolve()): raise ValueError('UNSAFE_MANIFEST_PATH')
    return path


def audit_dataset(root, spec: dict, *, batch_size: int = 32) -> dict:
    """Never rewrites datasets. Thresholds come from a validated frozen spec.

    In-memory aggregates scale with configured group/metric counts; per-record
    identity, candidate and quantile indices live on temporary SQLite disk.
    """
    spec=validate_release(spec); root=Path(root)
    if type(batch_size) is not int or batch_size<=0: raise ValueError('Positive batch size required')
    failures=[]; warnings=['APPROXIMATE_DUPLICATE_SEARCH','SAMPLE_ID_SPLITS_DO_NOT_PROVE_STATE_INDEPENDENCE','TARGETED_INITIALIZATION_INVERTED','PROVENANCE_IS_NOT_MODEL_INPUT']
    def fail(reason): failures.append(str(reason))
    try: manifest=json.loads((root/'manifest.json').read_text())
    except (OSError,ValueError) as exc:return {'version':'slocc_audit_v1','quality':quality_gates(['INVALID_MANIFEST'],[]),'detail':str(exc)}
    expected=sha256(canonical_json({k:v for k,v in manifest.items() if k!='manifest_sha256'}).encode()).hexdigest()
    if manifest.get('manifest_sha256')!=expected:fail('MANIFEST_DIGEST_MISMATCH')
    if manifest.get('configuration')!=spec['generation']:fail('RELEASE_CONFIGURATION_MISMATCH')
    _validate_provenance(manifest.get('environment'),spec.get('provenance'),failures,warnings)
    if manifest.get('status')!='COMPLETE':fail('RUN_NOT_COMPLETE')
    classes=Counter(); family_classes=defaultdict(Counter); initial=defaultdict(Counter); marginal=defaultdict(Counter)
    gates=defaultdict(Counter); controls=defaultdict(Counter); topologies=Counter(); splits=defaultdict(Counter); families_split=defaultdict(Counter)
    confound=defaultdict(lambda:defaultdict(Counter))
    max_purity=purity_sum=0.; max_imaginary=0.; rows=0; parquet_bytes=0; compressed=uncompressed=0
    invalid_rows=0; commits=[]; attempts=rejected=accepted=0; reasons=Counter(); units_per_job=defaultdict(Counter)
    pair_reference=spec['quality']; examples=[]
    with tempfile.TemporaryDirectory(prefix='slocc-audit-') as tmp:
        db=sqlite3.connect(Path(tmp)/'audit.sqlite'); db.execute('PRAGMA cache_size=-8192')
        db.execute('CREATE TABLE rejection (v TEXT PRIMARY KEY)')
        db.execute('CREATE TABLE records (id TEXT PRIMARY KEY,logical TEXT,pauli TEXT,split TEXT)')
        db.execute('CREATE TABLE work (id TEXT PRIMARY KEY, sample TEXT, accepted INTEGER, digest TEXT)')
        db.execute('CREATE INDEX work_sample ON work(sample)')
        metrics=CoverageMetrics(db); duplicate=DuplicateIndex(db,pair_reference)
        declared_commits={c['path']:c['sha256'] for c in manifest.get('commits',[])}
        actual_commits={str(p.relative_to(root)) for p in root.glob('*/*q/*.commit.json')}
        if actual_commits!=set(declared_commits):fail('COMMIT_CATALOG_MISMATCH')
        commit_shards={}
        for relative in sorted(declared_commits):
            try:
                path=_safe_path(root,relative); entry=read_commit(path)
                if entry['entry_sha256']!=declared_commits[relative]:raise ValueError('COMMIT_CHECKSUM_MISMATCH')
                if entry['filename']:
                    shard=str((path.parent/entry['filename']).relative_to(root))
                    commit_shards[shard]=(entry['rows'],entry['sha256'])
                if sum(int(u['accepted']) for u in entry['work_units'])!=entry['rows']:fail('WORK_ROW_ACCOUNTING')
                for unit in entry['work_units']:
                    accepted+=int(unit['accepted']); attempts+=unit['attempts']; rejected+=unit['rejected_attempts']; reasons.update(unit['rejection_reasons'])
                    st=units_per_job[unit['job_id']]; st['requests']+=1; st['accepted']+=int(unit['accepted']); st['attempts']+=unit['attempts']; st['rejected_attempts']+=unit['rejected_attempts']
                    if unit['attempts']!=int(unit['accepted'])+unit['rejected_attempts'] or sum(unit['rejection_reasons'].values())!=unit['rejected_attempts']:fail('ATTEMPT_ACCOUNTING')
                    for diagnostic in unit['rejected_diagnostics']:
                        projected={'work_id':unit['work_id'],'sample_id':unit['sample_id'],'configuration_job':unit['job_id'],'sample_index':unit['sample_index'],'diagnostic':diagnostic}
                        db.execute('INSERT OR IGNORE INTO rejection VALUES (?)',(canonical_json(projected),))
                    if len(unit['rejected_diagnostics'])!=unit['rejected_attempts']:fail('REJECTION_EVIDENCE_MISMATCH')
                    try:db.execute('INSERT INTO work VALUES (?,?,?,?)',(unit['work_id'],unit['sample_id'],int(unit['accepted']),sha256(canonical_json(unit).encode()).hexdigest()))
                    except sqlite3.IntegrityError:fail('DUPLICATE_WORK_ID')
            except (OSError,ValueError,KeyError,StorageIntegrityError) as exc:fail(str(exc))
        declared_shards={s['path']:s for s in manifest.get('shards',[])}
        if set(declared_shards)!=set(commit_shards) or set(declared_shards)!={str(p.relative_to(root)) for p in root.glob('*/*q/*.parquet')}:fail('SHARD_CATALOG_MISMATCH')
        for relative,shard in sorted(declared_shards.items()):
            try:
                path=_safe_path(root,relative)
                if file_sha256(path)!=shard['sha256'] or path.stat().st_size!=shard['bytes']:raise ValueError('SHARD_CHECKSUM_MISMATCH')
                if commit_shards.get(relative)!=(shard['rows'],shard['sha256']):raise ValueError('SHARD_COMMIT_MISMATCH')
                file=pq.ParquetFile(path); n=2 if '/2q/' in '/'+relative else 3
                if not file.schema_arrow.equals(dataset_schema(n),check_metadata=True):raise ValueError('SCHEMA_ORDERING_MISMATCH')
                if file.metadata.num_rows!=shard['rows']:raise ValueError('SHARD_ROW_COUNT')
                parquet_bytes+=path.stat().st_size
                for g in range(file.metadata.num_row_groups):
                    rg=file.metadata.row_group(g)
                    for c in range(rg.num_columns):
                        compressed+=rg.column(c).total_compressed_size; uncompressed+=rg.column(c).total_uncompressed_size
                for batch in file.iter_batches(batch_size=batch_size):
                    for row in batch.to_pylist():
                        try:
                            validate_record(row,n)
                            if json.loads(row['split_policy_json'])!={'version':'slocc_split_v1','proportions':spec['generation']['split_proportions']}:
                                raise ValueError('RELEASE_SPLIT_POLICY_MISMATCH')
                            if not db.execute('SELECT 1 FROM work WHERE sample=? AND accepted=1',(row['sample_id'],)).fetchone():raise ValueError('UNCOMMITTED_SAMPLE')
                            duplicate.add(row)
                            db.execute('INSERT INTO records VALUES (?,?,?,?)',(row['sample_id'],sha256(canonical_json(row).encode()).hexdigest(),sha256(canonical_json(row['pauli_expectations']).encode()).hexdigest(),row['split']))
                        except (ValueError,sqlite3.IntegrityError) as exc:
                            invalid_rows+=1;fail(str(exc));continue
                        rows+=1; engine=row['generator_engine']; label=row['verified_slocc_class']; family=row['preparation_family'] or row['topology_group']; system=f'{engine}/{n}q'; group=f'{system}/{label}/{family}'
                        classes[f'{system}/{label}']+=1; family_classes[f'{system}/{family}'][label]+=1
                        initial[system][' '.join(row['initial_pauli_labels'])]+=1
                        for q,l in enumerate(row['initial_pauli_labels']):marginal[f'{system}/q{q}'][l]+=1
                        splits[row['split']][f'{system}/{label}']+=1; families_split[row['split']][f'{system}/{family}']+=1
                        topologies[f'{system}/{row["topology_group"]}']+=1
                        for op in row['ordered_gate_sequence']:
                            gates[system][op['name']]+=1
                            if op['control'] is not None:controls[system][f'{op["control"]}->{op["target"]}']+=1
                            metrics.add(group,'angle_mod_2pi',op['angle']%(2*np.pi),np.linspace(0,2*np.pi,25))
                        metrics.add(group,'depth',row['logical_circuit_depth'],np.arange(0,257,8))
                        metrics.add(group,'controlled_gate_count',row['controlled_gate_count'],np.arange(0,129,4))
                        try:
                            for key,value in state_metrics(row).items():
                                edges=np.linspace(-1,1,21) if key.startswith(('bloch','ckw_')) else None
                                metrics.add(group,key,value,edges)
                        except ValueError as exc:fail(str(exc))
                        source=json.loads(row['source_record_json'])
                        for i,a in enumerate(source.get('sampled_parameters',{}).get('amplitudes',[])):metrics.add(group,f'core_amplitude_{i}',a)
                        a=np.asarray(row['pauli_expectations']); residual=abs(float(a@a)-(2**n-1)); max_purity=max(max_purity,residual); purity_sum+=residual
                        max_imaginary=max(max_imaginary,json.loads(row['pauli_validation_json'])['maximum_imaginary_residual'])
                        for key,value in {'engine':engine,'family':family,'depth':str(row['logical_circuit_depth']),'gate_counts':f'{row["local_gate_count"]}/{row["controlled_gate_count"]}','initial_labels':' '.join(row['initial_pauli_labels']),'angle_distribution':row['angle_distribution_id'],'certificate':row['certificate_type']}.items():
                            confound[f'{n}q/{key}'][str(value)][label]+=1
            except (OSError,ValueError,KeyError,StorageIntegrityError) as exc:fail(str(exc))
        try:
            seen_rejections=0
            with (root/'diagnostics/rejected_attempts.jsonl').open() as stream:
                for line in stream:
                    text=canonical_json(json.loads(line)); changed=db.execute('DELETE FROM rejection WHERE v=?',(text,)).rowcount
                    if changed!=1:fail('REJECTION_DIAGNOSTICS_MISMATCH')
                    seen_rejections+=1
            if seen_rejections!=rejected or db.execute('SELECT count(*) FROM rejection').fetchone()[0]:fail('REJECTION_DIAGNOSTICS_MISMATCH')
        except (OSError,ValueError):fail('REJECTION_DIAGNOSTICS_MISSING_OR_INVALID')
        db.commit()
        hashes={}
        for name,query in {'logical':'SELECT id,logical FROM records ORDER BY id','ids':'SELECT id FROM records ORDER BY id','pauli':'SELECT id,pauli FROM records ORDER BY id','splits':'SELECT id,split FROM records ORDER BY id','work_units':'SELECT id,digest FROM work ORDER BY id'}.items():
            h=sha256()
            for values in db.execute(query):h.update(canonical_json(list(values)).encode())
            hashes[name]=h.hexdigest()
        distributions=metrics.report(); duplicates=duplicate.report(); db.close()
    if rows!=manifest.get('committed_samples') or accepted!=rows or attempts!=accepted+rejected or attempts!=manifest.get('attempts') or rejected!=manifest.get('rejected_attempts') or dict(reasons)!=manifest.get('rejection_reasons'):fail('MANIFEST_ACCEPTANCE_ACCOUNTING')
    if {k:dict(v) for k,v in units_per_job.items()}!=manifest.get('jobs'):fail('JOB_ACCOUNTING')
    derived_classes=Counter(); derived_engines=Counter(); derived_families=Counter()
    for key,count in classes.items():
        engine,system,label=key.split('/')
        derived_classes[label]+=count; derived_engines[engine]+=count
    for key,counts in family_classes.items():
        engine,system,family=key.split('/')
        if engine=='targeted':derived_families[family]+=sum(counts.values())
    if dict(derived_classes)!=manifest.get('classes') or dict(derived_engines)!=manifest.get('engines') or dict(derived_families)!=manifest.get('families'):
        fail('MANIFEST_DISTRIBUTION_MISMATCH')
    for job in spec['generation']['jobs']:
        observed=units_per_job[job['job_id']]
        if (observed['requests']!=job['count'] if job['engine']=='exploratory' else observed['accepted']!=job['count']):
            fail('JOB_COMPLETION_MISMATCH_'+job['job_id'])
    quota_status={}
    for label,quota in spec['targeted_quotas'].items():
        observed=sum(v for k,v in classes.items() if k.startswith('targeted/') and k.endswith('/'+label))
        quota_status[label]={'expected':quota,'accepted':observed}
        if observed<quota:fail('TARGETED_QUOTA_MISSING_'+label)
    if duplicates['duplicate_ids']:fail('DUPLICATE_SAMPLE_ID')
    if duplicates['lineage_cross_split']:fail('KNOWN_LINEAGE_CROSSES_SPLITS')
    if duplicates['cross_split_identical'] or duplicates['cross_split_near']:warnings.append('HIGH_FIDELITY_CROSS_SPLIT_PAIRS')
    if rejected/max(1,attempts)>spec['quality']['rejection_rate_warn']:warnings.append('HIGH_REJECTION_RATE')
    for key,counts in marginal.items():
        expected=sum(counts.values())/6
        if sum(counts.values())>=spec['quality']['minimum_group_for_distribution_warning'] and max(abs(counts[l]-expected)/expected for l in INITIAL_LABEL_ORDER)>spec['quality']['initial_marginal_relative_deviation_warn']:warnings.append('UNEVEN_INITIAL_MARGINAL_'+key)
    for group,values in distributions.items():
        for key in ('concurrence','three_tangle'):
            if key in values and ('/ENTANGLED/' in group or '/GHZ/' in group) and values[key]['count']>=spec['quality']['minimum_group_for_distribution_warning'] and values[key]['std']<spec['quality']['invariant_std_warn']:warnings.append('NARROW_INVARIANT_'+group+'/'+key)
    for system in ('exploratory/2q','exploratory/3q','targeted/2q','targeted/3q'):
        n=int(system[-2]); initial[system]=Counter({' '.join(p):initial[system][' '.join(p)] for p in product(INITIAL_LABEL_ORDER,repeat=n)})
    shortcut={}
    for key,categories in confound.items():
        total=sum(sum(v.values()) for v in categories.values())
        shortcut[key]={'metadata_category_majority_accuracy':sum(max(v.values()) for v in categories.values())/max(1,total),'categories':{k:dict(v) for k,v in categories.items()},'interpretation':'in-sample association only; high-cardinality fields can overfit; not predictive validation'}
    initial_engine_differences={}
    for n in (2,3):
        left=initial[f'exploratory/{n}q']; right=initial[f'targeted/{n}q']
        nl=max(1,sum(left.values())); nr=max(1,sum(right.values()))
        initial_engine_differences[str(n)]={'accepted_product_total_variation':.5*sum(abs(left[k]/nl-right[k]/nr) for k in left),
            'exploratory_missing_products':sum(v==0 for v in left.values()),'targeted_missing_products':sum(v==0 for v in right.values())}
        if any(v==0 for v in left.values()):warnings.append(f'UNOBSERVED_EXPLORATORY_INITIAL_PRODUCTS_{n}Q')
    family_dict={k:dict(v) for k,v in family_classes.items()}
    if sum(1 for f,counts in family_dict.items() if f.startswith('targeted/') and counts.get('W',0))<2:warnings.append('W_FAMILY_CONCENTRATION')
    holdouts=[f for f in family_dict if f.endswith('/vacuum_w')]
    return {'version':'slocc_audit_v1','release_digest':release_digest(spec),'quality':quality_gates(failures,warnings),
        'accepted':rows,'attempts':attempts,'rejected':rejected,'acceptance_rate':rows/max(1,attempts),'rejection_reasons':dict(reasons),
        'class_counts':dict(classes),'family_counts':family_dict,'targeted_quotas':quota_status,
        'jobs':{k:dict(v) for k,v in units_per_job.items()},'initial_products':{k:dict(v) for k,v in initial.items()},'initial_marginals':{k:dict(v) for k,v in marginal.items()},
        'initial_engine_differences':initial_engine_differences,'gate_counts':{k:dict(v) for k,v in gates.items()},'control_targets':{k:dict(v) for k,v in controls.items()},'topologies':dict(topologies),
        'split_classes':{k:dict(v) for k,v in splits.items()},'split_families':{k:dict(v) for k,v in families_split.items()},
        'distributions':distributions,'duplicates':duplicates,'metadata_shortcuts':shortcut,
        'held_out_family_proposal':held_out_family_analysis(family_dict,holdouts),
        'pauli_consistency':{'invalid_records':invalid_rows,'maximum_squared_sum_residual':max_purity,'mean_squared_sum_residual':purity_sum/max(1,rows),'maximum_imaginary_residual':max_imaginary},
        'hashes':hashes,'storage':{'shards':len(declared_shards),'parquet_bytes':parquet_bytes,'bytes_per_accepted':parquet_bytes/max(1,rows),'column_compression_ratio':uncompressed/max(1,compressed)},
        'limitations':['Initial coverage counts accepted rows, not unobserved rejected preparations','CKW pair concurrence uses pure-state invariants, with explicitly bounded negative-roundoff handling','Complete Pauli purity sum is necessary, not sufficient for arbitrary vector physicality','Family/state coverage is empirical and restricted; not Haar-uniform','Known lineage audit only covers supplied state_group_id; sample IDs are not physical lineage']}
