# Module reference

Generated signatures and docstrings are descriptive navigation, not a promise that every non-underscore helper is a stable API. Supported examples are in the [standalone API](../standalone/api.md). See the [layer map](system_architecture.md) for call flow.

## `__init__`

[Implementation](../../src/xpookynet_slocc/__init__.py)

XpookyNet ideal pure-state generator; scientific contracts remain versioned separately.

**Dependencies:** `gates`, `initial_states`

**Static callers and tests:**


**Notebook imports:** none directly found.

## `classification_certificates`

[Implementation](../../src/xpookynet_slocc/classification_certificates.py)

Replay-bound evidence, never a claimed target class.

Exact-reference certificates concern the ideal local-unitary orbit of the
specified binary-rational amplitudes. Replay equality binds that model to the
floating representation; approximate matching is intentionally forbidden.

### `ReferenceCertificate`

Exact reference amplitudes, followed only by logged local rotations.

```text
base_amplitudes: tuple[complex, ...]
local_operations: tuple[Gate, ...] = ()
global_phase: float = 0.0
origin: str = 'explicit analytical reference'
```

`replay(self)`

See linked implementation for exact behavior.

### `CircuitCertificate`

Product |0...0> input and full strict-gate log; cuts proven by no crossing.

```text
n_qubits: int
operations: tuple[Gate, ...]
origin: str = 'full logical circuit replay'
global_phase: float = 0.0
```

`replay(self)`

See linked implementation for exact behavior.

```text
validate_certificate(certificate, a, policy)
```

Return audit data and exact zero-cut/tangle evidence, or raise ValueError.

**Dependencies:** `dataclasses`, `fractions`, `gates`, `hashlib`, `itertools`, `json`, `math`, `numpy`, `qiskit.quantum_info`, `slocc_invariants`, `w_certificate`

**Static callers and tests:**

