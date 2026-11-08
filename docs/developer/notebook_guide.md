# Notebook learning guide

Read in numeric order for a course, but execute each independently. No notebook depends on another notebook’s side effects. Choose the local VS Code/Jupyter interpreter deliberately; notebook 00 prints `sys.executable`. Package imports prefer an installed package and fall back to checkout source where needed. Some later notebooks read retained research reports; those reports are not bundled large datasets.

Run all code-cell smoke checks with `MPLCONFIGDIR=/tmp/xpookynet-mpl .venv/bin/python scripts/check_slocc_notebooks.py --plain-python`. This uses fresh Python processes and Agg, not a live kernel. Actual kernel transport requires sockets; historical sandbox validation was blocked.

## 00_environment_check

[Open notebook](../../notebooks/slocc_generation/00_environment_check.ipynb)

**Prerequisites:** Basic Python and environment selection.

**Main ideas/equations:** Normalization and 2^n dimension.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.__file__`, `xpookynet_slocc.__version__`, `xpookynet_slocc.numerics`.

**Executable structure:** 3 code cells; 2 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** Environment and conventions; Interpretation; Validation checklist.

**Learning outcome:** Recognize interpreter/dependency/import errors before interpreting scientific results.

## 01_pauli_initialization

[Open notebook](../../notebooks/slocc_generation/01_pauli_initialization.ipynb)

**Prerequisites:** Statevector and tensor-product basics.

**Main ideas/equations:** P|P±⟩=±|P±⟩.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.numerics`.

**Executable structure:** 3 code cells; 0 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** Six Pauli eigenstates and product inputs; Interpretation; Validation checklist.

**Learning outcome:** Relate physical q0-first labels to little-endian tensor vectors.

## 02_rotation_gates

[Open notebook](../../notebooks/slocc_generation/02_rotation_gates.ipynb)

**Prerequisites:** Complex numbers and Pauli matrices.

**Main ideas/equations:** R_P(θ)=cos(θ/2)I−i sin(θ/2)P.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.numerics`.

**Executable structure:** 3 code cells; 0 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** Strict local rotations; Interpretation; Validation checklist.

**Learning outcome:** Read half-angle signs and chronological operation logs.

## 03_controlled_rotations

[Open notebook](../../notebooks/slocc_generation/03_controlled_rotations.ipynb)

**Prerequisites:** Local rotations and two-qubit products.

**Main ideas/equations:** C=2|a₀a₃−a₁a₂| (diagnostic).

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.numerics`.

**Executable structure:** 4 code cells; 3 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** Controlled rotations and input-dependent entanglement; Interpretation; Validation checklist.

**Learning outcome:** Explain why a controlled gate may or may not entangle its input.

## 04_random_circuits

[Open notebook](../../notebooks/slocc_generation/04_random_circuits.ipynb)

**Prerequisites:** Gate logs, seeds and topology.

**Main ideas/equations:** Per-sample SeedSequence; normalization.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.numerics`, `xpookynet_slocc.random_generator`.

**Executable structure:** 5 code cells; 10 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** 04 — Reproducible exploratory random circuits; Reproduction and multiple seeds; Topology examples; Small statistical experiment; Interpretation; Validation checklist.

**Learning outcome:** Reproduce the same sampled circuit independent of batch order and inspect distributions.

## 05_slocc_classification

[Open notebook](../../notebooks/slocc_generation/05_slocc_classification.ipynb)

**Prerequisites:** Schmidt decomposition and polynomial invariants.

**Main ideas/equations:** Concurrence, cut ranks, τ₃=4|D|.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.classification_certificates`, `xpookynet_slocc.classification_policy`, `xpookynet_slocc.numerics`, `xpookynet_slocc.random_generator`, `xpookynet_slocc.slocc_classifier`.

**Executable structure:** 5 code cells; 9 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** 05 — Independent pure-state SLOCC classification; Certificates and invariance; Numerical boundaries: rejection is not a physical class; Small Phase 2 experiment; Interpretation and checklist.

**Learning outcome:** Separate mathematical classes from validation ambiguity and inspect certificates.

## 06_pauli_expectations

[Open notebook](../../notebooks/slocc_generation/06_pauli_expectations.ipynb)

**Prerequisites:** Hermitian expectations and tensor ordering.

