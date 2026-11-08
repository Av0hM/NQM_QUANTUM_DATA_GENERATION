"""Bounded release candidate, isolated repeat/recovery runs and scientific audit."""
import argparse
from copy import deepcopy
import cProfile
from hashlib import sha256
import json
from pathlib import Path
import pstats
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xpookynet_slocc.dataset_pipeline import run_dataset,environment
from xpookynet_slocc.random_generator import canonical_json
from xpookynet_slocc.release_specification import make_release,validate_release,release_digest
from xpookynet_slocc.resource_planner import plan_resources,ResourceGuard
from xpookynet_slocc.scientific_audit import audit_dataset
from xpookynet_slocc.release_reporting import render_audit,render_dataset_card
from xpookynet_slocc.parquet_writer import read_commit


def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def prepare(path):
    config=json.loads((ROOT/'docs/slocc_phase6_pilot.json').read_text())['configuration']
    for job in config['jobs']:
        factor=2 if job['engine']=='exploratory' else 10
        job['count']*=factor;job['max_requests']*=factor
    config.update(rows_per_batch=64,rows_per_shard=500,row_group_size=64,
        execution_backend={'statevector_backend':'qiskit','observables_backend':'bitmask'})
    spec=make_release(config);spec['release_revision']=2
    save(path,spec)


def worker(spec,output,name):
    spec=validate_release(spec)
    if spec['provenance']!=environment():raise ValueError('Release source/environment changed; explicitly version a new specification')
    base=output/name; guard=ResourceGuard(spec,base); started=time.perf_counter(); interrupted=None
    if name=='B':
        count=0
        def fault(stage):
            nonlocal count
            guard(stage)
            if stage=='after_shard_rename':
                count+=1
                if count==4:raise RuntimeError('phase8 injected interruption')
        try:run_dataset(spec['generation'],base,'pilot',fault=fault)
        except RuntimeError as exc:
            if str(exc)!='phase8 injected interruption':raise
        else:raise AssertionError('Fault did not fire')
        interrupted=time.perf_counter()-started; resume=time.perf_counter()
        manifest=run_dataset(spec['generation'],base,'pilot',resume=True,fault=guard)
        reconciliation=time.perf_counter()-resume
    else:
        manifest=run_dataset(spec['generation'],base,'pilot',fault=guard); reconciliation=None
    elapsed=time.perf_counter()-started
    start=time.perf_counter(); again=run_dataset(spec['generation'],base,'pilot',resume=True,fault=guard); completed_resume=time.perf_counter()-start
    assert again['commits']==manifest['commits']
    start=time.perf_counter();audit=audit_dataset(base/'pilot',spec);audit_seconds=time.perf_counter()-start
    save(base/'scientific_audit.json',audit)
    result={'generation_seconds':elapsed,'audit_seconds':audit_seconds,'completed_resume_seconds':completed_resume,
        'interrupted_seconds':interrupted,'reconciliation_and_remaining_generation_seconds':reconciliation,
        'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        'disk_bytes':sum(p.stat().st_size for p in (base/'pilot').rglob('*') if p.is_file()),
        'manifest_status':manifest['status'],'source_environment':manifest['environment'],'configuration_hash':manifest['configuration_hash'],
        'audit_sha256':sha256(canonical_json(audit).encode()).hexdigest(),'hashes':audit['hashes'],
        'quality':audit['quality'],'accepted':audit['accepted'],'rejected':audit['rejected'],
        'timings':manifest['last_execution_timings']}
    save(base/'performance.json',result)
    print(name,result['accepted'],result['rejected'],f'{elapsed:.2f}s generation, {audit_seconds:.2f}s audit',flush=True)


