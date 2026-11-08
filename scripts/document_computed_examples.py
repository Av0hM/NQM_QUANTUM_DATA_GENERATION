"""Regenerate two bounded documentation fixtures; never touch research datasets."""
from pathlib import Path
import argparse
import contextlib
import io
import json
import tempfile
import numpy as np
import pyarrow.parquet as pq
from xpookynet_slocc.random_generator import SamplingConfig, generate_sample
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig, generate_targeted_sample
from xpookynet_slocc.slocc_classifier import classify_generated_sample
from xpookynet_slocc.fast_observables import compute_fast_pauli_expectations
from xpookynet_slocc.dataset_schema import dataset_schema, adapt_sample
from xpookynet_slocc.dataset_pipeline import run_dataset, source_digest
from xpookynet_slocc.dataset_inspection import verify_dataset
from xpookynet_slocc.cli import parser

ROOT=Path(__file__).resolve().parents[1]

def generate():
    ec=SamplingConfig(n_qubits=2,topology_group='G3',local_gate_count=4,controlled_gate_count=3)
    wc=TargetedSamplingConfig(n_qubits=3,target_class='W',family='vacuum_w')
    e=generate_sample(ec,master_seed=123,sample_index=7)
    w=generate_targeted_sample(wc,master_seed=123,sample_index=7,observables_backend='bitmask')
    c=classify_generated_sample(e);p=compute_fast_pauli_expectations(e.statevector)
    assert c.validation_status=='ACCEPTED' and w.accepted
    cfg={'master_seed':123,'jobs':[{'job_id':label,'engine':engine,'config':conf.to_record(),'count':1,'max_requests':1,'start_index':7,'index_step':1} for label,engine,conf in [('e2','exploratory',ec),('w3','targeted',wc)]], 'rows_per_batch':1,'rows_per_shard':2,'row_group_size':1,'split_proportions':[.8,.1,.1], 'execution_backend':{'statevector_backend':'qiskit','observables_backend':'bitmask'}}
    rows=[adapt_sample(e,c,p,run_id='walkthrough'),adapt_sample(w,run_id='walkthrough')]
    with tempfile.TemporaryDirectory(prefix='slocc-doc-walkthrough-') as tmp:
        manifest=run_dataset(cfg,tmp,'walkthrough')
        verified=verify_dataset(Path(tmp)/'walkthrough')
        reread={r['sample_id']:r for shard in (Path(tmp)/'walkthrough').glob('*/*q/*.parquet') for r in pq.read_table(shard).to_pylist()}
        for row in rows: assert reread[row['sample_id']]==row
        assert verified['status']=='PASS'
    value={'source_sha256':source_digest(),'configuration':cfg,'samples':[],'verification':{'status':verified['status'],'rows':len(reread)}}
    for sample,cl,ref,row in [(e,c,p,rows[0]),(w,w.classification,w.pauli_reference,rows[1])]:
        value['samples'].append({'record':sample.record,'statevector_real_imag':[[float(x.real),float(x.imag)] for x in sample.statevector.data], 'classification':cl.to_record(),'pauli_reference':ref.to_record(),'storage_record':row})
    return value

