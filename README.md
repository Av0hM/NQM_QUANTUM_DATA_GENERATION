# XpookyNet Pure-State Generator

**1.0.0rc1 · ideal pure 2Q/3Q research datasets · technical PASS / scientific WARN**

XpookyNet Pure-State Generator prepares small quantum systems, independently verifies their entanglement classes and calculates every nonidentity Pauli expectation. It stores reproducible, auditable records for future research on reconstructing missing quantum measurement expectations. It does not train a model or claim downstream reconstruction accuracy.

## Research motivation

Reliable reference data requires more than many random vectors. A researcher needs to know how states were sampled, whether their labels are mathematically justified, which measurements each array index represents, and whether interrupted generation changes the dataset. This package makes those choices explicit and preserves the evidence.

## What it does

1. Selects six-state Pauli-product initial conditions and logs rotation-only preparation.
2. Samples an exploratory circuit or a parameterized class-targeted family.
3. Simulates the ideal statevector with Qiskit.
4. Independently checks concurrence, Schmidt ranks, three-tangle and structural certificates; rejects unresolved cases.
5. Computes all **15 (2Q)** or **63 (3Q)** ideal Pauli references in a fixed order.
6. Streams accepted records to Parquet with durable commit evidence, deterministic splits, manifests and recovery.
7. Verifies integrity and audits empirical coverage, diversity and candidate duplicates.

The only logical gates are **RX, RY, RZ, CRX, CRY, CRZ**. Initial labels are X±, Y±, Z±. Two-qubit classes are SEPARABLE and ENTANGLED. Three-qubit classes are FULLY_SEPARABLE, BISEPARABLE_Q0/Q1/Q2, W and GHZ. A biseparable index names the separated qubit.

```mermaid
flowchart LR
  A[Seed and configuration] --> B{Exploratory or targeted circuit}
  B --> C[Qiskit statevector]
  C --> D[Independent classification and evidence]
  D -->|Accepted| E[Complete Pauli references]
  D -->|Rejected| F[Separate attempt diagnostics]
  E --> G[Streaming Parquet and durable commits]
  G --> H[Verification and scientific audit]
```

## Quickstart

From the checkout, use a new environment; do not overwrite a working one:

```bash
python3 --version
python3 -m venv .venv-generator
source .venv-generator/bin/activate
python -m pip install releases/1.0.0rc1/xpookynet_slocc-1.0.0rc1-py3-none-any.whl
xpookynet-slocc version
xpookynet-slocc generate --config src/xpookynet_slocc/examples/mixed_source.json --output-dir ./runs --run-id demo --dry-run
xpookynet-slocc generate --config src/xpookynet_slocc/examples/mixed_source.json --output-dir ./runs --run-id demo
xpookynet-slocc verify --run-dir ./runs/demo
```

The small example requests 28 exploratory circuits and 32 targeted acceptances, with explicit resource budgets. Choose a new output path/run ID for a new experiment. Dependencies may require network access; historical independent installation used offline copied reference dependencies because DNS was restricted. See [installation](docs/user-guide/installation.md), the [outside-checkout quickstart](docs/user-guide/quickstart.md) and [actual CLI options](docs/user-guide/cli_reference.md). Resume, audit, inspect and bounded CSV export use the same canonical executable.

## Example output

This is a **selected-field excerpt of a real deterministic 2Q fixture**, not the complete storage schema. Full gates, statevector, classification/certificate diagnostics and all stored evidence appear in the [computed walkthrough](docs/architecture/end_to_end_walkthrough.md).

```json
{
  "sample_id": "exploratory-317905153c0e3f9a4e603e66fad0174744d3219d855aaa3f58034090ab2c4ecc",
  "n_qubits": 2,
  "generator_engine": "exploratory",
  "initial_pauli_labels": [
    "Y-",
    "X-"
  ],
  "verified_slocc_class": "ENTANGLED",
  "validation_status": "ACCEPTED",
  "observable_ordering_version": "pauli_IXYZ_lexicographic_no_identity_v1",
  "pauli_expectations": [
    -0.0859205394234375,
    -0.625413155548707,
    0.6023850898284213,
    0.6111543033463995,
    0.27734389009829025,
    -0.511956193232477,
    0.5225888007401998,
    0.5860345017364503,
    -0.3758817547977196,
    -0.5873957959605614,
    0.3093925853147328,
    0.2108215618751752,
    -0.16668491669718652,
    0.15038916036855698,
    0.482341392858813
  ],
  "split": "train"
}
```

Initial labels are q0-first; a Pauli string’s rightmost symbol acts on q0. Identity is omitted. Values are float64 ideal expectations, not shot samples.

## Documentation

Start at the [documentation index](docs/index.md).

- **New researcher:** [research overview](docs/research/research_overview.md), [methodology](docs/research/methodology.md), [mathematical classification](docs/mathematics/slocc_classification.md).
- **Package user:** [quickstart](docs/user-guide/quickstart.md), [configurations](docs/user-guide/configurations.md), [interpreting outputs](docs/user-guide/interpreting_outputs.md).
- **Developer:** [source inventory](docs/architecture/source_inventory.md), [module reference](docs/architecture/module_reference.md), [storage/recovery](docs/architecture/storage_and_recovery.md), [contributing](CONTRIBUTING.md).
- **Professor/reviewer:** [technical briefing](docs/professor/project_briefing.md), [discussion guide](docs/professor/discussion_guide.md), [results](docs/validation/results_and_benchmarks.md), [scientific limitations](docs/validation/scientific_limitations.md).
- **Research notebooks:** [00–11 learning guide](docs/developer/notebook_guide.md). The chronological [original developer guide](docs/slocc_generation.md) and frozen [standalone release evidence](docs/standalone/release_validation.json) remain intact.

## Tests and verification

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python scripts/check_documentation.py --execute
MPLCONFIGDIR=/tmp/xpookynet-mpl .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
```

The documentation-session baseline independently passed **1,569 tests**. Final checks are recorded in [documentation verification](docs/validation/documentation_verification.md). Historical RC evidence reports 1,569 source and installed tests, 1,503 extracted-sdist tests and 12 notebook Python-cell checks; these have different scopes. Plain-cell checks are not actual Jupyter kernel validation.

## Scientific limitations and release status

Pure two- and three-qubit states only: no mixed-state/noise generator, finite shots, hardware acquisition, ML training or density-matrix reconstruction. Sampling is not Haar-uniform. Targeted preparation families are restricted, local rotations preserve entanglement invariants, and targeted basis adaptation explicitly removes dependence on original initial labels conditional on later parameters. Exact-boundary certificates are ideal-model evidence, not interval proofs. Approximate duplicate search cannot establish exhaustive freedom from equivalent or nearby states.

The frozen release candidate remains **1.0.0rc1**. Technical PASS does not erase scientific WARN or pending professor policy decisions. Million-scale generation, final 1.0.0 promotion and external publication are not authorized. Frozen candidate A is primary; verification replicas B/C are not extra training samples. No sibling checkout integration is implied.

## License and citation

Licensing approval and authoritative project citation metadata remain pending. No license grant, DOI, author list or publication is invented here. Ask the project owner for approved reuse/citation terms before redistribution. Primary scientific references are cited in the [mathematics guide](docs/mathematics/slocc_classification.md). The [release decision](docs/standalone/release_decision.json) preserves unresolved approvals.
