# XpookyNet ideal pure-state release candidate

Version: slocc_release_v1; audit: slocc_audit_v1; release digest: `b1e2961422d967df342821824d02836522cd406091392e20b1d54af8d724caa6`.
Status: **WARN — scientific review required before production**.

## Purpose and intended use

This dataset supports future reconstruction of missing Pauli expectations from a selected observed subset. Full Pauli vectors are reference targets; hidden entries must never be exposed as model inputs. Density-matrix reconstruction is not the current research objective. No experimental hardware validation is claimed.

Data represents ideal normalized pure states. Values are simulated expectation references within float64 precision. No finite-shot measurements, device noise, mixed states, hardware acquisition or neural-network training are included. Samples are **not Haar-uniform**.

## Systems and mathematical labels

2Q: SEPARABLE, ENTANGLED. 3Q: FULLY_SEPARABLE, BISEPARABLE_Q0, BISEPARABLE_Q1, BISEPARABLE_Q2, W, GHZ. A biseparable index identifies the separated physical qubit.

Concurrence, per-cut Schmidt singular values and complex Cayley hyperdeterminant/three-tangle determine labels independently of requested targets. Existing conservative guard bands reject unresolved cases. Boundary classes require validated evidence. W certificates bind approved analytical templates, parameters, local transformations and exact circuit replay. Certificates are ideal-model structural evidence, not formal interval-arithmetic proofs.

## Generation distributions

Dataset A uses the explicitly configured six-gate ensembles and G0–G3 topologies, preserving natural class frequencies and rejection reasons. Dataset B uses separate class quotas and approved product, Schmidt-pair, generalized-GHZ, single-excitation-W and vacuum-W families. Core amplitudes vary; independent local Euler rotations change basis without changing entanglement invariants. Targeted families cover restricted regions, particularly generalized-GHZ local-unitary orbits; no comprehensive class coverage is claimed.

Only RX, RY, RZ, CRX, CRY, CRZ are logged. Angles are radians and gates act in list order. Initial X+, X-, Y+, Y-, Z+, Z- labels are sampled independently and uniformly per physical qubit. Targeted generation explicitly logs inverse basis adaptation: original labels do not independently influence ideal final states conditional on core/local parameters. Exploratory initialization is retained physically.

The complete configuration, per-family distributions, margins, quotas, local layers, seeds and backend versions are in `configs/slocc_release_candidate.json`. Exploratory and targeted engines remain separate physical partitions and typed fields; no unrecorded mixture is defined.

## Observable and field specification

Ordering version: `pauli_IXYZ_lexicographic_no_identity_v1`. Cartesian product of I,X,Y,Z, removing identity; rightmost character acts on q0. Statevector basis is |q1 q0> / |q2 q1 q0>. All 15/63 expectations are float64 fixed-size Arrow lists.

2Q ordering: `IX, IY, IZ, XI, XX, XY, XZ, YI, YX, YY, YZ, ZI, ZX, ZY, ZZ`.

3Q ordering: `IIX, IIY, IIZ, IXI, IXX, IXY, IXZ, IYI, IYX, IYY, IYZ, IZI, IZX, IZY, IZZ, XII, XIX, XIY, XIZ, XXI, XXX, XXY, XXZ, XYI, XYX, XYY, XYZ, XZI, XZX, XZY, XZZ, YII, YIX, YIY, YIZ, YXI, YXX, YXY, YXZ, YYI, YYX, YYY, YYZ, YZI, YZX, YZY, YZZ, ZII, ZIX, ZIY, ZIZ, ZXI, ZXX, ZXY, ZXZ, ZYI, ZYX, ZYY, ZYZ, ZZI, ZZX, ZZY, ZZZ`.

Typed fields preserve sample/run IDs, index/attempt/seed, configuration/schema/backend provenance, initial labels/preparation/adaptation, ordered gates, angles/control/target, depth/counts/topology/family, verified labels and invariants, certificate evidence, Pauli vectors and split/group information. Versioned JSON fields preserve full scientific evidence; no statevectors or density matrices are stored. See `dataset_schema.py` and manifest schema metadata for exact field types.

## Quality and empirical coverage

Accepted records: **11871**; rejected attempts: **129**.
Class distributions, family coverage, concurrence/three-tangle quantiles, W pairwise concurrences, local entropies/Bloch vectors, initial-product frequencies and gate/angle histograms are in `docs/slocc_phase8_audit.json` and the accompanying audit report. Missing or sparsely sampled regions are not inferred to be impossible. Purity identity sums are 3/7; the maximum observed residual is 2.84e-14.

