# Sampling policies and coverage

## Implemented laws

The exploratory law is `uniform_0_2pi_v1`: each sampled rotation angle is uniform on [0,2π). `sampling.INITIAL_LABEL_ORDER` is X+, X−, Y+, Y−, Z+, Z−; each qubit draws independently from six equally likely values. This differs only in enumeration from `initial_states.PAULI_LABELS`, not the supported states. Future discrete, boundary-focused or mixture laws are not implemented by the current exploratory dispatcher.

| Group | Implemented constraint | Interpretation |
|---|---|---|
| G0 | Zero controlled gates; local rotations only | Product-state construction, with structural evidence still audited |
| G1 | At least one controlled gate; in 3Q one selected pair only | The other qubit may receive local gates |
| G2 | 3Q only; controlled edges connect all three qubits | Does not guarantee genuine entanglement; rejected for 2Q |
| G3 | Configurable local/controlled counts and valid endpoints | “Deeper” is an intended use, not a hidden minimum depth |

Gate counts are explicit; Qiskit logical depth depends on scheduling of disjoint operations and preparation gates. `interaction_pair` and allowed axis lists further constrain the ensemble. The actual log and realized edges are retained. A topology label never serves as the class label.

## Targeted distributions

`uniform_amplitude_angles_v1` uses uniform Schmidt angles away from endpoints or sequential bounded hyperspherical W angles. `stratified_strength_v1` is available for Schmidt-pair/GHZ families: index modulo `strength_strata` selects a stratum in concurrence or three-tangle, with random position within it. `margin_dirichlet_squared_v1` is W-specific: for k=3 or 4 nonzero amplitudes and a Dirichlet draw x, amplitudes are √(m²+(1−km²)xᵢ). This enforces normalization and amplitude margin m. These laws are distinct and all are logged.

Phases are uniform [0,2π). Each local layer appends RZ, RY, RZ on every qubit with independently uniform angles. This is not Haar sampling of local SU(2); a uniform polar angle is not a uniform spherical direction. Local layers do not broaden invariant distributions. Core angles/amplitudes must vary to diversify entanglement strength. Default margin .03 is a sampling constraint; classifier tolerances remain unchanged.

## Empirical coverage versus theory

The [Phase 8 report](../slocc_phase8_audit.json) records 3,871 accepted exploratory states out of 4,000 requests and 8,000 targeted states, 1,000 per class. W targeted samples use both families, 500 each. Exploratory W absence is compatible with the ensemble and conservative zero-certification policy. It is not evidence that W does not exist.

The [Phase 8.1 review](../slocc_phase8_1_review.json) investigates two cross-split 2Q separable neighbors with F≈0.9990223 and 0.9993709. They are distinct states, with no declared shared lineage; neither is an exact duplicate. Their retention remains a disclosed evaluation-policy decision. Approximate search is not exhaustive.

Generalized-GHZ plus local unitaries does not cover the entire GHZ SLOCC class: its three one-qubit spectra coincide, whereas generic GHZ-class states need not have this property. W1 has no vacuum amplitude in its core; W2 adds one, but the implemented parameter ranges, local orbits and sampling measure must not be equated with comprehensive coverage. For W, τ₃ is identically zero and cannot measure diversity; use pairwise concurrence and cut spectra. For biseparable states inspect pair strength and the separated qubit's Bloch direction. For product states inspect local Bloch directions, not entanglement strength.

## Evaluation safeguards

Quotas are properties of the targeted experiment, not estimates of natural class prevalence. Preserve separate engine/family counts and rejection denominators. Gate counts, adaptation logs and certificate types can reveal class through construction; they are audit-only metadata. Reconstruction features may include only observed Pauli values, masks and legitimate measurement context. Hidden values remain targets. Proposed held-out-family and cross-engine evaluations supplement the fixed state split; they do not rewrite committed assignments or prove universal generalization.
