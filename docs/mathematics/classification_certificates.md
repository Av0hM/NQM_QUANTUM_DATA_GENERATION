# Structural classification certificates

A computed value near zero cannot distinguish an exactly vanishing polynomial from a small nonzero one. This matters for product cuts and W/GHZ separation. The classifier therefore combines numerical invariants with auditable evidence about the **specific prepared state**, not the requested target class.

## Three mechanisms

`classification_certificates.ReferenceCertificate` stores explicit base amplitudes, local operations, global phase and origin. Base binary64 real/imaginary components are treated as exact rational numbers using `Fraction`. All 2×2 minors of each coefficient matrix are checked for zero, and the hyperdeterminant is evaluated with exact rational complex arithmetic. Only local rotations may follow. This proves properties of that ideal base model; it does not turn arbitrary approximate amplitudes into an analytical canonical state.

`CircuitCertificate` stores the complete strict-gate log from |0…0⟩. In the current 2Q/3Q scope, a qubit untouched by any controlled operation is structurally separated. The certificate does not claim that every connected circuit entangles, or detect every special-angle cancellation. This conservative mechanism supplies product and disconnected biseparable evidence.

`w_certificate.WFamilyCertificate` binds initial labels, explicit inverse adaptation, normalized nonnegative core amplitudes, phases, role permutation, local rotations, complete operations, family, margin and origin. Validation reconstructs the approved recipe and requires log equality. It then replays the state and checks the independent sparse analytical W vector after local evolution, up to global phase. Both W families have structurally zero D and nonzero excitations; the classifier separately requires all three resolved rank-two cuts and numerical τ₃ consistent with zero.

## Binding and rejection

For reference/circuit certificates, supplied amplitudes must equal replay amplitudes exactly (`np.array_equal`), not merely pass a broad fidelity threshold. W validation likewise binds the approved operation list and replay. This strict binding is why a rounded or phase-modified state cannot reuse a certificate without a corresponding valid replay model. Mathematical global-phase invariance does not mean arbitrary unrecorded phase edits satisfy evidence binding.

Origin must be nonempty; phases and parameters must be valid. Tampered gates, different statevectors, forbidden post-entangling operations, invalid amplitude domains or an unsupported object reject with structured invalid-certificate information. Zero-cut/tangle evidence must also agree with the numerical SVD/polynomial; contradictory invariants are rejected.

## What is and is not proved

Certificates provide ideal-model algebra plus reproducible floating-point binding. They are more informative than a tiny three-tangle and more auditable than a target label. They are **not formal interval-arithmetic proofs of all rounding error**, and do not establish properties of noisy hardware or arbitrary mixed states. Replaying under another library version may not satisfy exact equality, which is one reason resume/environment provenance is strict.

Source and tamper/regression tests are linked in the [module reference](../architecture/module_reference.md). W certification, classifier acceptance and Pauli validation are separate gates; none substitutes for the others.
