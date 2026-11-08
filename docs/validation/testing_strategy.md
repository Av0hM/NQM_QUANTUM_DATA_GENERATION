# Validation strategy

The evidence is layered. Analytical tests establish known mathematical values; independent backend comparisons catch implementation errors; storage fault tests establish recoverable transaction behavior under the stated filesystem model. None alone proves all scientific or operational claims.

| Test module under `tests/slocc_generation/` | Main evidence |
|---|---|
| `test_initial_states.py` | Six eigenvectors/eigenvalues, product ordering and actual preparation |
| `test_gates.py` | Strict library, endpoint validation and Qiskit transformations |
| `test_random_generator.py` | Topologies, deterministic streams, counts and serialization |
| `test_slocc_classifier.py` | Eight classes, cut indexing, polynomial/SVD invariants, boundary rejection and certificates |
| `test_observables.py` | Analytical Pauli values, independent dense calculations, normalization and squared sums |
| `test_fast_observables.py` | All-component Qiskit/bitmask parity and backend compatibility |
| `test_targeted_templates.py` | Core amplitudes, rotation-only decompositions and permutations |
| `test_targeted_generator.py` | Independent target agreement, retries, W evidence and replay |
| `test_targeted_diagnostics.py` | Bounded diversity summaries |
| `test_dataset_storage.py` | Arrow round trips, publication, corruption, rejection/quota resume and duplicate prevention |
| `test_release_audit.py` | Coverage, fidelity candidates, budgets and quality gates |
| `test_release_readiness.py` | Pair investigation, proposed evaluations, masks and frozen-evidence review |
| `test_standalone_cli.py` | CLI envelopes, budgets, verification and installed-release interfaces |

These are responsibility summaries; the [AST inventory](../architecture/source_inventory.md) gives direct imports and callers. No line-coverage percentage is claimed. Parametrization explains why a small number of test files yields more than a thousand cases.

```mermaid
flowchart LR
  A[Analytical states and invariants] --> B[Independent Qiskit and NumPy checks]
  B --> C[Generator and certificate regressions]
  C --> D[Parquet round trips]
  D --> E[Crash and corruption injection]
  E --> F[Logical reproducibility]
  F --> G[Installed package and CLI]
  G --> H[Audit and documented limitations]
```

Use the [test commands](../developer/testing.md). Source tests and installed tests must explicitly identify import provenance. Notebook plain-cell execution checks executable content without testing kernel sockets. Benchmarks require warmup, comparable configurations, repetitions and environment metadata; an old timing is not a new controlled comparison. Fault-injection success is not physical power-loss testing. Preserve these distinctions in every release report.
