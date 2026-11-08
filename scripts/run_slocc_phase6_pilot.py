"""Bounded Phase 6 pilot: normal, crash/resume, independent fresh logical parity."""
import argparse
from collections import Counter
import cProfile
from hashlib import sha256
import json
from pathlib import Path
import pstats
import resource
import sqlite3
import sys
import tempfile
import time
import pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xpookynet_slocc.dataset_pipeline import run_dataset, environment
from xpookynet_slocc.parquet_writer import StorageIntegrityError
from xpookynet_slocc.random_generator import canonical_json
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig


def pilot_config():
    source=json.loads((ROOT/'docs/slocc_phase2_pilot.json').read_text())
    jobs=[]
    for n in (2,3):
        configs=source['systems'][str(n)]['configs']; k=len(configs)
        for offset,(group,cfg) in enumerate(configs.items()):
            count=len(range(offset,1000,k))
            jobs.append({'job_id':f'e{n}_{group}','engine':'exploratory','config':cfg,'count':count,
                         'start_index':offset,'index_step':k,'max_requests':count})
    for n,classes in ((2,('SEPARABLE','ENTANGLED')),(3,('FULLY_SEPARABLE','BISEPARABLE_Q0','BISEPARABLE_Q1','BISEPARABLE_Q2','W','GHZ'))):
        for target in classes:
            families=('single_excitation_w','vacuum_w') if target=='W' else ('auto',)
            for family in families:
                distribution='margin_dirichlet_squared_v1' if target=='W' else 'stratified_strength_v1' if target not in ('SEPARABLE','FULLY_SEPARABLE') else 'uniform_amplitude_angles_v1'
                cfg=TargetedSamplingConfig(n,target,family=family,amplitude_distribution=distribution,local_rotation_layers=2)
                quota=100//len(families)
                jobs.append({'job_id':f't{n}_{target}_{family}','engine':'targeted','config':cfg.to_record(),
                             'count':quota,'start_index':0,'max_requests':quota*3})
    return {'master_seed':source['master_seed'],'jobs':jobs,'rows_per_batch':32,'rows_per_shard':128,
            'row_group_size':32,'split_proportions':[.8,.1,.1]}


