# Research overview

The project supplies ideal quantum measurement references for future experiments on reconstructing missing Pauli expectations. A quantum state fixes correlations among measurements: the reference dataset pairs a completely specified simulated state with all such correlations and an independently checked entanglement category. No reconstruction model has been trained by this software, and dataset creation is not evidence of downstream predictive accuracy.

A qubit is a normalized vector in a two-dimensional complex space. Two and three qubits require only four and eight amplitudes, making exact statevector simulation and exhaustive Pauli-reference calculation practical on a CPU. Their pure-state SLOCC classifications are also understood. Beginning with this scope makes the mathematical ground truth inspectable; it does not solve the substantially different classification problem for mixed states or larger systems.

**Pure** means the complete system is represented by one statevector up to global phase. **SLOCC** means stochastic local operations and classical communication: two pure states are equivalent when each can be converted to the other with nonzero success probability by operations local to the parties. For a fixed number of parties, invertible local transformations characterize this equivalence. Local unitary rotations are a particularly simple class-preserving subset. They can change measurements without changing concurrence or three-tangle.

The two-qubit classes are SEPARABLE and ENTANGLED. Three qubits have FULLY_SEPARABLE, three BISEPARABLE_Qi partitions (Qi is the separated qubit), W and GHZ. These are eight labels across **two different system sizes**, not eight classes of a three-qubit system.

## Two complementary experiments

Exploratory generation samples a circuit from a declared ensemble, simulates it and asks which class results. Its observed frequencies are scientifically meaningful only relative to that ensemble, its numerical rejection policy and its topology/depth settings. The program does not rebalance these outcomes.

Targeted generation selects a class and an approved parameterized family, samples its core parameters and local rotations, then independently verifies the result. This supplies boundary classes that unconstrained continuous sampling cannot reliably hit. A requested class is a construction goal, not a label accepted on trust. Both engines retain provenance, and combining them requires explicit source/mixture interpretation.

## What a row establishes

An accepted row has a strict logical gate log, reproducible sampling provenance, validated pure-state classification, auditable structural evidence where required, and a complete float64 Pauli vector. Parquet schemas, work-unit journals and checksums make this record auditable after writing and restart. Rejected attempts remain separate evidence.

The row does not establish hardware behavior, shot noise, Haar-uniformity, exhaustive class-manifold coverage, formal interval certification, or freedom from all near-duplicates. Metadata such as circuit family must not become an unintended model shortcut. Future reconstruction inputs are observed expectations plus their masks; hidden expectations are targets, while SLOCC classes and provenance remain evaluation/audit information.

Read the [methodology](methodology.md), [mathematics](../mathematics/slocc_classification.md), and [scientific limitations](../validation/scientific_limitations.md) before interpreting a dataset release.