def shard_scaling(spec,output):
    """Comparable 600 accepted targeted rows; three repeated independent runs."""
    configs=[j for j in spec['generation']['jobs'] if j['engine']=='targeted' and j['config']['target_class'] in ('ENTANGLED','W')][:2]
    results={}
    with tempfile.TemporaryDirectory(prefix='slocc-metadata-') as temp:
        for size in (50,150,300):
            trials=[]
            for rep in range(3):
                config=deepcopy(spec['generation']);config['jobs']=deepcopy(configs)
                for j in config['jobs']:j.update(count=300,max_requests=900)
                config.update(rows_per_shard=size,rows_per_batch=32,row_group_size=32)
                runid=f's{size}r{rep}';root=Path(temp)/runid
                start=time.perf_counter();manifest=run_dataset(config,temp,runid);generation=time.perf_counter()-start
                start=time.perf_counter();list(root.iterdir());opening=time.perf_counter()-start
                start=time.perf_counter();json.loads((root/'manifest.json').read_text());parsing=time.perf_counter()-start
                start=time.perf_counter()
                for path in root.glob('*/*q/*.commit.json'):read_commit(path)
                journal=time.perf_counter()-start
                start=time.perf_counter()
                with sqlite3.connect(f'file:{root}/.work.sqlite?mode=ro',uri=True) as db:
                    ids=[v[0] for v in db.execute('SELECT work_id FROM work LIMIT 100')]
                    for key in ids:assert db.execute('SELECT accepted FROM work WHERE work_id=?',(key,)).fetchone()
                lookup=time.perf_counter()-start
                start=time.perf_counter();run_dataset(config,temp,runid,resume=True);resume=time.perf_counter()-start
                # Independent interrupted/reconciled run at the same shard count.
                interrupted_id=runid+'i';run_dataset(config,temp,interrupted_id,stop_after_commits=1)
                profiler=cProfile.Profile();start=time.perf_counter();profiler.enable()
                run_dataset(config,temp,interrupted_id,resume=True);profiler.disable();interrupted_resume=time.perf_counter()-start
                stats=pstats.Stats(profiler)
                breakdown={name:sum(v[3] for (_,_,f),v in stats.stats.items() if f==name) for name in ('recover','_scan','read_commit','publish_manifest')}
                trials.append({'accepted':manifest['committed_samples'],'shards':len(manifest['shards']),'generation_seconds':generation,
                    'open_directory_seconds':opening,'parse_manifest_seconds':parsing,'read_commit_journal_seconds':journal,
                    'identity_lookup_100_seconds':lookup,'completed_resume_seconds':resume,'interrupted_resume_including_remaining_generation_profiled_seconds':interrupted_resume,
                    'reconciliation_profile_cumulative_seconds':breakdown,'manifest_bytes':(root/'manifest.json').stat().st_size,
                    'journal_bytes':sum(p.stat().st_size for p in root.glob('*/*q/*.commit.json'))})
            results[str(size)]=trials
            print('metadata shard size',size,flush=True)
    save(output,{'rows_per_trial':600,'repetitions':3,'results':results,'note':'Directory/list/parse/journal/lookup are microtimings. Completed resume is unprofiled. Interrupted resume includes remaining generation and profiler overhead; cumulative profile functions overlap. No durability changes.'})


