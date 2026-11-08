"""Run with the installed wheel's Python, from outside the repository, no PYTHONPATH."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time


def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    import xpookynet_slocc
    from xpookynet_slocc.dataset_pipeline import environment
    from xpookynet_slocc.release_specification import make_release
    from xpookynet_slocc.random_generator import canonical_json
    assert 'site-packages' in xpookynet_slocc.__file__,xpookynet_slocc.__file__
    assert not os.environ.get('PYTHONPATH')
    args.output.mkdir(parents=True,exist_ok=False)
    cli=str(Path(sys.executable).with_name('xpookynet-slocc'))
    config=json.loads(args.config.read_text());spec=make_release(config['generation'])
    specpath=args.output/'scientific_spec.json';specpath.write_text(json.dumps(spec,indent=2))
    def run(words,name):
        start=time.perf_counter()
        completed=subprocess.run([cli,*map(str,words)],capture_output=True,text=True)
        (args.output/(name+'.stdout.json')).write_text(completed.stdout)
        (args.output/(name+'.stderr.txt')).write_text(completed.stderr)
        if completed.returncode:raise RuntimeError(f'{name}: {completed.stderr}')
        return json.loads(completed.stdout),time.perf_counter()-start
    experiments={}
    for experiment in 'ABC':
        base=args.output/experiment
        words=['--config',args.config,'--output-dir',base,'--run-id','pilot']
        first_seconds=0
        if experiment=='B':
            first,first_seconds=run(['generate',*words,'--stop-after-commits','4'],'B-interrupted')
            assert first['status']=='INTERRUPTED'
            manifest,seconds=run(['resume',*words],'B-resumed')
        else:manifest,seconds=run(['generate',*words],experiment+'-generated')
        root=base/'pilot'
        verified,verify_seconds=run(['verify','--run-dir',root],experiment+'-verified')
        audit,audit_seconds=run(['audit','--run-dir',root,'--spec',specpath],experiment+'-audit')
        assert not audit['quality']['failures'],audit['quality']
        _,resume_seconds=run(['resume',*words],experiment+'-completed-resume')
        reverified,_=run(['verify','--run-dir',root],experiment+'-reverified')
        assert verified==reverified
        disk=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
        parquet=sum(p.stat().st_size for p in root.rglob('*.parquet'))
        experiments[experiment]={'accepted':manifest['committed_samples'],'rejected':manifest['rejected_attempts'],
            'class_counts':manifest['classes'],'rejection_reasons':manifest['rejection_reasons'],
            'generation_wall_seconds':seconds+first_seconds,'resume_with_remaining_work_seconds':seconds if experiment=='B' else None,
            'completed_resume_seconds':resume_seconds,'verify_seconds':verify_seconds,'audit_seconds':audit_seconds,
            'timings':manifest['last_execution_timings'],'disk_bytes':disk,'parquet_bytes':parquet,
            'bytes_per_accepted':parquet/manifest['committed_samples'],'accepted_per_second':manifest['committed_samples']/(seconds+first_seconds),
            'hashes':audit['hashes'],'audit_canonical_sha256':hashlib.sha256(canonical_json(audit).encode()).hexdigest(),
            'child_process_peak_rss_mib_high_water':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024}
        print(experiment,experiments[experiment]['accepted'],experiments[experiment]['rejected'],flush=True)
    equality=all(experiments[k]['hashes']==experiments['A']['hashes'] and experiments[k]['audit_canonical_sha256']==experiments['A']['audit_canonical_sha256'] for k in 'BC')
    assert equality
    shard=next((args.output/'A/pilot/exploratory/2q').glob('*.parquet'))
    run(['export-csv','--shard',shard,'--output',args.output/'diagnostic.csv','--max-rows','200'],'csv')
    report={'version':'1.0.0rc1','installed_import':xpookynet_slocc.__file__,'executable':sys.executable,
        'environment':environment(),'configuration':config,'experiments':experiments,'logical_and_audit_equality':equality,
        'dependency_installation':'Wheel installed with pip --no-index --no-deps into isolated venv; validated dependency trees copied offline. Fresh dependency resolution unavailable due DNS restrictions.'}
    (args.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