Numerical identity pairs found: 0; additional high-fidelity pairs: 3. Cross-split identity/near pairs: 0/2.

## Splits and shortcuts

Existing slocc_split_v1 uses stable cryptographic hashing with 80/10/10 proportions for this release. Explicit lineage is used if supplied; otherwise sample ID is the grouping key. Sample IDs do not identify all equivalent physical states. Approximate, bounded candidate search followed by exact Pauli-fidelity evaluation cannot prove global duplicate freedom. Numerical identity thresholds are not symbolic proofs. Cross-split high-fidelity findings require review; this release does not silently reassign existing splits.

A separate future held-out-family evaluation can reserve vacuum-W entirely from training, retaining single-excitation-W training examples. It needs an explicit new split-policy version. Family coverage is not the same as held-out-state evaluation.

Circuit depth/counts, initialization, family, engine, angle-distribution IDs and certificates may reveal the label. They are provenance/quality metadata, not default model features. SLOCC labels are auxiliary ground truth; complete Pauli vectors are targets. Any future observed-feature mask must prevent target leakage.

## Reproducibility, resources and limitations

A/B/C logical record and scientific-audit equality: True. Source/environment digests, exact configuration, gate logs, immutable commits, checksums and separate rejected-attempt diagnostics are preserved. Qiskit statevectors and bitmask Pauli references retain existing numerical policy. Backend changes cannot silently resume runs.

Environment: {'code_revision': None, 'code_revision_note': 'Active research workspace is not a Git checkout', 'numpy': '2.5.4', 'pyarrow': '26.0.1', 'python': '3.14.8', 'qiskit': '2.6.1', 'software_version': 'slocc_storage_v1', 'source_sha256': '09802874d7786ca62a5dc7e45bb74d6661df1088a84a1051c7af9f8b56f0a85a'}. Hardware details and measured runtime/RSS/shard scaling are in the audit JSON. Local POSIX durability assumptions apply; cloud/network-filesystem guarantees are not established. Resource estimates are planning assumptions, and checkpoint memory/runtime checks are soft bounds rather than OS-enforced limits.

Million-scale production, noise/finite-shot inference, device validation, class-manifold uniformity and unrestricted ML generalization are unsupported interpretations. This release candidate requires documented warning review and a separately authorized production configuration.

## Measured class and family representation

| Class | Exploratory | Targeted |
| --- | ---: | ---: |
| 2Q ENTANGLED | 1315 | 1000 |
| 2Q SEPARABLE | 668 | 1000 |
| 3Q BISEPARABLE_Q0 | 150 | 1000 |
| 3Q BISEPARABLE_Q1 | 152 | 1000 |
| 3Q BISEPARABLE_Q2 | 167 | 1000 |
| 3Q FULLY_SEPARABLE | 500 | 1000 |
| 3Q GHZ | 919 | 1000 |
| 3Q W | 0 | 1000 |

W is split 500/500 between single-excitation and vacuum-W. Targeted ENTANGLED
concurrence spans 0.061746–0.999533; generalized-GHZ three-tangle spans
0.003814–0.999765. W q0–q1 concurrence medians are 0.5455 and 0.3575 respectively.
These describe family-restricted empirical coverage, not the complete manifolds.

Use **revision-2 A/pilot only** as the candidate. B/C are verification replicas,
not extra training data. The two cross-split neighbors are train/test pairs of 2Q
separable states, with fidelities .9990223098 and .9993708815. One crosses engines.
No known parent lineage was supplied; zero known-lineage violations is not proof
of physical independence. The vacuum-W holdout proposal tests W-family transfer
only; it does not create an all-eight-class held-out-family benchmark.

All 1,485 tests and eleven Python-cell notebook checks passed. Native Jupyter
kernel transport is unverified because of sandbox socket restrictions. Hardware:
Intel i7-1165G7, 8 logical CPUs, Linux 7.2.11. Peak RSS across the three independent
workers was 359–446 MiB, including audit/recovery. CKW cancellation can yield tiny
positive sqrt-roundoff for analytically zero pair concurrences; these are diagnostic
residuals and never alter classification.

A separately reviewed production specification, warning disposition, scratch-disk
budget and explicit authorization are required. **No million-scale generation was
performed or authorized.**
