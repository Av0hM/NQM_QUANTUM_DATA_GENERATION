# Ideal pure-state dataset card — software release candidate supplement

This additive card does not replace the frozen Phase 8/8.1 evidence.

Purpose: ideal pure 2Q/3Q references for future reconstruction of missing Pauli expectations. Complete vectors contain 15/63 float64 ideal statevector expectations, not finite-shot data or hardware measurements. Density-matrix reconstruction is not the current objective.

Labels: SEPARABLE, ENTANGLED (2Q); FULLY_SEPARABLE, BISEPARABLE_Q0/Q1/Q2, W, GHZ (3Q). Existing independent invariants, conservative numerical guard bands and structural certificates determine acceptance. Rejected attempts remain separate diagnostics.

Sources: exploratory strict six-rotation circuits preserve natural frequencies; class-targeted product, Schmidt-pair, generalized-GHZ and two W families use explicit quotas. Neither is Haar-uniform. Some families cover restricted regions; local-unitary variation is not equivalent to entanglement-structure diversity. Targeted initialization is explicitly adapted and does not independently influence the final state conditional on remaining parameters.

Ordering: lexicographic product I,X,Y,Z without all-identity; rightmost operator acts on q0. Full vectors are reference targets. Reconstruction inputs must expose only selected observed values, their masks and legitimate measurement context. Classes/invariants are evaluation labels; engines, recipes, certificates and parameters are audit metadata.

Splits: stable SHA256 lineage key when available, otherwise sample ID, default 80/10/10. Sample-ID splits do not prove state independence. Bounded fingerprint/block candidate search followed by fidelity verification is approximate. Two original cross-split pairs were distinct near states, not demonstrated exact duplicates; retention policy approval remains pending. No original splits or records were modified.

The original candidate is A/pilot under release_candidate_v2. B/C are logical verification replicas, not additional training samples. The standalone release pilot is separate and is not added to the original release. Its actual counts, environment, integrity checks and logical equality are recorded in release_validation.json.

Certificates are ideal-model evidence, not formal interval arithmetic. No mixed-state, noise, finite-shot, hardware, neural-network, GPU, distributed or cloud claims apply. Local POSIX durability was tested; million-scale audit/recovery is uncalibrated. Software release and production dataset approval are separate decisions.