**Main ideas/equations:** mP=⟨ψ|P|ψ⟩; ΣmP²=2^n−1.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.numerics`, `xpookynet_slocc.observable_enrichment`, `xpookynet_slocc.observables`, `xpookynet_slocc.random_generator`, `xpookynet_slocc.slocc_classifier`.

**Executable structure:** 8 code cells; 18 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** 06 — Complete ideal Pauli expectation references; Complex amplitudes and global phase; Clean references and rejected classifications; Interpretation and validation checklist.

**Learning outcome:** Read all 15/63 references and recognize ideal rather than finite-shot data.

## 07_targeted_slocc_states

[Open notebook](../../notebooks/slocc_generation/07_targeted_slocc_states.ipynb)

**Prerequisites:** Classification and family derivations.

**Main ideas/equations:** Schmidt/GHZ/W amplitude maps.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.numerics`, `xpookynet_slocc.observables`, `xpookynet_slocc.slocc_classifier`, `xpookynet_slocc.targeted_generator`, `xpookynet_slocc.targeted_templates`, `xpookynet_slocc.w_certificate`.

**Executable structure:** 8 code cells; 19 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** 07 — Independently verified targeted SLOCC families; Vary core amplitudes, not just local rotations; W construction and its phase accounting; Local-unitary invariance and forged certificates; Interpretation and checklist.

**Learning outcome:** Compare requested and independently verified classes and understand W evidence.

## 08_dataset_streaming

[Open notebook](../../notebooks/slocc_generation/08_dataset_streaming.ipynb)

**Prerequisites:** Records and local filesystems.

**Main ideas/equations:** Atomic publication and deterministic work coverage.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.dataset_csv`, `xpookynet_slocc.dataset_pipeline`, `xpookynet_slocc.dataset_schema`, `xpookynet_slocc.numerics`, `xpookynet_slocc.observables`, `xpookynet_slocc.parquet_writer`, `xpookynet_slocc.targeted_generator`.

**Executable structure:** 5 code cells; 13 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** 08 — Streaming datasets and crash-safe resume; Tiny mixed-engine run; Interruption after rename, before commit publication; Small CSV export; Bounded batches and memory observations; Interpretation and checklist.

**Learning outcome:** Write/read tiny temporary datasets and reason about interruption/resume.

## 09_performance_benchmarks

[Open notebook](../../notebooks/slocc_generation/09_performance_benchmarks.ipynb)

**Prerequisites:** Backend parity and timing.

**Main ideas/equations:** Pauli bitmask action; residuals and throughput.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.execution_backend`, `xpookynet_slocc.numerics`, `xpookynet_slocc.performance`.

**Executable structure:** 5 code cells; 5 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** 09 — CPU performance and reference parity; Where the time goes; Pauli arithmetic and complete validated calls; Scientific decisions and statevectors; Memory, recovery and recommended configuration; Interpretation and checklist.

**Learning outcome:** Separate measured speedup from assumptions and retain reference arithmetic.

## 10_dataset_quality_audit

[Open notebook](../../notebooks/slocc_generation/10_dataset_quality_audit.ipynb)

**Prerequisites:** Release specification and basic statistics.

**Main ideas/equations:** F=(1+m·n)/2^q.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.dataset_pipeline`, `xpookynet_slocc.duplicate_audit`, `xpookynet_slocc.observables`, `xpookynet_slocc.release_specification`, `xpookynet_slocc.resource_planner`, `xpookynet_slocc.scientific_audit`.

**Executable structure:** 5 code cells; 7 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** 10 — Scientific dataset quality audit; Class and initial-state coverage; Circuit and entanglement distributions; Fidelity, duplicates and split leakage; Resources, provenance and dataset card; Interpretation and checklist.

**Learning outcome:** Interpret coverage/leakage warnings without claiming exhaustive detection.

## 11_release_readiness

[Open notebook](../../notebooks/slocc_generation/11_release_readiness.ipynb)

**Prerequisites:** Audit findings and evaluation goals.

**Main ideas/equations:** Observed/missing masks and resource estimates.

**Production imports found:** `xpookynet_slocc`, `xpookynet_slocc.measurement_masks`, `xpookynet_slocc.observables`, `xpookynet_slocc.release_readiness`.

**Executable structure:** 6 code cells; 6 explicit assertion tokens (not a test coverage count).

**Notebook section titles:** Phase 8.1 — Scientific release readiness; The two close pairs; Coverage, neighbors and shortcut risks; Proposed evaluation overlays; Safe ideal-observable masking; Operational evidence and approval; Interpretation and checklist.

**Learning outcome:** Explain scientific WARN, proposed holdouts and separate production approval.

## Maintenance boundary

The notebooks demonstrate production functions; they are not alternative implementations of generators, classification or storage. Small independent matrices/concurrence demonstrations are pedagogical reference calculations, not a second production classifier. Keep new examples short, seeded, isolated and assertion-bearing. Do not make notebooks launch production jobs or persist large output. Read the corresponding mathematics guide when interpreting an experiment.
