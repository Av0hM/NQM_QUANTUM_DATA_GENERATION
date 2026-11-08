"""Full Phase 6 workload using the explicit bitmask backend; temporary datasets."""
import json
from pathlib import Path
import sys
import tempfile
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xpookynet_slocc.dataset_pipeline import run_dataset
from xpookynet_slocc.parquet_writer import StorageIntegrityError
from run_slocc_phase6_pilot import summarize


def main():
    output=ROOT/'data/slocc_generation/phase7-durability.json'
    if output.exists(): raise FileExistsError(output)
    config=json.loads((ROOT/'docs/slocc_phase6_pilot.json').read_text())['configuration']
    config['execution_backend']={'statevector_backend':'qiskit','observables_backend':'bitmask'}
    results={}
    with tempfile.TemporaryDirectory(prefix='slocc-phase7-durable-') as directory:
        base=Path(directory)
        for name in ('normal','interrupted','fresh'):
            root=base/name; start=time.perf_counter()
            if name=='interrupted':
                count=0
                def fault(stage):
                    nonlocal count
                    if stage=='after_shard_rename':
                        count+=1
                        if count==4: raise RuntimeError('phase7 controlled interruption')
                try:run_dataset(config,root,'run',fault=fault)
                except RuntimeError as exc:
                    if str(exc)!='phase7 controlled interruption': raise
                else: raise AssertionError('Fault did not fire')
                manifest=run_dataset(config,root,'run',resume=True)
            else:manifest=run_dataset(config,root,'run')
            results[name]=summarize(root/'run',manifest)
            results[name]['wall_seconds']=time.perf_counter()-start
            again=run_dataset(config,root,'run',resume=True)
            assert again['commits']==manifest['commits']
            print(name,manifest['committed_samples'],flush=True)
        keys=('sample_ids_sha256','logical_sha256','pauli_sha256','splits_sha256','class_counts','rejection_reasons','attempts')
        equal=all(all(result[k]==results['normal'][k] for k in keys) for result in results.values())
        path=base/'fresh'/'run'/manifest['shards'][0]['path']
        path.write_bytes(path.read_bytes()[:-8])
        try:run_dataset(config,base/'fresh','run',resume=True)
        except StorageIntegrityError as exc: corruption=str(exc)
        else: raise AssertionError('Corruption undetected')
    output.write_text(json.dumps({'logical_equality':equal,'corruption_detected':corruption,'experiments':results},indent=2)+'\n')
    if not equal:raise AssertionError('Recovery parity failed')

if __name__=='__main__':main()
