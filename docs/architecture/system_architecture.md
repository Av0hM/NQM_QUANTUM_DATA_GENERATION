# Layered system architecture

The installed namespace remains `xpookynet_slocc`. The layers below describe dependencies, not new directories or rewritten APIs.

```mermaid
flowchart TB
  CLI[cli.py / existing research scripts] --> RUN[dataset_pipeline.py]
  RUN --> GEN[random_generator.py / targeted_generator.py]
  GEN --> BASE[initial_states.py / gates.py / sampling.py]
  GEN --> SIM[Qiskit Statevector]
  SIM --> CLS[slocc_classifier.py / slocc_invariants.py]
  CERT[classification_certificates.py / w_certificate.py] --> CLS
  CLS --> OBS[observable_enrichment.py / observables.py / fast_observables.py]
  OBS --> ADAPT[dataset_schema.py]
  ADAPT --> STORE[parquet_writer.py]
  STORE --> VERIFY[dataset_inspection.py]
  VERIFY --> AUDIT[scientific_audit.py / coverage_metrics.py / duplicate_audit.py]
  POLICY[release_specification.py / resource_planner.py] --> RUN
  AUDIT --> REVIEW[release_readiness.py / release_reporting.py]
```

| Layer | Real modules | Boundary |
|---|---|---|
| Quantum foundations | `initial_states`, `gates`, `numerics` | Labels and strict operations; no target class inference |
| Sampling | `sampling`, `random_generator`, `targeted_generator`, `targeted_templates` | Deterministic configuration→circuit; separate engines |
| Simulation | Qiskit `Statevector`, `execution_backend` | Ideal 4/8 complex amplitudes; no optimized alternate statevector backend |
| Classification | `slocc_invariants`, `classification_policy`, `slocc_classifier` | Independent invariants and structured decisions |
| Evidence | `classification_certificates`, `w_certificate` | Audited structure bound to replay; no trusted target strings |
| References | `observables`, `fast_observables`, `observable_enrichment` | Canonical complete vector with shared checks |
| Storage | `dataset_schema`, `parquet_writer`, `dataset_pipeline`, `dataset_csv` | Typed adapter, durable writer and coordinator are distinct |
| Verification/audit | `dataset_inspection`, `scientific_audit`, `coverage_metrics`, `duplicate_audit`, `targeted_diagnostics` | Integrity vs empirical quality and diversity |
| Release/evaluation | `release_specification`, `resource_planner`, `release_readiness`, `measurement_masks`, `release_reporting` | Versioned policies/proposals; no automatic approval |
| Measurement tools | `performance`, `review_benchmarks` | Bounded benchmarks; measurements are environment-specific |

The adapter does not resample. The storage writer does not classify. The audit does not mutate accepted rows or their split assignments. The CLI delegates to existing APIs and adds explicit budgets and non-overwrite behavior. These boundaries allow debugging without changing the scientific experiment.

Use [module reference](module_reference.md) for exact classes/signatures and static callers, [walkthrough](end_to_end_walkthrough.md) for concrete data, and [source inventory](source_inventory.md) for the complete file map. Static imports do not capture every dynamic dispatch; integration tests are necessary to establish behavior.