- [src/xpookynet_slocc/slocc_classifier.py](../../src/xpookynet_slocc/slocc_classifier.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [tests/slocc_generation/test_slocc_classifier.py](../../tests/slocc_generation/test_slocc_classifier.py)

**Notebook imports:** 05_slocc_classification.ipynb.

## `classification_policy`

[Implementation](../../src/xpookynet_slocc/classification_policy.py)

Float64 error allowances are separate from dataset-quality margins.

### `ClassificationPolicy`

Structured object; fields and methods below reflect the source.

```text
normalization_tolerance: float = 1e-12
schmidt_zero_tolerance: float = 64 * EPS
schmidt_nonzero_margin: float = 1e-08
concurrence_zero_tolerance: float = 128 * EPS
concurrence_nonzero_margin: float = 1e-08
tangle_zero_tolerance: float = 512 * EPS
tangle_nonzero_margin: float = 1e-10
consistency_tolerance: float = 4096 * EPS
```

**Dependencies:** `dataclasses`, `math`, `numpy`

**Static callers and tests:**

- [src/xpookynet_slocc/observables.py](../../src/xpookynet_slocc/observables.py)
- [src/xpookynet_slocc/release_specification.py](../../src/xpookynet_slocc/release_specification.py)
- [src/xpookynet_slocc/slocc_classifier.py](../../src/xpookynet_slocc/slocc_classifier.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [src/xpookynet_slocc/targeted_templates.py](../../src/xpookynet_slocc/targeted_templates.py)
- [tests/slocc_generation/test_slocc_classifier.py](../../tests/slocc_generation/test_slocc_classifier.py)
- [scripts/classify_slocc_pilot.py](../../scripts/classify_slocc_pilot.py)

**Notebook imports:** 05_slocc_classification.ipynb.

## `cli`

[Implementation](../../src/xpookynet_slocc/cli.py)

Canonical non-destructive command line for bounded local research runs.

```text
load_config(path) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
resource_estimate(config: dict, output_dir) -> dict
```

See implementation and associated tests for validation and return semantics.

### `BudgetGuard`

Structured object; fields and methods below reflect the source.

```text
parser()
```

See implementation and associated tests for validation and return semantics.

```text
main(argv=None) -> int
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `argparse`, `dataset_csv`, `dataset_inspection`, `dataset_pipeline`, `json`, `math`, `pathlib`, `release_specification`, `resource`, `scientific_audit`, `shutil`, `sqlite3`, `sys`, `time`

**Static callers and tests:**

- [tests/slocc_generation/test_standalone_cli.py](../../tests/slocc_generation/test_standalone_cli.py)
- [scripts/check_documentation.py](../../scripts/check_documentation.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)

**Notebook imports:** none directly found.

## `coverage_metrics`

[Implementation](../../src/xpookynet_slocc/coverage_metrics.py)

Streaming moments/histograms and exact disk-backed quantiles for audits.

### `CoverageMetrics`

Structured object; fields and methods below reflect the source.

`add(self, group: str, key: str, value: float, edges=None)`

See linked implementation for exact behavior.

`report(self)`

See linked implementation for exact behavior.

```text
state_metrics(row: dict) -> dict[str, float]
```

Pure-state entropies and CKW-derived pair concurrence; no reconstruction.

For pure 3Q: C_ij²=(t_i+t_j-t_k-tau)/2, t_i=4*s0²*s1².
Negative roundoff within 1e-10 is explicitly diagnosed before sqrt(0).
This is a diversity diagnostic, not a replacement classification check.

**Dependencies:** `math`, `numpy`, `observables`, `sqlite3`

**Static callers and tests:**

- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [scripts/finalize_slocc_review.py](../../scripts/finalize_slocc_review.py)

**Notebook imports:** none directly found.

## `dataset_csv`

[Implementation](../../src/xpookynet_slocc/dataset_csv.py)

Explicitly bounded diagnostic CSV export of committed Parquet shards.

```text
export_small_csv(shards, destination, *, max_rows: int) -> int
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `csv`, `json`, `observables`, `pathlib`, `pyarrow.parquet`

**Static callers and tests:**

- [src/xpookynet_slocc/cli.py](../../src/xpookynet_slocc/cli.py)
- [tests/slocc_generation/test_dataset_storage.py](../../tests/slocc_generation/test_dataset_storage.py)

**Notebook imports:** 08_dataset_streaming.ipynb.

## `dataset_inspection`

[Implementation](../../src/xpookynet_slocc/dataset_inspection.py)

Read-only verification for any configured run, including small partial-class jobs.

```text
inspect_dataset(root) -> dict
```

Manifest summary only; never implies that scientific verification ran.

```text
verify_dataset(root) -> dict
```

Validate committed evidence in disposable SQLite; never resume/mutate a run.

**Dependencies:** `collections`, `dataset_pipeline`, `dataset_schema`, `hashlib`, `json`, `observables`, `parquet_writer`, `pathlib`, `pyarrow.parquet`, `random_generator`, `sqlite3`, `targeted_generator`, `tempfile`

**Static callers and tests:**

- [src/xpookynet_slocc/cli.py](../../src/xpookynet_slocc/cli.py)
- [tests/slocc_generation/test_standalone_cli.py](../../tests/slocc_generation/test_standalone_cli.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)

**Notebook imports:** none directly found.

## `dataset_pipeline`

[Implementation](../../src/xpookynet_slocc/dataset_pipeline.py)

Single-process run orchestration; immutable commits are the recovery ledger.

```text
validate_run_config(config: dict) -> dict
```

JSON configuration, explicit finite request budgets; no production row cap.

```text
source_digest() -> str
```

See implementation and associated tests for validation and return semantics.

```text
environment() -> dict
```

See implementation and associated tests for validation and return semantics.

```text
publish_manifest(path: Path, manifest: dict) -> None
```

See implementation and associated tests for validation and return semantics.

```text
export_rejection_diagnostics(root: Path) -> None
```

Derived JSONL projection; commit evidence remains the durable authority.

```text
run_dataset(config: dict, output_dir, run_id: str, *, resume=False, dry_run=False, fault=None, stop_after_commits: int | None=None) -> dict
```

Run finite work requests, resume committed units, return atomic manifest.

stop_after_commits is a controlled interruption facility, never marks complete.
A targeted job count is an accepted quota; max_requests is its explicit bounded
outer budget, in addition to the generator's per-request attempt budget.

**Dependencies:** `collections`, `contextlib`, `dataset_schema`, `datetime`, `execution_backend`, `hashlib`, `importlib.metadata`, `json`, `observables`, `os`, `parquet_writer`, `pathlib`, `platform`, `random_generator`, `re`, `slocc_classifier`, `sqlite3`, `targeted_generator`, `time`

**Static callers and tests:**

- [src/xpookynet_slocc/cli.py](../../src/xpookynet_slocc/cli.py)
- [src/xpookynet_slocc/dataset_inspection.py](../../src/xpookynet_slocc/dataset_inspection.py)
- [src/xpookynet_slocc/performance.py](../../src/xpookynet_slocc/performance.py)
- [src/xpookynet_slocc/release_specification.py](../../src/xpookynet_slocc/release_specification.py)
- [tests/slocc_generation/test_dataset_storage.py](../../tests/slocc_generation/test_dataset_storage.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [tests/slocc_generation/test_standalone_cli.py](../../tests/slocc_generation/test_standalone_cli.py)
- [scripts/audit_slocc_phase8.py](../../scripts/audit_slocc_phase8.py)
- [scripts/benchmark_slocc_phase7.py](../../scripts/benchmark_slocc_phase7.py)
- [scripts/benchmark_slocc_review_catalog.py](../../scripts/benchmark_slocc_review_catalog.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)
- [scripts/finalize_standalone_release.py](../../scripts/finalize_standalone_release.py)
- [scripts/generate_slocc_dataset.py](../../scripts/generate_slocc_dataset.py)
- [scripts/run_slocc_phase6_pilot.py](../../scripts/run_slocc_phase6_pilot.py)
- [scripts/validate_standalone_release.py](../../scripts/validate_standalone_release.py)
- [scripts/verify_slocc_phase7_durability.py](../../scripts/verify_slocc_phase7_durability.py)

**Notebook imports:** 08_dataset_streaming.ipynb, 10_dataset_quality_audit.ipynb.

## `dataset_schema`

[Implementation](../../src/xpookynet_slocc/dataset_schema.py)

Versioned scientific adapter and independent storage integrity checks.

No scientific recomputation, normalization, certificate issuance or RNG draws.
Attached results must belong to the supplied sample (not cryptographically
provable for externally assembled objects).

### `RecordValidationError`

Structured object; fields and methods below reflect the source.

```text
deterministic_split(group: str, proportions=(0.8, 0.1, 0.1)) -> str
```

See implementation and associated tests for validation and return semantics.

```text
dataset_schema(n: int) -> pa.Schema
```

See implementation and associated tests for validation and return semantics.

```text
adapt_sample(sample, classification=None, reference=None, *, run_id: str, state_group_id: str | None=None, split_proportions=(0.8, 0.1, 0.1)) -> dict[str, Any]
```

Accept a TargetedSample or ObservableEnrichment, or explicit attached results.

```text
validate_record(row: dict, n: int | None=None) -> None
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `functools`, `gates`, `hashlib`, `initial_states`, `json`, `numpy`, `observables`, `pyarrow`, `random_generator`, `targeted_generator`, `typing`

**Static callers and tests:**

- [src/xpookynet_slocc/dataset_inspection.py](../../src/xpookynet_slocc/dataset_inspection.py)
- [src/xpookynet_slocc/dataset_pipeline.py](../../src/xpookynet_slocc/dataset_pipeline.py)
- [src/xpookynet_slocc/parquet_writer.py](../../src/xpookynet_slocc/parquet_writer.py)
- [src/xpookynet_slocc/performance.py](../../src/xpookynet_slocc/performance.py)
- [src/xpookynet_slocc/release_readiness.py](../../src/xpookynet_slocc/release_readiness.py)
- [src/xpookynet_slocc/release_specification.py](../../src/xpookynet_slocc/release_specification.py)
- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [tests/slocc_generation/test_dataset_storage.py](../../tests/slocc_generation/test_dataset_storage.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)

**Notebook imports:** 08_dataset_streaming.ipynb.

## `duplicate_audit`

[Implementation](../../src/xpookynet_slocc/duplicate_audit.py)

Disk-backed bounded candidate search; no claim of exhaustive deduplication.

```text
checked_vector(values, n: int, ordering_version: str) -> np.ndarray
```

See implementation and associated tests for validation and return semantics.

```text
pauli_fidelity(left, right, n: int, ordering_version: str) -> float
```

Squared overlap for already physically validated pure-state references.

Scalar checks alone do not establish physicality of arbitrary Pauli vectors.
Small roundoff excursions are returned unchanged; significant ones rejected.

### `DuplicateIndex`

Structured object; fields and methods below reflect the source.

`add(self, row: dict)`

See linked implementation for exact behavior.

`report(self)`

See linked implementation for exact behavior.

```text
held_out_family_analysis(family_classes: dict, held_out: list[str]) -> dict
```

Evaluation proposal only; never modifies committed split assignments.

**Dependencies:** `hashlib`, `json`, `numpy`, `observables`, `sqlite3`

**Static callers and tests:**

- [src/xpookynet_slocc/measurement_masks.py](../../src/xpookynet_slocc/measurement_masks.py)
- [src/xpookynet_slocc/release_readiness.py](../../src/xpookynet_slocc/release_readiness.py)
- [src/xpookynet_slocc/review_benchmarks.py](../../src/xpookynet_slocc/review_benchmarks.py)
- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)

**Notebook imports:** 10_dataset_quality_audit.ipynb.

## `execution_backend`

[Implementation](../../src/xpookynet_slocc/execution_backend.py)

Explicit numerical backend policy, separate from sampling identity.

### `ExecutionBackendConfig`

Structured object; fields and methods below reflect the source.

```text
statevector_backend: str = 'qiskit'
observables_backend: str = 'qiskit'
```

`to_record(self)`

See linked implementation for exact behavior.

`observable_function(self)`

See linked implementation for exact behavior.

`provenance(self)`

See linked implementation for exact behavior.

**Dependencies:** `dataclasses`, `fast_observables`, `observables`

**Static callers and tests:**

- [src/xpookynet_slocc/dataset_pipeline.py](../../src/xpookynet_slocc/dataset_pipeline.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)

**Notebook imports:** 09_performance_benchmarks.ipynb.

## `fast_observables`

[Implementation](../../src/xpookynet_slocc/fast_observables.py)

Optional float64 Pauli engine; Qiskit ordering, no density reconstruction.

```text
pauli_action(n: int)
```

P|j> = i**ny * (-1)**popcount(j & zmask) |j xor xmask>.

```text
bitmask_values(data: np.ndarray, n: int) -> np.ndarray
```

See implementation and associated tests for validation and return semantics.

```text
bitmask_batch_values(states: np.ndarray, n: int) -> np.ndarray
```

Raw benchmark kernel: caller supplies a bounded (batch,2**n) array.

```text
compute_fast_pauli_expectations(statevector, n_qubits=None, validate=True)
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `functools`, `numpy`, `observables`

**Static callers and tests:**

- [src/xpookynet_slocc/execution_backend.py](../../src/xpookynet_slocc/execution_backend.py)
- [src/xpookynet_slocc/performance.py](../../src/xpookynet_slocc/performance.py)
- [src/xpookynet_slocc/review_benchmarks.py](../../src/xpookynet_slocc/review_benchmarks.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)

**Notebook imports:** none directly found.

## `gates`

[Implementation](../../src/xpookynet_slocc/gates.py)

Strict logical gates. R_P(t)=exp(-i*t*P/2); angles are radians.

Qubit q has statevector bit weight 2**q. Controlled qargs are (control,
target), active on control=1. Sequence order is application order (the
first matrix is rightmost in the matrix product). No transpilation occurs.

```text
validate_num_qubits(num_qubits: int) -> None
```

See implementation and associated tests for validation and return semantics.

### `OperationRecord`

Structured object; fields and methods below reflect the source.

```text
name: str
angle: float
target: int
num_qubits: int
control: int | None
```

### `Gate`

Validated immutable operation; uppercase names, finite real angles.

Angles are never reduced modulo 2*pi: a controlled rotation's 2*pi
shift changes a relative phase and cannot be discarded.

```text
name: str
angle: float
target: int
num_qubits: int
control: int | None = None
```

`to_record(self)`

See linked implementation for exact behavior.

```text
operation_log(gates: Iterable[Gate]) -> list[OperationRecord]
```

JSON-compatible ordered records, including unmodified angles.

```text
circuit_from_gates(num_qubits: int, gates: Iterable[Gate]) -> QuantumCircuit
```

Build a fresh circuit from |0...0>, retaining every logical operation.

**Dependencies:** `dataclasses`, `math`, `numbers`, `qiskit`, `typing`

**Static callers and tests:**

- [src/xpookynet_slocc/__init__.py](../../src/xpookynet_slocc/__init__.py)
- [src/xpookynet_slocc/classification_certificates.py](../../src/xpookynet_slocc/classification_certificates.py)
- [src/xpookynet_slocc/dataset_schema.py](../../src/xpookynet_slocc/dataset_schema.py)
- [src/xpookynet_slocc/initial_states.py](../../src/xpookynet_slocc/initial_states.py)
- [src/xpookynet_slocc/observables.py](../../src/xpookynet_slocc/observables.py)
- [src/xpookynet_slocc/random_generator.py](../../src/xpookynet_slocc/random_generator.py)
- [src/xpookynet_slocc/release_readiness.py](../../src/xpookynet_slocc/release_readiness.py)
- [src/xpookynet_slocc/sampling.py](../../src/xpookynet_slocc/sampling.py)
- [src/xpookynet_slocc/slocc_classifier.py](../../src/xpookynet_slocc/slocc_classifier.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [src/xpookynet_slocc/targeted_templates.py](../../src/xpookynet_slocc/targeted_templates.py)
- [src/xpookynet_slocc/w_certificate.py](../../src/xpookynet_slocc/w_certificate.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)
- [tests/slocc_generation/test_targeted_templates.py](../../tests/slocc_generation/test_targeted_templates.py)

**Notebook imports:** none directly found.

## `initial_states`

[Implementation](../../src/xpookynet_slocc/initial_states.py)

Pauli eigenvectors and rotation-only product preparation.

Labels are q0 first; tensor products and displayed kets are q(n-1) first.
All preparations below equal the declared vector, including its phase.
Z+ uses the empty operation sequence, i.e. the simulator's |0> input.

```text
pauli_eigenstate(label: str) -> NDArray[np.complex128]
```

Return a fresh normalized vector in the |0>, |1> basis.

```text
preparation_gates(labels: Sequence[str]) -> tuple[Gate, ...]
```

Return the actual initialization operations without cancellation.

```text
prepare_pauli_product(labels: Sequence[str]) -> QuantumCircuit
```

Prepare a 2Q/3Q product, recording labels in physical-qubit order.

**Dependencies:** `collections.abc`, `gates`, `numpy`, `numpy.typing`, `qiskit`

**Static callers and tests:**

- [src/xpookynet_slocc/__init__.py](../../src/xpookynet_slocc/__init__.py)
- [src/xpookynet_slocc/dataset_schema.py](../../src/xpookynet_slocc/dataset_schema.py)
- [src/xpookynet_slocc/random_generator.py](../../src/xpookynet_slocc/random_generator.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [src/xpookynet_slocc/targeted_templates.py](../../src/xpookynet_slocc/targeted_templates.py)
- [src/xpookynet_slocc/w_certificate.py](../../src/xpookynet_slocc/w_certificate.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)

**Notebook imports:** none directly found.

## `measurement_masks`

[Implementation](../../src/xpookynet_slocc/measurement_masks.py)

Proposed ideal-observable masking protocol, independent of generation/storage.

Features contain only observed values (zero-filled elsewhere) and a boolean mask.
Targets are deliberately accessed separately. Zeros alone never indicate missingness.
Physical settings use q(n-1)..q0 order and supply compatible lower-order correlators.

```text
observable_mask(n_qubits: int, labels: Sequence[str]) -> np.ndarray
```

See implementation and associated tests for validation and return semantics.

```text
setting_mask(n_qubits: int, settings: Sequence[str]) -> np.ndarray
```

Union of correlators accessible from local XYZ settings; no finite shots.

### `MaskedReference`

Structured object; fields and methods below reflect the source.

```text
n_qubits: int
ordering_version: str
_reference: np.ndarray
_mask: np.ndarray
```

`features(self)`

See linked implementation for exact behavior.

`hidden_targets(self)`

See linked implementation for exact behavior.

```text
mask_reference(values, n_qubits: int, mask, ordering_version: str) -> MaskedReference
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `collections.abc`, `dataclasses`, `duplicate_audit`, `numpy`, `observables`

**Static callers and tests:**

- [tests/slocc_generation/test_release_readiness.py](../../tests/slocc_generation/test_release_readiness.py)

**Notebook imports:** 11_release_readiness.ipynb.

## `numerics`

[Implementation](../../src/xpookynet_slocc/numerics.py)

Float64 validation tolerances for short foundation circuits only.

These bound test residuals, NOT SLOCC classification thresholds. Future
classification requires separate zero/nonzero guard bands and rejection.

**Dependencies:** 

**Static callers and tests:**

- [src/xpookynet_slocc/random_generator.py](../../src/xpookynet_slocc/random_generator.py)
- [tests/slocc_generation/test_gates.py](../../tests/slocc_generation/test_gates.py)
- [tests/slocc_generation/test_initial_states.py](../../tests/slocc_generation/test_initial_states.py)
- [tests/slocc_generation/test_random_generator.py](../../tests/slocc_generation/test_random_generator.py)

**Notebook imports:** 00_environment_check.ipynb, 01_pauli_initialization.ipynb, 02_rotation_gates.ipynb, 03_controlled_rotations.ipynb, 04_random_circuits.ipynb, 05_slocc_classification.ipynb, 06_pauli_expectations.ipynb, 07_targeted_slocc_states.ipynb, 08_dataset_streaming.ipynb, 09_performance_benchmarks.ipynb.

## `observable_enrichment`

[Implementation](../../src/xpookynet_slocc/observable_enrichment.py)

Acceptance-aware diagnostic enrichment; no generation or storage side effects.

### `ObservableEnrichment`

Structured object; fields and methods below reflect the source.

```text
original_record: dict[str, Any]
classification: ClassificationResult
pauli_reference: PauliReferenceResult | None
clean_dataset_eligible: bool
processing_status: str
```

`to_record(self)`

See linked implementation for exact behavior.

```text
enrich_sample_with_observables(generated_sample, classification_result: ClassificationResult, *, diagnostic_rejected: bool=False) -> ObservableEnrichment
```

Use the classification already computed for this unchanged sample.

Caller must supply the result for this state; Phase 3 results carry no
authenticated state binding. Structural field checks do not authenticate
an arbitrary externally supplied result. No reclassification is performed.

**Dependencies:** `copy`, `dataclasses`, `observables`, `slocc_classifier`, `typing`

**Static callers and tests:**

- [tests/slocc_generation/test_observables.py](../../tests/slocc_generation/test_observables.py)

**Notebook imports:** 06_pauli_expectations.ipynb.

## `observables`

[Implementation](../../src/xpookynet_slocc/observables.py)

Complete ideal Pauli references, using cached Qiskit operators.

Canonical labels use Cartesian product I,X,Y,Z, with identity removed.
The rightmost character acts on q0. No shots, circuits or density matrices
are constructed for calculating observables.

### `PauliSpecification`

Structured object; fields and methods below reflect the source.

```text
n_qubits: int
labels: tuple[str, ...] = field(init=False)
ordering_version: str = field(default=ORDERING_VERSION, init=False)
```

`to_record(self)`

See linked implementation for exact behavior.

```text
pauli_specification(n_qubits: int) -> PauliSpecification
```

See implementation and associated tests for validation and return semantics.

```text
pauli_labels(n_qubits: int) -> tuple[str, ...]
```

See implementation and associated tests for validation and return semantics.

```text
squared_sum_tolerance(n_qubits: int) -> float
```

Norm drift budget plus 256 eps per observable accumulated roundoff.

For norm_squared=r, the unnormalized pure-vector sum is (d-1)*r**2.
Accepted drift |r-1|<=t contributes at most (d-1)*(2*t+t*t).

### `PauliReferenceResult`

Structured object; fields and methods below reflect the source.

```text
n_qubits: int | None = None
ordered_pauli_labels: tuple[str, ...] = ()
ordering_version: str = ORDERING_VERSION
expectations: NDArray[np.float64] | None = None
maximum_imaginary_residual: float | None = None
minimum_expectation: float | None = None
maximum_expectation: float | None = None
squared_expectation_sum: float | None = None
validation_status: str = 'REJECTED_INVALID'
rejection_reason: str | None = None
validation_diagnostics: dict[str, Any] = field(default_factory=dict)
reference_version: str = 'qiskit_pauli_reference_v1'
```

`to_record(self)`

See linked implementation for exact behavior.

```text
compute_pauli_expectations(statevector, n_qubits: int | None=None, validate: bool=True) -> PauliReferenceResult
```

Return validated float64 ideal references or a structured failure.

Input and per-observable checks are mandatory. validate=False skips only
the whole-vector identity check and returns NOT_VALIDATED, never VALIDATED.
No input normalization or output clipping is performed.

**Dependencies:** `classification_policy`, `dataclasses`, `functools`, `gates`, `itertools`, `numpy`, `numpy.typing`, `qiskit.quantum_info`, `typing`

**Static callers and tests:**

- [src/xpookynet_slocc/coverage_metrics.py](../../src/xpookynet_slocc/coverage_metrics.py)
- [src/xpookynet_slocc/dataset_csv.py](../../src/xpookynet_slocc/dataset_csv.py)
- [src/xpookynet_slocc/dataset_inspection.py](../../src/xpookynet_slocc/dataset_inspection.py)
- [src/xpookynet_slocc/dataset_pipeline.py](../../src/xpookynet_slocc/dataset_pipeline.py)
- [src/xpookynet_slocc/dataset_schema.py](../../src/xpookynet_slocc/dataset_schema.py)
- [src/xpookynet_slocc/duplicate_audit.py](../../src/xpookynet_slocc/duplicate_audit.py)
- [src/xpookynet_slocc/execution_backend.py](../../src/xpookynet_slocc/execution_backend.py)
- [src/xpookynet_slocc/fast_observables.py](../../src/xpookynet_slocc/fast_observables.py)
- [src/xpookynet_slocc/measurement_masks.py](../../src/xpookynet_slocc/measurement_masks.py)
- [src/xpookynet_slocc/observable_enrichment.py](../../src/xpookynet_slocc/observable_enrichment.py)
- [src/xpookynet_slocc/performance.py](../../src/xpookynet_slocc/performance.py)
- [src/xpookynet_slocc/release_readiness.py](../../src/xpookynet_slocc/release_readiness.py)
- [src/xpookynet_slocc/release_reporting.py](../../src/xpookynet_slocc/release_reporting.py)
- [src/xpookynet_slocc/release_specification.py](../../src/xpookynet_slocc/release_specification.py)
- [src/xpookynet_slocc/review_benchmarks.py](../../src/xpookynet_slocc/review_benchmarks.py)
- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_observables.py](../../tests/slocc_generation/test_observables.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [tests/slocc_generation/test_release_readiness.py](../../tests/slocc_generation/test_release_readiness.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)
- [scripts/run_slocc_phase4_pilot.py](../../scripts/run_slocc_phase4_pilot.py)

**Notebook imports:** 06_pauli_expectations.ipynb, 07_targeted_slocc_states.ipynb, 08_dataset_streaming.ipynb, 10_dataset_quality_audit.ipynb, 11_release_readiness.ipynb.

## `parquet_writer`

[Implementation](../../src/xpookynet_slocc/parquet_writer.py)

Single-writer local POSIX Parquet publication with recoverable commit intents.

Commit JSON is the authority; SQLite is a disposable on-disk uniqueness cache.
Never use these filesystem guarantees for object stores or unverified NFS mounts.

### `StorageIntegrityError`

Structured object; fields and methods below reflect the source.

```text
ensure_directory(path: Path) -> None
```

See implementation and associated tests for validation and return semantics.

```text
fsync_directory(path: Path) -> None
```

See implementation and associated tests for validation and return semantics.

```text
atomic_json(path: Path, value: dict) -> None
```

Replace a manifest atomically; failures propagate, never silently ignore fsync.

```text
file_sha256(path: Path) -> str
```

See implementation and associated tests for validation and return semantics.

```text
exclusive_lock(path: Path)
```

See implementation and associated tests for validation and return semantics.

```text
read_commit(path: Path) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
read_json(path: Path) -> dict
```

See implementation and associated tests for validation and return semantics.

### `StreamingParquetWriter`

Bounded record batches; publication at explicit or row-count boundaries.

A transaction's work metadata is bounded by caller's work-unit chunk. Final
shards have a durable intent before rename and immutable commit JSON after.
`fault(stage)` is an optional controlled-crash hook used by recovery tests.

`recover(self)`

See linked implementation for exact behavior.

`write_record(self, record)`

See linked implementation for exact behavior.

`write_batch(self, records)`

See linked implementation for exact behavior.

`commit(self, work_units=())`

See linked implementation for exact behavior.

**Dependencies:** `contextlib`, `dataset_schema`, `fcntl`, `hashlib`, `json`, `os`, `pathlib`, `pyarrow`, `pyarrow.parquet`, `random_generator`, `sqlite3`, `uuid`

**Static callers and tests:**

- [src/xpookynet_slocc/dataset_inspection.py](../../src/xpookynet_slocc/dataset_inspection.py)
- [src/xpookynet_slocc/dataset_pipeline.py](../../src/xpookynet_slocc/dataset_pipeline.py)
- [src/xpookynet_slocc/performance.py](../../src/xpookynet_slocc/performance.py)
- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [tests/slocc_generation/test_dataset_storage.py](../../tests/slocc_generation/test_dataset_storage.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_standalone_cli.py](../../tests/slocc_generation/test_standalone_cli.py)
- [scripts/audit_slocc_phase8.py](../../scripts/audit_slocc_phase8.py)
- [scripts/benchmark_slocc_review_catalog.py](../../scripts/benchmark_slocc_review_catalog.py)
- [scripts/run_slocc_phase6_pilot.py](../../scripts/run_slocc_phase6_pilot.py)
- [scripts/verify_slocc_phase7_durability.py](../../scripts/verify_slocc_phase7_durability.py)

**Notebook imports:** 08_dataset_streaming.ipynb.

## `performance`

[Implementation](../../src/xpookynet_slocc/performance.py)

Small reproducible CPU experiments; no production workload launched on import.

```text
dense_paulis(n)
```

See implementation and associated tests for validation and return semantics.

```text
dense_values(state, n)
```

See implementation and associated tests for validation and return semantics.

```text
dispersion(values)
```

See implementation and associated tests for validation and return semantics.

```text
benchmark_observables(repetitions=5, samples=64)
```

Warm caches first; total validated calls and raw arithmetic timed separately.

```text
compare_pipeline_backends(config)
```

Compare every requested pilot state; never filter decision disagreements.

```text
benchmark_storage_primitives(repetitions=3, rows=32)
```

Bounded conversion/compression experiment; all outputs temporary.

**Dependencies:** `collections`, `dataset_pipeline`, `dataset_schema`, `fast_observables`, `functools`, `numpy`, `observables`, `os`, `parquet_writer`, `pathlib`, `pyarrow`, `pyarrow.parquet`, `statistics`, `targeted_generator`, `tempfile`, `time`

**Static callers and tests:**

- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)

**Notebook imports:** 09_performance_benchmarks.ipynb.

## `random_generator`

[Implementation](../../src/xpookynet_slocc/random_generator.py)

Exploratory Qiskit reference generation. Topology is not a SLOCC label.

```text
canonical_json(value: Any) -> str
```

See implementation and associated tests for validation and return semantics.

### `SamplingConfig`

Exact sampled counts exclude preparation; depth includes preparation.

G1 requires >=1 controlled gate. G2 requires 3Q and >=2 controlled gates.
G3 permits any nonnegative counts (including zero); choose larger counts
for deeper experiments. Pair endpoints are physical indices, undirected.

```text
n_qubits: int = 2
topology_group: str = 'G3'
local_gate_count: int = 8
controlled_gate_count: int = 4
angle_distribution_id: str = 'uniform_0_2pi_v1'
local_axes: tuple[str, ...] = ('X', 'Y', 'Z')
controlled_axes: tuple[str, ...] = ('X', 'Y', 'Z')
interaction_pair: tuple[int, int] | None = None
```

`to_record(self)`

See linked implementation for exact behavior.

`digest(self)`

See linked implementation for exact behavior.

### `CircuitSample`

JSON-compatible record plus transient scientific inspection objects.

```text
record: dict[str, Any]
circuit: QuantumCircuit
statevector: Statevector
```

```text
validate_statevector(state: Statevector, n_qubits: int) -> dict[str, Any]
```

See implementation and associated tests for validation and return semantics.

```text
circuit_from_record(record: dict[str, Any]) -> QuantumCircuit
```

Reload the full ordered operation log, validating every gate.

This is circuit reconstruction, not certification of untrusted metadata.

```text
generate_sample(config: SamplingConfig, master_seed: int, sample_index: int) -> CircuitSample
```

See implementation and associated tests for validation and return semantics.

```text
generate_samples(config: SamplingConfig, master_seed: int, indices: Iterable[int]) -> Iterator[CircuitSample]
```

Bounded-memory iterator; index order never changes any sample's stream.

**Dependencies:** `dataclasses`, `gates`, `hashlib`, `initial_states`, `itertools`, `json`, `numerics`, `numpy`, `qiskit`, `qiskit.quantum_info`, `sampling`, `typing`

**Static callers and tests:**

- [src/xpookynet_slocc/dataset_inspection.py](../../src/xpookynet_slocc/dataset_inspection.py)
- [src/xpookynet_slocc/dataset_pipeline.py](../../src/xpookynet_slocc/dataset_pipeline.py)
- [src/xpookynet_slocc/dataset_schema.py](../../src/xpookynet_slocc/dataset_schema.py)
- [src/xpookynet_slocc/parquet_writer.py](../../src/xpookynet_slocc/parquet_writer.py)
- [src/xpookynet_slocc/release_specification.py](../../src/xpookynet_slocc/release_specification.py)
- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [src/xpookynet_slocc/targeted_diagnostics.py](../../src/xpookynet_slocc/targeted_diagnostics.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_observables.py](../../tests/slocc_generation/test_observables.py)
- [tests/slocc_generation/test_random_generator.py](../../tests/slocc_generation/test_random_generator.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [tests/slocc_generation/test_slocc_classifier.py](../../tests/slocc_generation/test_slocc_classifier.py)
- [tests/slocc_generation/test_standalone_cli.py](../../tests/slocc_generation/test_standalone_cli.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)
- [scripts/audit_slocc_phase8.py](../../scripts/audit_slocc_phase8.py)
- [scripts/benchmark_slocc_phase7.py](../../scripts/benchmark_slocc_phase7.py)
- [scripts/classify_slocc_pilot.py](../../scripts/classify_slocc_pilot.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)
- [scripts/run_slocc_phase4_pilot.py](../../scripts/run_slocc_phase4_pilot.py)
- [scripts/run_slocc_phase5_pilot.py](../../scripts/run_slocc_phase5_pilot.py)
- [scripts/run_slocc_phase6_pilot.py](../../scripts/run_slocc_phase6_pilot.py)
- [scripts/run_slocc_pilot.py](../../scripts/run_slocc_pilot.py)
- [scripts/validate_standalone_release.py](../../scripts/validate_standalone_release.py)

**Notebook imports:** 04_random_circuits.ipynb, 05_slocc_classification.ipynb, 06_pauli_expectations.ipynb.

## `release_readiness`

[Implementation](../../src/xpookynet_slocc/release_readiness.py)

Additive review primitives. Never changes generator policies or stored splits.

```text
iter_records(root)
```

See implementation and associated tests for validation and return semantics.

```text
inventory(root) -> dict[str, str]
```

Hash all existing files, including catalogs, without opening SQLite writable.

```text
review_pair(left: dict, right: dict, policy: dict) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
evaluation_assignment(row: dict, protocol: dict) -> str
```

Return proposed role only; never edit original row or its split.

```text
production_budget(*, bytes_per_record: float, acceptance: float, records_per_second: float, targeted: int=800000, exploratory_requests: int=206665, rows_per_shard: int=1000, max_attempts: int=3000000) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
decision(failures: list[str], warnings: list[str]) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
assess_evidence(evidence: dict[str, bool], warnings: list[str]) -> dict
```

Fail closed when required independent checks are absent or unsuccessful.

```text
evaluation_lineage_violations(rows, protocol: dict) -> list[str]
```

Small proposal validation. Explicit lineage only; never infers ancestry.

Caller must bound rows (use disk-backed grouping for production-size proposals).

```text
targeted_class_coverage(class_counts: dict[str, int]) -> bool
```

Audit counts are keyed engine/system/class, not one entry per class.

**Dependencies:** `collections`, `dataset_schema`, `duplicate_audit`, `gates`, `hashlib`, `json`, `math`, `numpy`, `observables`, `pathlib`, `pyarrow.parquet`, `qiskit.quantum_info`

**Static callers and tests:**

- [tests/slocc_generation/test_release_readiness.py](../../tests/slocc_generation/test_release_readiness.py)
- [tests/slocc_generation/test_standalone_cli.py](../../tests/slocc_generation/test_standalone_cli.py)
- [scripts/benchmark_slocc_review_catalog.py](../../scripts/benchmark_slocc_review_catalog.py)
- [scripts/finalize_slocc_review.py](../../scripts/finalize_slocc_review.py)
- [scripts/finalize_standalone_release.py](../../scripts/finalize_standalone_release.py)
- [scripts/review_slocc_phase8_1.py](../../scripts/review_slocc_phase8_1.py)

**Notebook imports:** 11_release_readiness.ipynb.

## `release_reporting`

[Implementation](../../src/xpookynet_slocc/release_reporting.py)

Human-readable release reports derived from measured machine records.

```text
render_audit(report: dict) -> str
```

See implementation and associated tests for validation and return semantics.

```text
render_dataset_card(report: dict, spec: dict) -> str
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `observables`

**Static callers and tests:**

- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [scripts/audit_slocc_phase8.py](../../scripts/audit_slocc_phase8.py)

**Notebook imports:** none directly found.

## `release_specification`

[Implementation](../../src/xpookynet_slocc/release_specification.py)

Explicit release policy layered over unchanged scientific generation configs.

```text
validate_release(spec: dict) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
release_digest(spec: dict) -> str
```

See implementation and associated tests for validation and return semantics.

```text
make_release(config: dict) -> dict
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `classification_policy`, `collections`, `dataclasses`, `dataset_pipeline`, `dataset_schema`, `hashlib`, `json`, `math`, `observables`, `random_generator`

**Static callers and tests:**

- [src/xpookynet_slocc/cli.py](../../src/xpookynet_slocc/cli.py)
- [src/xpookynet_slocc/resource_planner.py](../../src/xpookynet_slocc/resource_planner.py)
- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [scripts/audit_slocc_phase8.py](../../scripts/audit_slocc_phase8.py)
- [scripts/check_documentation.py](../../scripts/check_documentation.py)
- [scripts/validate_standalone_release.py](../../scripts/validate_standalone_release.py)

**Notebook imports:** 10_dataset_quality_audit.ipynb.

## `resource_planner`

[Implementation](../../src/xpookynet_slocc/resource_planner.py)

Measured-assumption budgets; checkpoint monitoring is not an OS hard limit.

```text
plan_resources(spec: dict, output_dir, *, free_bytes=None) -> dict
```

See implementation and associated tests for validation and return semantics.

### `ResourceGuard`

Check before start and at durable writer hooks; never remove/rewrite commits.

**Dependencies:** `math`, `pathlib`, `release_specification`, `resource`, `shutil`, `time`

**Static callers and tests:**

- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [scripts/audit_slocc_phase8.py](../../scripts/audit_slocc_phase8.py)

**Notebook imports:** 10_dataset_quality_audit.ipynb.

## `review_benchmarks`

[Implementation](../../src/xpookynet_slocc/review_benchmarks.py)

Bounded diagnostic experiments, explicitly distinct from production benchmarks.

### `CandidateReview`

Disk-backed fixed or half-cell shifted blocks; verified similarities only.

Shifted blocks increase recall on some boundaries, not an exhaustive guarantee.
The cap applies after deduplication of candidates across blocks.

`add(self, row)`

See linked implementation for exact behavior.

`report(self)`

See linked implementation for exact behavior.

```text
duplicate_fixture_benchmark(policy: dict) -> list[dict]
```

See implementation and associated tests for validation and return semantics.

```text
synthetic_catalog_benchmark(counts=(100, 1000, 5000), repetitions=3) -> list[dict]
```

JSON parsing and SQLite index build only. No shard recovery claim.

**Dependencies:** `collections`, `duplicate_audit`, `fast_observables`, `hashlib`, `json`, `numpy`, `observables`, `pathlib`, `sqlite3`, `tempfile`, `time`, `tracemalloc`

**Static callers and tests:**

- [tests/slocc_generation/test_release_readiness.py](../../tests/slocc_generation/test_release_readiness.py)
- [scripts/finalize_slocc_review.py](../../scripts/finalize_slocc_review.py)
- [scripts/review_slocc_phase8_1.py](../../scripts/review_slocc_phase8_1.py)

**Notebook imports:** none directly found.

## `sampling`

[Implementation](../../src/xpookynet_slocc/sampling.py)

Versioned sampling primitives; no process-global random state.

```text
nonnegative_integer(value: int, name: str) -> int
```

See implementation and associated tests for validation and return semantics.

```text
sample_rng(master_seed: int, sample_index: int, config_digest: str) -> np.random.Generator
```

PCG64 seeded by fixed-width uint64 seed/index and SHA256 config words.

```text
sample_angle(rng: np.random.Generator, distribution_id: str) -> float
```

Named distribution dispatch; new distributions require new stable IDs.

```text
sample_initial_labels(rng: np.random.Generator, n_qubits: int) -> tuple[str, ...]
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `gates`, `numbers`, `numpy`

**Static callers and tests:**

- [src/xpookynet_slocc/random_generator.py](../../src/xpookynet_slocc/random_generator.py)
- [src/xpookynet_slocc/scientific_audit.py](../../src/xpookynet_slocc/scientific_audit.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [tests/slocc_generation/test_random_generator.py](../../tests/slocc_generation/test_random_generator.py)

**Notebook imports:** none directly found.

## `scientific_audit`

[Implementation](../../src/xpookynet_slocc/scientific_audit.py)

Read-only, bounded-batch release audit with disposable disk-backed indices.

```text
quality_gates(failures: list[str], warnings: list[str]) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
audit_dataset(root, spec: dict, *, batch_size: int=32) -> dict
```

Never rewrites datasets. Thresholds come from a validated frozen spec.

In-memory aggregates scale with configured group/metric counts; per-record
identity, candidate and quantile indices live on temporary SQLite disk.

**Dependencies:** `collections`, `coverage_metrics`, `dataset_schema`, `duplicate_audit`, `hashlib`, `itertools`, `json`, `numpy`, `observables`, `parquet_writer`, `pathlib`, `pyarrow.parquet`, `random_generator`, `release_specification`, `sampling`, `sqlite3`, `tempfile`

**Static callers and tests:**

- [src/xpookynet_slocc/cli.py](../../src/xpookynet_slocc/cli.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [scripts/audit_slocc_phase8.py](../../scripts/audit_slocc_phase8.py)
- [scripts/review_slocc_phase8_1.py](../../scripts/review_slocc_phase8_1.py)

**Notebook imports:** 10_dataset_quality_audit.ipynb.

## `slocc_classifier`

[Implementation](../../src/xpookynet_slocc/slocc_classifier.py)

Conservative pure 2Q/3Q SLOCC classification, independent of topology labels.

### `ClassificationResult`

Structured object; fields and methods below reflect the source.

```text
n_qubits: int | None = None
validation_status: str = 'REJECTED_INVALID'
verified_slocc_class: str | None = None
provisional_class: str | None = None
concurrence: float | None = None
schmidt_singular_values: list[list[float]] = field(default_factory=list)
schmidt_rank_decisions: list[int | None] = field(default_factory=list)
three_tangle: float | None = None
numerical_margins: dict[str, Any] = field(default_factory=dict)
certificate: dict[str, Any] = field(default_factory=lambda: {'type': None, 'status': 'NOT_PROVIDED'})
rejection_reason: str | None = None
diagnostics: dict[str, Any] = field(default_factory=dict)
policy: dict[str, float] = field(default_factory=dict)
classifier_version: str = 'pure_slocc_v1'
```

`to_record(self)`

See linked implementation for exact behavior.

```text
classify_pure_state(statevector, policy: ClassificationPolicy=DEFAULT_POLICY, certificate=None) -> ClassificationResult
```

See implementation and associated tests for validation and return semantics.

```text
classify_generated_sample(sample, policy=DEFAULT_POLICY, *, enrich=False)
```

Replay the actual circuit, never infer class from its topology metadata.

Derives only no-crossing-cut certificates. Does not prove W or special-angle
cancellations. Optional enriched record is a deep copy; original is untouched.

**Dependencies:** `classification_certificates`, `classification_policy`, `copy`, `dataclasses`, `gates`, `numpy`, `qiskit.quantum_info`, `slocc_invariants`, `typing`

**Static callers and tests:**

- [src/xpookynet_slocc/dataset_pipeline.py](../../src/xpookynet_slocc/dataset_pipeline.py)
- [src/xpookynet_slocc/observable_enrichment.py](../../src/xpookynet_slocc/observable_enrichment.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_observables.py](../../tests/slocc_generation/test_observables.py)
- [tests/slocc_generation/test_slocc_classifier.py](../../tests/slocc_generation/test_slocc_classifier.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)
- [scripts/classify_slocc_pilot.py](../../scripts/classify_slocc_pilot.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)
- [scripts/run_slocc_phase4_pilot.py](../../scripts/run_slocc_phase4_pilot.py)

**Notebook imports:** 05_slocc_classification.ipynb, 06_pauli_expectations.ipynb, 07_targeted_slocc_states.ipynb.

## `slocc_invariants`

[Implementation](../../src/xpookynet_slocc/slocc_invariants.py)

Pure-state invariants; callers validate shape, finiteness and norm first.

Array axis 0 is q(n-1). The q cut moves axis n-1-q to the front;
remaining columns retain descending physical-qubit order.

```text
coefficient_matrix(a: NDArray[np.complex128], q: int) -> NDArray[np.complex128]
```

See implementation and associated tests for validation and return semantics.

```text
schmidt_singular_values(a: NDArray[np.complex128]) -> list[list[float]]
```

See implementation and associated tests for validation and return semantics.

```text
concurrence(a: NDArray[np.complex128]) -> float
```

See implementation and associated tests for validation and return semantics.

```text
hyperdeterminant(a)
```

Cayley polynomial; also supports exact Gaussian-rational operands.

```text
three_tangle(a: NDArray[np.complex128]) -> float
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `numpy`, `numpy.typing`

**Static callers and tests:**

- [src/xpookynet_slocc/classification_certificates.py](../../src/xpookynet_slocc/classification_certificates.py)
- [src/xpookynet_slocc/slocc_classifier.py](../../src/xpookynet_slocc/slocc_classifier.py)
- [tests/slocc_generation/test_slocc_classifier.py](../../tests/slocc_generation/test_slocc_classifier.py)

**Notebook imports:** none directly found.

## `targeted_diagnostics`

[Implementation](../../src/xpookynet_slocc/targeted_diagnostics.py)

Small-pilot diversity diagnostics, not a streaming production deduplicator.

Pairwise comparisons retain O(N^2) values. Use only bounded research groups.
State copies are normalized for fidelity diagnostics; stored samples are untouched.

```text
numeric_summary(values) -> dict
```

See implementation and associated tests for validation and return semantics.

```text
summarize_targeted_diversity(samples: Sequence) -> dict
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `hashlib`, `numpy`, `random_generator`, `typing`

**Static callers and tests:**

- [tests/slocc_generation/test_targeted_diagnostics.py](../../tests/slocc_generation/test_targeted_diagnostics.py)
- [scripts/run_slocc_phase5_pilot.py](../../scripts/run_slocc_phase5_pilot.py)

**Notebook imports:** none directly found.

## `targeted_generator`

[Implementation](../../src/xpookynet_slocc/targeted_generator.py)

Engine B: bounded-attempt targeted generation, independent verification.

No requested class is used as a verified label. Initial Pauli preparation is
explicitly inverted; conditional on core/local parameters, ideal output has
no dependence on those initial labels. Exploratory generation is unchanged.

### `TargetedSamplingConfig`

Structured object; fields and methods below reflect the source.

```text
n_qubits: int
target_class: str
family: str = 'auto'
amplitude_distribution: str = 'uniform_amplitude_angles_v1'
phase_distribution: str = 'uniform_0_2pi_v1'
local_rotation_layers: int = 1
initial_pauli_policy: str = 'uniform'
boundary_margin: float = 0.03
max_attempts: int = 3
strength_strata: int = 20
dirichlet_alpha: float = 1.0
qubit_permutation: tuple[int, ...] | None = None
```

`to_record(self)`

See linked implementation for exact behavior.

`digest(self)`

See linked implementation for exact behavior.

### `TargetedSample`

Structured object; fields and methods below reflect the source.

```text
classification: ClassificationResult
pauli_reference: PauliReferenceResult | None
certificate: CircuitCertificate | WFamilyCertificate
```

`accepted(self)`

See linked implementation for exact behavior.

```text
generate_targeted_sample(config: TargetedSamplingConfig, master_seed: int, sample_index: int, *, observables_backend: str='qiskit') -> TargetedSample
```

Return accepted candidate or final rejected candidate, with all attempts.

Invalid configuration/programming errors raise; no random search conceals
a malformed template. Scientific validation failures consume the explicit
attempt budget, without changing classifier policy or the requested index.

```text
generate_targeted_samples(config: TargetedSamplingConfig, master_seed: int, indices: Iterable[int]) -> Iterator[TargetedSample]
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `classification_certificates`, `classification_policy`, `collections`, `dataclasses`, `execution_backend`, `gates`, `hashlib`, `initial_states`, `json`, `numpy`, `observables`, `qiskit.quantum_info`, `random_generator`, `sampling`, `slocc_classifier`, `targeted_templates`, `typing`, `w_certificate`

**Static callers and tests:**

- [src/xpookynet_slocc/dataset_inspection.py](../../src/xpookynet_slocc/dataset_inspection.py)
- [src/xpookynet_slocc/dataset_pipeline.py](../../src/xpookynet_slocc/dataset_pipeline.py)
- [src/xpookynet_slocc/dataset_schema.py](../../src/xpookynet_slocc/dataset_schema.py)
- [src/xpookynet_slocc/performance.py](../../src/xpookynet_slocc/performance.py)
- [tests/slocc_generation/test_dataset_storage.py](../../tests/slocc_generation/test_dataset_storage.py)
- [tests/slocc_generation/test_fast_observables.py](../../tests/slocc_generation/test_fast_observables.py)
- [tests/slocc_generation/test_release_audit.py](../../tests/slocc_generation/test_release_audit.py)
- [tests/slocc_generation/test_targeted_diagnostics.py](../../tests/slocc_generation/test_targeted_diagnostics.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)
- [scripts/benchmark_slocc_phase7.py](../../scripts/benchmark_slocc_phase7.py)
- [scripts/document_computed_examples.py](../../scripts/document_computed_examples.py)
- [scripts/run_slocc_phase5_pilot.py](../../scripts/run_slocc_phase5_pilot.py)
- [scripts/run_slocc_phase6_pilot.py](../../scripts/run_slocc_phase6_pilot.py)

**Notebook imports:** 07_targeted_slocc_states.ipynb, 08_dataset_streaming.ipynb.

## `targeted_templates`

[Implementation](../../src/xpookynet_slocc/targeted_templates.py)

Auditable rotation-only cores. Functions return chronological operations.

```text
finite_real(value, name: str) -> float
```

See implementation and associated tests for validation and return semantics.

```text
validate_margin(margin: float) -> float
```

See implementation and associated tests for validation and return semantics.

```text
validate_permutation(permutation, n: int) -> tuple[int, ...]
```

See implementation and associated tests for validation and return semantics.

```text
inverse_initialization(labels) -> tuple[Gate, ...]
```

Explicitly undo the actual preparation, with no log cancellation.

```text
cnot_rotations(n: int, control: int, target: int) -> tuple[Gate, ...]
```

CRX(pi), then control RZ(pi/2) = exp(-i*pi/4) CX.

```text
validate_w_parameters(amplitudes, family: str, boundary_margin: float) -> tuple[float, ...]
```

See implementation and associated tests for validation and return semantics.

```text
w_preparation_stages(amplitudes, permutation=(0, 1, 2), *, family='single_excitation_w', boundary_margin=0.03) -> tuple[tuple[Gate, ...], ...]
```

Five stages: 000/001 -> 000/001/011 -> 000/001/010 ->
000/001/010/110 -> 000/001/010/100, in role-qubit notation.
Each CNOT-equivalent contributes only a global exp(-i*pi/4).

```text
w_core_gates(amplitudes, permutation=(0, 1, 2), **kwargs) -> tuple[Gate, ...]
```

See implementation and associated tests for validation and return semantics.

```text
phase_gates(phases, permutation) -> tuple[Gate, ...]
```

See implementation and associated tests for validation and return semantics.

```text
w_analytical_state(amplitudes, phases=(0.0, 0.0, 0.0), permutation=(0, 1, 2), *, family='single_excitation_w', boundary_margin=0.03) -> np.ndarray
```

See implementation and associated tests for validation and return semantics.

```text
schmidt_core_gates(n: int, theta: float, phi: float, permutation, *, ghz=False) -> tuple[Gate, ...]
```

See implementation and associated tests for validation and return semantics.

```text
phase_aligned_residual(actual, expected) -> float
```

Numerical model cross-check only, never a substitute for exact replay.

**Dependencies:** `classification_policy`, `gates`, `initial_states`, `math`, `numbers`, `numpy`, `qiskit.quantum_info`

**Static callers and tests:**

- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [src/xpookynet_slocc/w_certificate.py](../../src/xpookynet_slocc/w_certificate.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)
- [tests/slocc_generation/test_targeted_templates.py](../../tests/slocc_generation/test_targeted_templates.py)
- [scripts/run_slocc_phase5_pilot.py](../../scripts/run_slocc_phase5_pilot.py)

**Notebook imports:** 07_targeted_slocc_states.ipynb.

## `w_certificate`

[Implementation](../../src/xpookynet_slocc/w_certificate.py)

Closed W-template certificate: structural proof plus exact replay binding.

### `WFamilyCertificate`

Structured object; fields and methods below reflect the source.

```text
initial_pauli_labels: tuple[str, ...]
amplitudes: tuple[float, ...]
phases: tuple[float, ...]
permutation: tuple[int, ...]
local_operations: tuple[Gate, ...]
operations: tuple[Gate, ...]
family: str = 'single_excitation_w'
boundary_margin: float = 0.03
origin: str = 'audited rotation-only W preparation v1'
```

`create(cls, amplitudes, *, family='single_excitation_w', phases=(0.0, 0.0, 0.0), permutation=(0, 1, 2), initial_pauli_labels=('Z+', 'Z+', 'Z+'), local_operations=(), boundary_margin=0.03, origin='analytical W reference')`

See linked implementation for exact behavior.

`replay(self)`

See linked implementation for exact behavior.

`to_record(self)`

See linked implementation for exact behavior.

`from_record(cls, record: dict)`

See linked implementation for exact behavior.

```text
validate_w_certificate(certificate: WFamilyCertificate, a, policy)
```

See implementation and associated tests for validation and return semantics.

**Dependencies:** `dataclasses`, `gates`, `hashlib`, `initial_states`, `json`, `numpy`, `qiskit.quantum_info`, `targeted_templates`

**Static callers and tests:**

- [src/xpookynet_slocc/classification_certificates.py](../../src/xpookynet_slocc/classification_certificates.py)
- [src/xpookynet_slocc/targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py)
- [tests/slocc_generation/test_targeted_generator.py](../../tests/slocc_generation/test_targeted_generator.py)

**Notebook imports:** 07_targeted_slocc_states.ipynb.

