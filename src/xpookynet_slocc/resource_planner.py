"""Measured-assumption budgets; checkpoint monitoring is not an OS hard limit."""
import math
from pathlib import Path
import resource
import shutil
import time
from .release_specification import validate_release


def plan_resources(spec: dict, output_dir, *, free_bytes=None) -> dict:
    spec=validate_release(spec); cfg=spec['generation']; budget=spec['budget']
    jobs=cfg['jobs']; exploratory=sum(j['count'] for j in jobs if j['engine']=='exploratory')
    targeted=sum(j['count'] for j in jobs if j['engine']=='targeted')
    maximum_accepted=exploratory+targeted
    maximum_attempts=sum(j['max_requests']*(j['config'].get('max_attempts',1)) for j in jobs)
    expected=exploratory*(1937/2000)+targeted
    shards=sum(math.ceil(j['max_requests']/cfg['rows_per_shard']) for j in jobs)
    parquet=math.ceil(maximum_accepted*6072)
    temporary=cfg['rows_per_shard']*6072*4
    journal=maximum_attempts*4096  # conservative allowance, actual diagnostics vary
    manifest=shards*1024*2
    required=parquet+temporary+journal+manifest
    path=Path(output_dir)
    while not path.exists(): path=path.parent
    free=shutil.disk_usage(path).free if free_bytes is None else free_bytes
    failures=[]
    for value,key in ((maximum_accepted,'max_accepted'),(maximum_attempts,'max_attempts'),(shards,'max_shards'),(required,'max_disk_bytes')):
        if value>budget[key]: failures.append(key.upper()+'_EXCEEDED')
    if free<required+budget['reserve_bytes']: failures.append('INSUFFICIENT_FREE_DISK')
    return {'status':'FAIL' if failures else 'PASS','failures':failures,'expected_accepted':expected,
        'maximum_accepted':maximum_accepted,'maximum_attempts':maximum_attempts,
        'expected_attempts':exploratory+targeted,'maximum_shards':shards,
        'estimated_parquet_bytes':parquet,'temporary_shard_bytes':temporary,'journal_bytes':journal,
        'manifest_bytes':manifest,'estimated_total_bytes':required,'free_bytes':free,
        'runtime_seconds_range':[expected/177.7,expected/177.7*3],
        'completed_resume_seconds_estimate':maximum_accepted*10.8013/9910,
        'assumptions':'6072 compressed bytes/accepted; 177.7 accepted/s; exploratory acceptance .9685; targeted 1.0. Journal allowance 4096 bytes/attempt. Estimates are workload/environment dependent; 3x runtime headroom is planning, not confidence interval.'}


class ResourceGuard:
    """Check before start and at durable writer hooks; never remove/rewrite commits."""
    def __init__(self,spec: dict,output_dir):
        self.spec=validate_release(spec); self.root=Path(output_dir); self.started=time.monotonic(); self.last=self.started
        plan=plan_resources(spec,self.root)
        if plan['status']=='FAIL': raise ValueError('RESOURCE_PREFLIGHT: '+','.join(plan['failures']))
    def __call__(self,stage: str) -> None:
        now=time.monotonic(); b=self.spec['budget']
        if stage!='before_shard_rename' and now-self.last<b['checkpoint_seconds']: return
        self.last=now
        if now-self.started>b['max_runtime_seconds']: raise RuntimeError('RUNTIME_BUDGET_EXCEEDED')
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024>b['max_rss_mib']: raise RuntimeError('RSS_BUDGET_EXCEEDED')
        path=self.root
        while not path.exists(): path=path.parent
        if shutil.disk_usage(path).free<b['reserve_bytes']: raise RuntimeError('LOW_DISK_RESERVE')
        size=sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file()) if self.root.exists() else 0
        if size>b['max_disk_bytes']: raise RuntimeError('DISK_BUDGET_EXCEEDED')
        if sum(1 for _ in self.root.rglob('*.parquet'))>b['max_shards']: raise RuntimeError('SHARD_BUDGET_EXCEEDED')
