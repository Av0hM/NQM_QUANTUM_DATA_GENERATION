"""Canonical non-destructive command line for bounded local research runs."""
import argparse
import json
import math
from pathlib import Path
import resource
import shutil
import sqlite3
import sys
import time
from . import __version__
from .dataset_pipeline import run_dataset, validate_run_config, environment
from .dataset_inspection import verify_dataset, inspect_dataset
from .dataset_csv import export_small_csv
from .scientific_audit import audit_dataset
from .release_specification import validate_release

BUDGET_KEYS={'max_accepted','max_attempts','max_disk_bytes','reserve_bytes','max_rss_mib','max_runtime_seconds','max_shards','checkpoint_seconds'}


def load_config(path) -> dict:
    value=json.loads(Path(path).read_text())
    if set(value)!={'version','generator_versions','generation','budget'} or value['version']!='slocc_cli_config_v1':
        raise ValueError('Expected versioned CLI configuration with generation and explicit budget')
    if value['generator_versions']!=['exploratory_v1','targeted_v1']:raise ValueError('Unsupported generator versions')
    value['generation']=validate_run_config(value['generation'])
    budget=value['budget']
    if set(budget)!=BUDGET_KEYS or any(type(v) is not int or v<=0 for v in budget.values()):raise ValueError('Positive integer resource budgets required')
    return value


def resource_estimate(config: dict, output_dir) -> dict:
    cfg=config['generation'];b=config['budget'];jobs=cfg['jobs']
    accepted=sum(j['count'] for j in jobs);attempts=sum(j['max_requests']*j['config'].get('max_attempts',1) for j in jobs)
    shards=sum(math.ceil(j['max_requests']/cfg['rows_per_shard']) for j in jobs)
    estimate=accepted*13270+attempts*4096+cfg['rows_per_shard']*13270*4+shards*2048
    ancestor=Path(output_dir).resolve()
    while not ancestor.exists():ancestor=ancestor.parent
    free=shutil.disk_usage(ancestor).free
    errors=[]
    for actual,key in ((accepted,'max_accepted'),(attempts,'max_attempts'),(shards,'max_shards'),(estimate,'max_disk_bytes')):
        if actual>b[key]:errors.append(key+'_EXCEEDED')
    if free<estimate+b['reserve_bytes']:errors.append('INSUFFICIENT_FREE_DISK')
    return {'status':'FAIL' if errors else 'PASS','failures':errors,'maximum_accepted':accepted,'maximum_attempts':attempts,
            'estimated_bytes':estimate,'free_bytes':free,'maximum_shards':shards,
            'assumptions':'13270 payload bytes/accepted (~2x Phase 8 measured), 4096 metadata bytes/attempt, four temporary shards. Planning estimate, not a hard upper bound; audit scratch excluded.'}


class BudgetGuard:
    def __init__(self, config, root):
        self.b=config['budget'];self.root=Path(root);self.start=self.last=time.monotonic()
    def __call__(self, stage):
        now=time.monotonic()
        if stage!='before_shard_rename' and now-self.last<self.b['checkpoint_seconds']:return
        self.last=now
        if now-self.start>self.b['max_runtime_seconds']:raise RuntimeError('RUNTIME_BUDGET_EXCEEDED')
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024>self.b['max_rss_mib']:raise RuntimeError('RSS_BUDGET_EXCEEDED')
        if shutil.disk_usage(self.root).free<self.b['reserve_bytes']:raise RuntimeError('LOW_DISK_RESERVE')
        if sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file())>self.b['max_disk_bytes']:raise RuntimeError('DISK_BUDGET_EXCEEDED')
        if len(list(self.root.glob('*/*q/*.parquet')))>self.b['max_shards']:raise RuntimeError('SHARD_BUDGET_EXCEEDED')


def parser():
    p=argparse.ArgumentParser(prog='xpookynet-slocc',description='Ideal pure 2Q/3Q research datasets. No implicit generation or destructive commands.')
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('generate','resume'):
        cmd=sub.add_parser(name,help='Bounded generation' if name=='generate' else 'Resume identical scientific configuration and environment')
        cmd.add_argument('--config',type=Path,required=True);cmd.add_argument('--output-dir',type=Path,required=True);cmd.add_argument('--run-id',required=True)
        cmd.add_argument('--dry-run',action='store_true');cmd.add_argument('--stop-after-commits',type=int,help='Controlled checkpoint for a recovery experiment')
    for name in ('verify','inspect','audit'):
        cmd=sub.add_parser(name);cmd.add_argument('--run-dir',type=Path,required=True)
        if name=='audit':cmd.add_argument('--spec',type=Path,required=True,help='Explicit complete scientific release specification')
        cmd.add_argument('--report',type=Path,help='Create a new JSON report; existing files are never overwritten')
    cmd=sub.add_parser('export-csv');cmd.add_argument('--shard',type=Path,action='append',required=True);cmd.add_argument('--output',type=Path,required=True);cmd.add_argument('--max-rows',type=int,required=True)
    sub.add_parser('version');sub.add_parser('help')
    return p


def main(argv=None) -> int:
    p=parser();args=p.parse_args(argv)
    try:
        if args.command=='help':p.print_help();return 0
        if args.command=='version':result={'package_version':__version__,'environment':environment()}
        elif args.command in ('generate','resume'):
            config=load_config(args.config);estimate=resource_estimate(config,args.output_dir)
            if estimate['status']=='FAIL':raise ValueError('RESOURCE_PREFLIGHT: '+','.join(estimate['failures']))
            if args.stop_after_commits is not None and args.stop_after_commits<=0:raise ValueError('Positive checkpoint count required')
            if args.dry_run:result={'estimate':estimate,**run_dataset(config['generation'],args.output_dir,args.run_id,dry_run=True)}
            else:
                result=run_dataset(config['generation'],args.output_dir,args.run_id,resume=args.command=='resume',
                    fault=BudgetGuard(config,args.output_dir/args.run_id),stop_after_commits=args.stop_after_commits)
        elif args.command=='inspect':result=inspect_dataset(args.run_dir)
        elif args.command=='verify':result=verify_dataset(args.run_dir)
        elif args.command=='audit':result=audit_dataset(args.run_dir,validate_release(json.loads(args.spec.read_text())))
        else:result={'exported_rows':export_small_csv(args.shard,args.output,max_rows=args.max_rows)}
        output=json.dumps(result,indent=2,allow_nan=False)+'\n'
        if getattr(args,'report',None):
            with args.report.open('x') as handle:handle.write(output)
        print(output,end='')
        return 1 if result.get('status') in ('FAIL','BUDGET_EXHAUSTED') or result.get('quality',{}).get('status')=='FAIL' else 0
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,sqlite3.Error) as exc:
        print(f'xpookynet-slocc: {type(exc).__name__}: {exc}',file=sys.stderr);return 1

if __name__=='__main__':raise SystemExit(main())
