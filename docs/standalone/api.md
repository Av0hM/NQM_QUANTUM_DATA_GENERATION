# Public API reference — 1.0.0rc1

Existing public imports remain compatible. Modules are intentionally explicit; internal names beginning `_` are not stable public APIs. `__version__` reports the package version, distinct from scientific algorithm/schema versions.

## Preparation, gates and deterministic generation

```python
from xpookynet_slocc import Gate, prepare_pauli_product, circuit_from_gates
from xpookynet_slocc.random_generator import SamplingConfig, generate_sample
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig, generate_targeted_sample

initial = prepare_pauli_product(['X+', 'Y-', 'Z+'])
circuit = circuit_from_gates(2, [Gate('RY', 0.7, target=0, num_qubits=2)])
sample = generate_sample(SamplingConfig(n_qubits=2, topology_group='G0',
    local_gate_count=4, controlled_gate_count=0), master_seed=123, sample_index=7)
w = generate_targeted_sample(TargetedSamplingConfig(n_qubits=3, target_class='W',
    family='vacuum_w'), master_seed=123, sample_index=7,
    observables_backend='bitmask')
assert w.accepted
```

`Gate.to_record()` and `operation_log` preserve replayable strict operations. Random configuration, master seed and stable index determine sampling independently of batch order. Targeted `.record`, `.classification`, `.certificate`, `.pauli_reference`, `.statevector` and acceptance/rejection information preserve independent evidence.

## Classification and observables

```python
import numpy as np
from xpookynet_slocc.slocc_classifier import classify_pure_state, classify_generated_sample
from xpookynet_slocc.observables import compute_pauli_expectations, pauli_specification
from xpookynet_slocc.fast_observables import compute_fast_pauli_expectations
from xpookynet_slocc.observable_enrichment import enrich_sample_with_observables

bell = np.array([1, 0, 0, 1], dtype=complex) / np.sqrt(2)
classification = classify_pure_state(bell)
assert classification.verified_slocc_class == 'ENTANGLED'
reference = compute_pauli_expectations(bell)
fast = compute_fast_pauli_expectations(bell)
np.testing.assert_allclose(reference.expectations, fast.expectations, atol=1e-14)
assert len(pauli_specification(2).labels) == 15
result = classify_generated_sample(sample)
enriched = enrich_sample_with_observables(sample, result)
```

Statevectors must be normalized and finite. Rejected results are structured; check statuses before using labels. Arbitrary floating-point product/W vectors may need audited boundary certificates. Do not manufacture certificates from desired labels; use existing validated reference/circuit/template mechanisms. Default classification policy is immutable and separately versioned. Complete-vector results carry validation diagnostics, not just numeric arrays.

## Dataset orchestration and verification

```python
import json
from xpookynet_slocc.dataset_pipeline import run_dataset
from xpookynet_slocc.dataset_inspection import inspect_dataset, verify_dataset
from xpookynet_slocc.cli import load_config, resource_estimate

config = load_config('example.json')
plan = resource_estimate(config, './runs')
assert plan['status'] == 'PASS'
# The CLI is recommended for generation because it enforces configured budgets.
# Direct API remains backward compatible and requires caller-managed budgets:
manifest = run_dataset(config['generation'], './runs', 'api-demo')
summary = inspect_dataset('./runs/api-demo')  # no verification implied
verified = verify_dataset('./runs/api-demo')
```

`StreamingParquetWriter`, `dataset_schema`, `adapt_sample` and `export_small_csv` retain their Phase 6 interfaces. Use a single writer and explicit shard/batch limits. `run_dataset(..., resume=True)` requires identical source/environment/scientific configuration. No API permits silently repairing scientific records.

## Scientific auditing and planning

```python
from xpookynet_slocc.release_specification import make_release, validate_release
from xpookynet_slocc.scientific_audit import audit_dataset
from xpookynet_slocc.resource_planner import plan_resources

spec = make_release(config['generation'])  # requires all eight targeted quotas
report = audit_dataset('./runs/api-demo', spec)
release_plan = plan_resources(spec, './runs')
```

`audit_dataset` is read-only and disk-backed; explicit thresholds and coverage limitations remain in the report. `plan_resources` retains historical assumptions for compatibility. The CLI `resource_estimate` uses a separately documented conservative payload allowance and supports partial-class examples. Neither is a universal resource guarantee.

## Evaluation masks

`measurement_masks.observable_mask`, `setting_mask`, and `mask_reference` implement the proposed ideal-data protocol. Export `.features()` only; access `.hidden_targets()` separately. `release_readiness` evaluation proposals and approval assessments do not rewrite committed splits or authorize production.