def summarize(root,manifest):
    # On-disk sort/index: equality digest independent of file/batch/job order.
    db=sqlite3.connect(root/'.pilot_compare.sqlite')
    db.execute('CREATE TABLE records (id TEXT PRIMARY KEY, logical TEXT, pauli TEXT, split TEXT)')
    compressed=uncompressed=parquet_bytes=json_bytes=0; counts=Counter(); splits=Counter(); systems=Counter()
    for shard in manifest['shards']:
        path=root/shard['path']; file=pq.ParquetFile(path); parquet_bytes+=path.stat().st_size
        for g in range(file.metadata.num_row_groups):
            group=file.metadata.row_group(g)
            for c in range(group.num_columns):
                column=group.column(c); compressed+=column.total_compressed_size; uncompressed+=column.total_uncompressed_size
        for batch in file.iter_batches(batch_size=32):
            for row in batch.to_pylist():
                text=canonical_json(row); json_bytes+=len(text.encode())
                db.execute('INSERT INTO records VALUES (?,?,?,?)',(row['sample_id'],sha256(text.encode()).hexdigest(),sha256(canonical_json(row['pauli_expectations']).encode()).hexdigest(),row['split']))
                counts[(row['generator_engine'],row['verified_slocc_class'])]+=1
                systems[(row['generator_engine'],row['n_qubits'])]+=1; splits[row['split']]+=1
    db.commit(); digest=sha256(); pauli=sha256(); split=sha256(); ids=sha256()
    for ident,logical,reference,assignment in db.execute('SELECT * FROM records ORDER BY id'):
        ids.update(ident.encode()); digest.update((ident+logical).encode()); pauli.update((ident+reference).encode()); split.update((ident+assignment).encode())
    db.close()
    return {'accepted':manifest['committed_samples'],'attempts':manifest['attempts'],'rejected_attempts':manifest['rejected_attempts'],
        'rejection_reasons':manifest['rejection_reasons'],'class_counts':{f'{e}/{c}':v for (e,c),v in counts.items()},
        'system_counts':{f'{e}/{n}q':v for (e,n),v in systems.items()},'split_counts':dict(splits),
        'logical_sha256':digest.hexdigest(),'sample_ids_sha256':ids.hexdigest(),'pauli_sha256':pauli.hexdigest(),'splits_sha256':split.hexdigest(),
        'shards':len(manifest['shards']),'parquet_bytes':parquet_bytes,'canonical_json_bytes':json_bytes,
        'bytes_per_accepted_sample':parquet_bytes/manifest['committed_samples'],
        'parquet_column_compression_ratio':uncompressed/compressed,
        'total_disk_bytes':sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),
        'timings':manifest['last_execution_timings'],'status':manifest['status']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/slocc_phase6_pilot.json')
    args=parser.parse_args()
    if args.output.exists(): parser.error('Refusing to overwrite report')
    config=pilot_config(); results={}; baseline=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    with tempfile.TemporaryDirectory(prefix='slocc-phase6-') as tmp:
        base=Path(tmp)
        for experiment in ('A_uninterrupted','B_interrupted_resume','C_fresh'):
            start=time.perf_counter(); output=base/experiment
            if experiment.startswith('B'):
                commits=0
                def crash(stage):
                    nonlocal commits
                    if stage=='after_shard_rename':
                        commits+=1
                        if commits==4: raise RuntimeError('controlled pilot interruption after shard rename')
                try: run_dataset(config,output,'pilot',fault=crash)
                except RuntimeError as exc:
                    if 'controlled pilot interruption' not in str(exc): raise
                else: raise AssertionError('Pilot fault did not trigger')
                interrupted_seconds=time.perf_counter()-start
                resume_start=time.perf_counter(); manifest=run_dataset(config,output,'pilot',resume=True)
                resume_seconds=time.perf_counter()-resume_start
            else:
                manifest=run_dataset(config,output,'pilot')
            elapsed=time.perf_counter()-start
            result=summarize(output/'pilot',manifest)
            result.update(wall_seconds=elapsed,accepted_per_second=manifest['committed_samples']/elapsed,
                peak_process_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
            if experiment.startswith('B'): result.update(interrupted_seconds=interrupted_seconds,resume_seconds=resume_seconds,fault='after fourth shard rename before commit JSON publication')
            results[experiment]=result
            print(experiment,result['accepted'],result['rejected_attempts'],f'{elapsed:.3f}s',flush=True)
        # A committed file is not silently repaired or replaced on corruption.
        corrupt_path=base/'C_fresh'/'pilot'/manifest['shards'][0]['path']
        corrupt_path.write_bytes(corrupt_path.read_bytes()[:-8])
        try:
            run_dataset(config,base/'C_fresh','pilot',resume=True)
        except StorageIntegrityError as exc:
            corruption_probe={'detected':True,'reason':str(exc),'repair_attempted':False}
        else:
            raise AssertionError('Corrupted footer was not detected')
        # Separate, explicitly instrumented targeted sample profile, not included in
        # pilot wall times. The existing generator is not modified to add timers.
        from xpookynet_slocc.targeted_generator import generate_targeted_sample
        profile=cProfile.Profile(); profile.enable()
        for i in range(24): generate_targeted_sample(TargetedSamplingConfig(3,'W'),20261107,i)
        profile.disable(); stats=pstats.Stats(profile)
        selected={name:sum(v[3] for (file,line,func),v in stats.stats.items() if func==name)
                  for name in ('generate_targeted_sample','classify_pure_state','compute_pauli_expectations')}
    keys=('sample_ids_sha256','logical_sha256','pauli_sha256','splits_sha256','class_counts','rejection_reasons','attempts')
    equal=all(all(results[k][field]==results['A_uninterrupted'][field] for field in keys) for k in results)
    report={'environment':environment(),'configuration':config,'experiments':results,'logical_reproducibility':equal,
            'all_complete':all(r['status']=='COMPLETE' for r in results.values()),'corruption_probe':corruption_probe,'baseline_peak_rss_mib':baseline,
            'targeted_profile_24_W_samples_cumulative_seconds':selected,
            'measurement_notes':'perf_counter after imports; writer timing includes validation/conversion/footer/hash/fsync, adapter separate. Targeted pipeline timing is combined; separate cProfile breakdown includes instrumentation overhead. ru_maxrss cumulative across experiments. Column compression ratio is Parquet uncompressed/compressed column bytes, not JSON ratio. Temporary pilot shards removed after comparison; aggregate report retained.'}
    with args.output.open('x') as stream: json.dump(report,stream,indent=2,allow_nan=False); stream.write('\n')
    if not equal or not report['all_complete']: raise SystemExit('Pilot comparisons failed')

if __name__=='__main__': main()
