"""Isolated-process benchmarks; preserve configurations and source provenance."""
import argparse
import cProfile
import json
import os
from pathlib import Path
import platform
import pstats
import resource
import statistics
import subprocess
import sys
import tempfile
import time
ROOT=Path(__file__).resolve().parents[1]


def system_metadata():
    cpu=next((line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')),'unknown')
    return {'cpu':cpu,'logical_cpus':os.cpu_count(),'affinity_cpus':len(os.sched_getaffinity(0)), 'os':platform.platform(),'python':platform.python_version()}


def worker(args):
    sys.path.insert(0,str(args.package_root))
    from xpookynet_slocc.dataset_pipeline import run_dataset,environment
    import pyarrow.parquet as pq
    config=json.loads(args.worker_config.read_text())
    profiler=cProfile.Profile()
    with tempfile.TemporaryDirectory(prefix='slocc-phase7-') as directory:
        if args.profile: profiler.enable()
        start=time.perf_counter_ns(); manifest=run_dataset(config,directory,'benchmark')
        elapsed=(time.perf_counter_ns()-start)/1e9
        if args.profile: profiler.disable()
        start=time.perf_counter_ns(); again=run_dataset(config,directory,'benchmark',resume=True)
        resume=(time.perf_counter_ns()-start)/1e9
        assert manifest['commits']==again['commits']
        # Bounded digest of logical content sorted in a disk index (independent of shard layout).
        import sqlite3
        from hashlib import sha256
        from xpookynet_slocc.random_generator import canonical_json
        db=sqlite3.connect(Path(directory)/'compare.sqlite'); db.execute('CREATE TABLE records (id TEXT PRIMARY KEY, hash TEXT)')
        for shard in manifest['shards']:
            for batch in pq.ParquetFile(Path(directory)/'benchmark'/shard['path']).iter_batches(batch_size=32):
                for row in batch.to_pylist(): db.execute('INSERT INTO records VALUES (?,?)',(row['sample_id'],sha256(canonical_json(row).encode()).hexdigest()))
        h=sha256()
        for ident,digest in db.execute('SELECT * FROM records ORDER BY id'): h.update((ident+digest).encode())
        db.close()
        result={'environment':environment(),'system':system_metadata(),'configuration':config,'wall_seconds':elapsed,'completed_resume_seconds':resume,
            'accepted':manifest['committed_samples'],'rejected':manifest['rejected_attempts'],'classes':manifest['classes'],
            'rejection_reasons':manifest['rejection_reasons'],'timings':manifest['last_execution_timings'],
            'shards':len(manifest['shards']),'parquet_bytes':sum(s['bytes'] for s in manifest['shards']),
            'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,'logical_sha256':h.hexdigest(),
            'profile':[]}
        if args.profile:
            stats=pstats.Stats(profiler)
            for rank,((file,line,name),(primitive,calls,own,cumulative,callers)) in enumerate(sorted(stats.stats.items(),key=lambda kv:kv[1][3],reverse=True)):
                if rank>=120 and not any(word in name for word in ('fsync','from_pylist','sample_angle','preparation','atomic_json','publish_manifest','file_sha256','_validate_file','write_table','commit')): continue
                result['profile'].append({'file':file,'line':line,'name':name,'calls':calls,'self_seconds':own,'cumulative_seconds':cumulative})
    args.result.write_text(json.dumps(result,indent=2)+'\n')


def run_workers(config,package_root,repetitions=3,profile=False):
    results=[]
    with tempfile.TemporaryDirectory(prefix='slocc-phase7-jobs-') as directory:
        path=Path(directory); cfg=path/'config.json'; cfg.write_text(json.dumps(config))
        for i in range(repetitions):
            output=path/f'{i}.json'
            command=[sys.executable,str(Path(__file__).resolve()),'--worker-config',str(cfg),'--package-root',str(package_root),'--result',str(output)]
            if profile: command.append('--profile')
            subprocess.run(command,check=True)
            results.append(json.loads(output.read_text()))
            print(f"{package_root.name}: run {i+1}: {results[-1]['wall_seconds']:.3f}s",flush=True)
    return results


def summary(runs):
    values=[r['wall_seconds'] for r in runs]
    return {'repetitions':len(values),'median_seconds':statistics.median(values),'minimum_seconds':min(values),'maximum_seconds':max(values),
            'pstdev_seconds':statistics.pstdev(values),'runs':runs}


def assemble_report(output):
    sys.path.insert(0,str(ROOT/'src'))
    from xpookynet_slocc.dataset_pipeline import environment
    directory=ROOT/'data/slocc_generation'
    def read(name): return json.loads((directory/name).read_text())
    baseline=read('phase7-baseline-controlled.json')['timing']
    reference=read('phase7-reference.json')['timing']
    optimized=read('phase7-optimized.json')
    parity=read('phase7-parity.json')
    baseline_hashes={r['logical_sha256'] for r in baseline['runs']}
    reference_hashes={r['logical_sha256'] for r in reference['runs']}
    unchanged=baseline_hashes==reference_hashes and len(reference_hashes)==1
    durable=read('phase7-durability.json')
    large=read('phase7-scaling-parity.json')
    profiles={'baseline':read('phase7-baseline.json')['profile_run'], 'optimized':optimized['profile_run']}
    stage_names={
        'A_initial_preparation':['preparation_gates','prepare_pauli_product'],
        'B_sampling':['sample_angle','sample_rng','sample_initial_labels','_draw_parameters'],
        'C_circuit_construction':['circuit_from_gates'],
        'D_simulation':['from_instruction','_evolve_instruction'],
        'E_classification':['classify_pure_state','classify_generated_sample'],
        'F_certificates':['validate_certificate','validate_w_certificate','replay'],
        'G_pauli':['compute_pauli_expectations','compute_fast_pauli_expectations','_compute_validated'],
        'H_adapter':['adapt_sample','validate_record'],
        'I_arrow_conversion':['from_pylist'],
        'J_parquet_write':['_flush','write_table'],
        'K_validation_durability':['_validate_file','file_sha256','fsync'],
        'L_commit_journal':['commit','atomic_json'],
        'M_manifest':['publish_manifest'],
        'N_recovery':['recover','_scan']}
    components={name:{stage:[p for p in profile['profile'] if any(token in p['name'] for token in names)] for stage,names in stage_names.items()} for name,profile in profiles.items()}
    result={'system':system_metadata(),'environment':environment(),'configuration':baseline['runs'][0]['configuration'],
        'baseline':baseline,'storage_optimized_reference':reference,'optimized':optimized['timing'],
        'baseline_profile':profiles['baseline'],'optimized_profile':profiles['optimized'],'component_profiles':components,
        'pauli_benchmarks':parity['pauli'],'storage_primitives':parity['storage_primitives'],
        'scientific_parity':parity['scientific_parity'],'scaling_scientific_parity':large,
        'storage_sweep':read('phase7-sweep.json'),'scaling':read('phase7-scaling.json'),
        'durability':durable,'default_reference_logical_equality':unchanged,
        'end_to_end_speedup':baseline['median_seconds']/optimized['timing']['median_seconds'],
        'storage_only_speedup':baseline['median_seconds']/reference['median_seconds'],
        'statevector_optimization':'not implemented; authoritative Qiskit simulation and exact certificate replay retained',
        'notes':['Sequential fresh-process wall timings; separate profiles include instrumentation overhead.',
                 'Profiles are nested cumulative costs, not additive stage fractions. Arrow and compression also have explicit microbenchmarks.',
                 'Microbenchmark caches warm once before measured repetitions; pipeline workers have fresh caches.',
                 'RSS is independent worker high-water including readback comparison; not live Python heap.',
                 'Scaling has one fresh-process observation per size; do not infer timing variance or flat memory.',
                 'Snappy publication protocol unchanged. No existing datasets modified.'],
        'verification':{'pytest':None,'notebooks':None}}
    if not unchanged or not durable['logical_equality'] or parity['scientific_parity']['differences'] or large['differences']:
        raise AssertionError('Scientific/storage parity failed')
    with output.open('x') as stream: json.dump(result,stream,indent=2);stream.write('\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker-config',type=Path); parser.add_argument('--package-root',type=Path,default=ROOT/'src')
    parser.add_argument('--result',type=Path); parser.add_argument('--profile',action='store_true'); parser.add_argument('--no-profile',action='store_true')
    parser.add_argument('--stage',choices=['baseline','reference','optimized','sweep','scaling','report'],default='baseline')
    args=parser.parse_args()
    if args.worker_config: return worker(args)
    if args.stage=='report': return assemble_report(args.result or ROOT/'docs/slocc_phase7_benchmark.json')
    config=json.loads((ROOT/'docs/slocc_phase6_pilot.json').read_text())['configuration']
    output=args.result or ROOT/'data/slocc_generation'/f'phase7-{args.stage}.json'
    if output.exists(): raise FileExistsError(output)
    if args.stage in ('sweep','scaling'):
        sys.path.insert(0,str(ROOT/'src'))
        from xpookynet_slocc.targeted_generator import TargetedSamplingConfig
        def bounded(count,shard):
            half=count//2
            return {'master_seed':20261107,'rows_per_batch':min(64,shard),'rows_per_shard':shard,'row_group_size':min(64,shard),'split_proportions':[.8,.1,.1],
                'execution_backend':{'statevector_backend':'qiskit','observables_backend':'bitmask'},'jobs':[
                {'job_id':'exploratory','engine':'exploratory','config':{'n_qubits':2},'count':half,'max_requests':half,'start_index':0},
                {'job_id':'targeted','engine':'targeted','config':TargetedSamplingConfig(3,'W').to_record(),'count':half,'max_requests':half,'start_index':0}]}
        measurements={}
        pairs=[(2000,k) for k in (100,500,1000)] if args.stage=='sweep' else [(k,1000) for k in (1000,5000,10000)]
        for count,shard in pairs:
            measurements[f'{count}_rows_{shard}_shard']=summary(run_workers(bounded(count,shard),args.package_root,2 if args.stage=='sweep' else 1))
            output.write_text(json.dumps(measurements,indent=2)+'\n')
        return
    if args.stage=='optimized': config['execution_backend']={'statevector_backend':'qiskit','observables_backend':'bitmask'}
    runs=run_workers(config,args.package_root)
    profile=[] if args.no_profile else run_workers(config,args.package_root,1,True)
    output.write_text(json.dumps({'baseline_configuration':config,'timing':summary(runs),'profile_run':profile[0] if profile else None},indent=2)+'\n')

if __name__=='__main__': main()
