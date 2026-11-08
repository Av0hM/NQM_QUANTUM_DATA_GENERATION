# Numerical validation responsibilities

`numerics.ATOL=1e−12` and `RTOL=0` are short-circuit foundation checks, not universal SLOCC thresholds. `ClassificationPolicy` distinguishes norm tolerance, zero-roundoff allowances, resolved-nonzero quality margins and independent consistency bounds. The exact table and branch rules are in [classification mathematics](../mathematics/slocc_classification.md).

No arbitrary floating-point vector can generally establish exact membership of an algebraic boundary. Requiring evidence for rank-one cuts or zero hyperdeterminant avoids manufacturing W/product labels by thresholding. Certificates must also agree numerically with the simulated output; evidence and invariants are complementary.

Observable input/reality/range/squared-sum checks share the same policy across Qiskit and bitmask arithmetic. `validate=False` does not produce a clean reference. Independent parity tests compare all entries with complex phases, not just selected real canonical cases. Never round/clip references to pass parity, and never change thresholds during a performance comparison.

When investigating a disagreement, retain sample ID/config/index, operation log, statevector for local debugging, certificate status, all margins and both backend outputs. Diagnose ordering, phase, numerical resolution and invalid evidence separately. A resolved scientific discrepancy blocks release; a documented ambiguous sample is rejected and counted.
