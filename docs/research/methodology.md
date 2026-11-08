# Scientific methodology

```mermaid
flowchart TD
  A[Versioned configuration and seed/index] --> B[Uniform initial Pauli labels]
  B --> C[Rotation-only initialization]
  C --> D{Generator engine}
  D --> E[Exploratory sampled gate log]
  D --> F[Explicit adaptation and targeted family]
  F --> G[Core parameters and local rotations]
  E --> H[Qiskit ideal statevector]
  G --> H
  H --> I[Independent invariants and certificate validation]
  I --> J{Accepted mathematical decision?}
  J -->|No| K[Rejected-attempt diagnostics]
  J -->|Yes| L[Complete Pauli references and consistency checks]
  L --> M[Typed adapter and streaming Parquet]
  M --> N[Manifest verification and scientific audit]
```

## 1. Choose and prepare initial states

`sampling.sample_initial_labels` independently draws one of X±, Y±, Z± for each physical qubit. `initial_states.preparation_gates` converts labels to actual RX/RY operations from the simulator's all-zero input. The output is a q0-first label list plus a chronological gate log. Eigenvalue and tensor-product tests check all 36 two-qubit products; these operations are never silently erased from the record.

In the exploratory engine, the prepared state affects subsequent evolution. In the targeted engine, `targeted_templates.inverse_initialization` explicitly reverses those operations before the class core. Conditional on core/local parameters the targeted ideal output therefore does not depend on the original labels. Coverage of those labels is provenance coverage, not evidence of extra targeted-state diversity.

## 2. Sample a construction

`random_generator.SamplingConfig` fixes gate counts, permitted axes, topology and the named uniform angle law. `generate_sample` uses deterministic per-index RNG, samples an ordered circuit and records its realized edges/depth. Connectivity constrains construction, not entanglement: an allowed controlled gate can act trivially on a particular input.

`TargetedSamplingConfig` instead chooses a product, Schmidt-pair, generalized-GHZ, single-excitation-W or vacuum-W family. Core amplitudes and phases vary; local Euler layers further vary orientation. Both nonzero Schmidt amplitudes or all three W excitation amplitudes must remain in their permitted domain. Attempts are bounded and their failures recorded. See [family derivations](../mathematics/state_preparation_families.md).

## 3. Simulate and independently classify

`Statevector.from_instruction` executes the exact ideal circuit in Qiskit's little-endian convention. Dimension, finiteness and normalization are checked. The classifier consumes the resulting amplitudes, not a target label. Two-qubit concurrence is cross-checked against Schmidt coefficients. Three-qubit cut ranks distinguish product and biseparable patterns; hyperdeterminant/three-tangle distinguish genuinely entangled types when resolvable.

Zero-boundary decisions require structural evidence. Certificates replay the actual model and check its structural conditions. Values in uncertainty bands are rejected, not rounded into W or separability. This is a conservative policy for trustworthy labels, not an extra physical SLOCC category.

The polynomial condition Det(a)=0 defines an exceptional boundary inside genuine three-party entanglement. Generic continuous circuit ensembles with sufficiently rich support do not reliably land exactly on that boundary; deliberately restricted ensembles can. Hence constructive W generation is necessary. Neither uniform circuit angles nor uniform Euler angles imply Haar-uniform states.

## 4. Produce measurement references

`observables.compute_pauli_expectations` uses Qiskit Pauli operators; the optional validated bitmask backend changes only arithmetic evaluation. Both produce the same canonical 15/63 ordering, real-valued float64 references within numerical tolerances and the whole-vector check Σm²=3/7. No measurement shots or density-matrix reconstruction are performed.

## 5. Adapt and publish accepted rows

`dataset_schema.adapt_sample` preserves scientific evidence in typed Arrow fields and versioned JSON for complex metadata. `StreamingParquetWriter` bounds batch memory. A closed shard is verified and synchronized before a durable intent, atomic rename and immutable commit. `dataset_pipeline.run_dataset` publishes an atomic manifest and preserves committed work coverage. A rejection is accounted for even when it produces no accepted Parquet row.

## 6. Verify and audit the release

`verify_dataset` checks manifests, checksums, schemas, uniqueness, evidence and work accounting. `scientific_audit.audit_dataset` adds class/family distributions, entanglement coverage and approximate duplicate/leakage search. PASS means the declared checks passed; WARN records limitations or approval needs. It does not mean a finite sample exhausts a continuous state manifold. The [storage guide](../architecture/storage_and_recovery.md) and [results](../validation/results_and_benchmarks.md) identify tested guarantees and historical measurements.
