"""Small real run-manager recovery benchmark, isolated from release candidate."""
from pathlib import Path
import json
import resource
import tempfile
import time
from xpookynet_slocc.dataset_pipeline import run_dataset
from xpookynet_slocc.release_readiness import iter_records
from xpookynet_slocc.parquet_writer import read_commit

ROOT=Path(__file__).resolve().parents[1]

def main():
    results=[]
    base=json.loads((ROOT/'configs/slocc_dataset_small.json').read_text())
    base['jobs']=base['jobs'][:1];base['jobs'][0]['count']=240;base['jobs'][0]['max_requests']=240
    base['execution_backend']={'statevector_backend':'qiskit','observables_backend':'bitmask'}
    for shard_size in (1,10,120):
        for repetition in range(3):
            config={**base,'rows_per_shard':shard_size,'rows_per_batch':min(8,shard_size),'row_group_size':min(8,shard_size)}
            with tempfile.TemporaryDirectory(prefix='slocc-review-real-') as tmp:
                start=time.perf_counter();run_dataset(config,tmp,'run');generation=time.perf_counter()-start
                root=Path(tmp)/'run';start=time.perf_counter();manifest=json.loads((root/'manifest.json').read_text());parse=time.perf_counter()-start
                start=time.perf_counter();entries=[read_commit(p) for p in root.glob('*/*q/*.commit.json')];replay=time.perf_counter()-start
                start=time.perf_counter();next(iter_records(root));first_batch=time.perf_counter()-start
                before=[{k:v for k,v in r.items() if k!='run_id'} for r in iter_records(root)]
                start=time.perf_counter();run_dataset(config,tmp,'run',resume=True);resume=time.perf_counter()-start
                assert before==[{k:v for k,v in r.items() if k!='run_id'} for r in iter_records(root)]
                # Actual interruption after publication but before manifest update.
                fired=False
                def fault(stage):
                    nonlocal fired
                    if stage=='before_manifest_update' and not fired:
                        fired=True;raise RuntimeError('REVIEW_INJECTED_INTERRUPTION')
                start=time.perf_counter()
                try:run_dataset(config,tmp,'interrupted',fault=fault)
                except RuntimeError as exc:
                    if str(exc)!='REVIEW_INJECTED_INTERRUPTION':raise
                interruption=time.perf_counter()-start
                assert fired
                start=time.perf_counter();run_dataset(config,tmp,'interrupted',resume=True);recovery=time.perf_counter()-start
                assert before==[{k:v for k,v in r.items() if k!='run_id'} for r in iter_records(Path(tmp)/'interrupted')]
                recovered=json.loads((Path(tmp)/'interrupted/manifest.json').read_text())
                assert {k:manifest[k] for k in ('attempts','accepted_attempts','rejected_attempts','classes')}=={k:recovered[k] for k in ('attempts','accepted_attempts','rejected_attempts','classes')}
                results.append({'full_logical_records_equal_excluding_run_id':True,'attempt_and_class_accounting_equal':True,'kind':'real_240_request_exploratory_run','rows_per_shard':shard_size,'repetition':repetition,
                    'accepted':manifest['accepted_attempts'],'rejected':manifest.get('rejected_attempts'), 'shards':len(manifest['shards']),
                    'commits':len(entries),'generation_seconds':generation,'manifest_parse_seconds':parse,
                    'commit_read_and_digest_seconds':replay,'first_scientific_batch_seconds':first_batch,
                    'completed_resume_seconds':resume,'interruption_seconds':interruption,
                    'interrupted_resume_including_remaining_generation_seconds':recovery,
                    'manifest_bytes':(root/'manifest.json').stat().st_size,
                    'identity_index_bytes':sum(p.stat().st_size for p in root.rglob('.ids.sqlite')),
                    'work_index_bytes':sum(p.stat().st_size for p in root.rglob('.work.sqlite')),
                    'disk_bytes':sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),
                    'logical_ids_pauli_splits_equal':True,'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024})
                print(json.dumps(results[-1]),flush=True)
    (ROOT/'data/slocc_generation/phase8_1/real_catalog.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