def write_docs(value):
    fixture=ROOT/'docs/validation/fixtures/documented_samples.json';fixture.parent.mkdir(exist_ok=True)
    fixture.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    lines=['# End-to-end computed walkthrough','','These are actual deterministic outputs from `scripts/document_computed_examples.py`, not invented records. The complete source/storage records and unrounded float64 references are in the [fixture](../validation/fixtures/documented_samples.json). The script generates only two samples in a temporary run, verifies its manifest, reads both Parquet rows and checks exact Python-record equality. No frozen output is changed.','',
    'Reproduce from the checkout:','','```bash','PYTHONPATH=src .venv/bin/python scripts/document_computed_examples.py --check','```','','Master seed is 123 and sample index is 7 for both independent configurations. Source digest is `'+value['source_sha256']+'`. Displayed table decimals are rounded for reading only; persisted fixture values are not rounded.','']
    for item in value['samples']:
        r=item['record'];c=item['classification'];p=item['pauli_reference'];row=item['storage_record']
        lines += [f"## {r['n_qubits']}Q {r['generator_engine']}: {c['verified_slocc_class']}",'','Configuration:','','```json',json.dumps(r['sampling_config'],indent=2),'```','',f"Sample ID: `{r['sample_id']}`. Initial q0-first labels: `{r['initial_pauli_labels']}`. Logical depth: {r['logical_circuit_depth']}. Split: `{row['split']}`.",'',f"### {r['n_qubits']}Q complete chronological gate log",'','| Position | Gate | Radians | Control | Target |','|---:|---|---:|---:|---:|']
        for i,g in enumerate(r['ordered_gate_sequence']):lines.append(f"| {i} | {g['name']} | {g['angle']:.12g} | {g['control']} | {g['target']} |")
        lines += ['',f"### {r['n_qubits']}Q simulated statevector",'','Components below are [real, imaginary], ascending Qiskit basis index.','','```json',json.dumps(item['statevector_real_imag'],indent=2),'```','',f"Independent status `{c['validation_status']}`; concurrence `{c['concurrence']}`; three-tangle `{c['three_tangle']}`. Schmidt spectra `{c['schmidt_singular_values']}`. Certificate `{c['certificate']['type']}` / `{c['certificate']['status']}`.",'',f"### {r['n_qubits']}Q complete Pauli reference",'','| Observable | Expectation |','|---|---:|']
        lines += [f'| {label} | {number:.12g} |' for label,number in zip(p['ordered_pauli_labels'],p['expectations'],strict=True)]
        lines += ['',f"Squared sum `{p['squared_expectation_sum']}`; status `{p['validation_status']}`. The adapter preserves the same sample ID, gate log and class; fixed-size Arrow references round-trip exactly. Full typed row and certificate evidence are in the fixture.",'']
        if r['n_qubits']==3:lines += ['The W log contains initial preparation, explicit inverse adaptation, the vacuum-W core, RZ phases and local Euler rotations. Its certificate reconstructs those stages, binds exact replay and checks the independent analytical vector. The requested W label is never substituted for classification.','']
    lines += ['## Publication and read-back','','The run manager writes one partition for exploratory 2Q and one for targeted 3Q. Each closed shard is validated, synchronized, covered by a durable intent, atomically published and committed. The manifest records both work units. `verify_dataset` returned PASS; two read-back rows exactly matched `adapt_sample` output, including nested evidence. Temporary files are discarded after the check; the documentation fixture is a small scientific example, not a production dataset.','', 'The low-level enrichment API expects the caller to attach the classification result for the same state; its structured checks do not authenticate an arbitrary external result. Use the integrated generator/pipeline rather than mixing unrelated objects.']
    (ROOT/'docs/architecture/end_to_end_walkthrough.md').write_text('\n'.join(lines)+'\n')
    schema=['# Actual Arrow schema reference','','Generated from `dataset_schema(2)` and `(3)` without changing the package. Nullability reflects the schema; semantic constraints additionally live in `validate_record`.','']
    for n in (2,3):
        s=dataset_schema(n);schema += [f'## {n}Q','','| Field | Arrow type | Nullable |','|---|---|---|']
        schema += [f'| `{f.name}` | `{str(f.type)}` | {f.nullable} |' for f in s]
        schema += ['','Schema metadata:','','```json',json.dumps({k.decode():v.decode() for k,v in s.metadata.items()},indent=2),'```','']
    (ROOT/'docs/architecture/schema_reference.md').write_text('\n'.join(schema)+'\n')
    cli=['# CLI reference','','Captured from the implemented argparse interface, not inferred from historical scripts. Run `xpookynet-slocc COMMAND --help` for the same option declarations. No destructive command is provided.','']
    for command in (None,'generate','resume','verify','audit','inspect','export-csv','version','help'):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            try:parser().parse_args(([command] if command else [])+['--help'])
            except SystemExit as exc:assert exc.code==0
        cli += [f"## {command or 'Top-level'}",'','```text',out.getvalue().rstrip(),'```','']
    cli += ['## Exit codes and semantics','','Argparse usage errors return 2. Runtime/configuration/storage failures and FAIL assessments return 1. Successful operations and audit WARN return 0; zero exit is not scientific approval. Report/CSV files are created exclusively. `--dry-run` validates and estimates without generation. `--stop-after-commits` must be positive. `resume` checks compatible source/environment/configuration. See [quickstart](quickstart.md) for exercised command sequences and [configuration](configurations.md) for budgets.']
    (ROOT/'docs/user-guide/cli_reference.md').write_text('\n'.join(cli)+'\n')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args()
    value=generate()
    if args.check:
        old=json.loads((ROOT/'docs/validation/fixtures/documented_samples.json').read_text())
        assert value==old, 'Documentation fixture differs from current deterministic outputs'
        print('PASS: two generated samples, classification, complete references, storage round trips and fixture equality')
    else:write_docs(value)