def complete_report(report):
    """Add transparent derived summaries; never edit scientific rows or audits."""
    import math
    import statistics
    audit=report['audit']; spec=report['release_specification']
    report['missing_classes']={}
    report['acceptance_by_engine']={}
    for engine in ('exploratory','targeted'):
        stats=[audit['jobs'][j['job_id']] for j in spec['generation']['jobs'] if j['engine']==engine]
        attempts=sum(s['attempts'] for s in stats); accepted=sum(s['accepted'] for s in stats)
        report['acceptance_by_engine'][engine]={'attempts':attempts,'accepted':accepted,'rejected':attempts-accepted,'acceptance_rate':accepted/attempts}
        for n,classes in spec['classes'].items():
            report['missing_classes'][f'{engine}/{n}q']=[c for c in classes if not audit['class_counts'].get(f'{engine}/{n}q/{c}',0)]
    report['metadata_scaling_medians']={size:{key:statistics.median(r[key] for r in rows) for key in rows[0] if isinstance(rows[0][key],(int,float))} for size,rows in report['metadata_scaling']['results'].items()}
    proposal=report['million_scale_proposal']
    rate=report['acceptance_by_engine']['exploratory']['acceptance_rate']
    proposal.update(exploratory_requests=math.ceil(200000/rate),expected_exploratory_accepted=math.ceil(200000/rate)*rate,
        observed_pilot_bytes_per_accepted=audit['storage']['bytes_per_accepted'],
        compressed_bytes_estimate=math.ceil(1000000*audit['storage']['bytes_per_accepted']),
        recommended_disk_budget_bytes=40000000000,dataset_disk_ceiling_proposal_bytes=20000000000,
        audit_scratch_allowance_proposal_bytes=10000000000,additional_headroom_bytes=10000000000,
        max_accepted_proposal=1010000,max_attempts_proposal=3000000,max_shards_proposal=1500,
        max_rss_mib_proposal=2048,max_runtime_seconds_proposal=43200,rows_per_shard_proposal=1000,
        targeted_outer_requests_per_class_proposal=110000,
        qualification='Proposal only. Observed exploratory acceptance and bytes/row are mixture/environment dependent. Audit scratch and runtime are not calibrated at million scale. 40 GB working budget plus 5 GB free reserve; a separate validated release configuration and authorization are required.')
    seconds=statistics.median(report['experiments'][name]['generation_seconds'] for name in ('A','C'))
    hours=1000000/(audit['accepted']/seconds)/3600
    proposal['generation_hours_range']=[hours,3*hours]
    report['release_readiness']={'status':audit['quality']['status'],'candidate_valid':not audit['quality']['failures'],
        'production_authorized':False,'review_required':['two cross-split high-fidelity neighbors','approximate duplicate-search coverage','restricted family and held-out-family coverage','million-scale catalog and audit scratch/runtime budgets'],
        'canonical_dataset':'A/pilot; B/C are verification replicas and must not be concatenated'}
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--spec',type=Path,default=ROOT/'configs/slocc_release_candidate.json')
    p.add_argument('--output',type=Path,default=ROOT/'datasets/slocc/release_candidate_v2')
    p.add_argument('--prepare',action='store_true');p.add_argument('--worker',choices=['A','B','C']);p.add_argument('--scaling',action='store_true');p.add_argument('--assemble',action='store_true')
    args=p.parse_args()
    if args.prepare:prepare(args.spec);return
    spec=json.loads(args.spec.read_text())
    if args.worker:worker(spec,args.output,args.worker);return
    if args.scaling:shard_scaling(spec,args.output/'metadata_scaling.json');return
    if not args.assemble:
        preflight=plan_resources(spec,args.output)
        if preflight['status']=='FAIL':raise ValueError(preflight)
        for name in ('A','B','C'):
            subprocess.run([sys.executable,__file__,'--spec',str(args.spec),'--output',str(args.output),'--worker',name],check=True)
        subprocess.run([sys.executable,__file__,'--spec',str(args.spec),'--output',str(args.output),'--scaling'],check=True)
    experiments={name:json.loads((args.output/name/'performance.json').read_text()) for name in ('A','B','C')}
    equal=all(all(value[k]==experiments['A'][k] for k in ('hashes','audit_sha256','configuration_hash','source_environment','accepted','rejected')) for value in experiments.values())
    audit=json.loads((args.output/'A/scientific_audit.json').read_text())
    if not equal:audit['quality']['status']='FAIL';audit['quality']['failures'].append('REPRODUCIBILITY_MISMATCH')
    report={'version':'slocc_phase8_report_v1','release_specification':spec,'audit':audit,'experiments':experiments,
        'reproducibility':{'equal':equal,'comparison':'sorted full logical records, IDs, Pauli values, splits, full work-unit evidence, audit hash, source and config digests'},
        'system':__import__('benchmark_slocc_phase7').system_metadata(),'resource_preflight':plan_resources(spec,args.output),'metadata_scaling':json.loads((args.output/'metadata_scaling.json').read_text()),
        'million_scale_proposal':{'authorized':False,'targeted_accepted_quotas':{c:100000 for c in spec['targeted_quotas']},
            'exploratory_requests':206505,'expected_exploratory_accepted':200000,'expected_total_accepted':1000000,
            'compressed_bytes_estimate':6072000000,'recommended_disk_budget_bytes':20000000000,'free_space_reserve_bytes':5000000000,
            'generation_hours_range':[1000000/177.7/3600,3*1000000/177.7/3600],
            'qualification':'Exploratory class counts remain natural; 206505 requests at .9685 acceptance is an estimate, not a quota guarantee. All quantities require a separately reviewed configuration.'},
        'verification':{}}
    report=complete_report(report)
    save(ROOT/'docs/slocc_phase8_audit.json',report)
    for path,text in ((ROOT/'docs/slocc_phase8_audit.md',render_audit(report)),(ROOT/'docs/slocc_dataset_release_candidate.md',render_dataset_card(report,spec))):
        with path.open('x') as stream:stream.write(text)
    if not equal or audit['quality']['status']=='FAIL':raise SystemExit('Release audit has mandatory failures; inspect reports')

if __name__=='__main__':main()
