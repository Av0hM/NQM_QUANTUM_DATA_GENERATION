# Constructive preparation families

Implementation: [targeted_templates.py](../../src/xpookynet_slocc/targeted_templates.py), [targeted_generator.py](../../src/xpookynet_slocc/targeted_generator.py). Gates below are chronological. Role qubits are mapped to physical indices by a logged permutation; no SWAP gate is inserted.

## Common preparation stages

Each qubit first receives its randomly selected Pauli preparation. The exact reversed, negated local log then adapts the state back to |0…0⟩. Both stages remain visible. Next come the core and relative phases, followed by configurable local RZ,RY,RZ layers. For a layer with chronological angles (α,β,γ), the matrix acting on the state is RZ(γ)RY(β)RZ(α). All angles and stages are serialized. Initial labels do not independently alter the targeted ideal distribution conditional on the later parameters.

## Product

Starting from the adapted zero state, no entangling core is needed. Independent Euler layers prepare a tensor product of single-qubit states. The verified classes are SEPARABLE (2Q) or FULLY_SEPARABLE (3Q), with C=0 or ranks (1,1,1). Local rotations preserve product structure. With zero local layers the output is the zero product state; the API permits this and does not promise arbitrary diversity for that setting.

## Schmidt pair and biseparable states

On roles u,v append RY(2θ,u), CRY(π,u→v), RZ(φ,u). Up to a common phase this produces

\[\cos\theta|00\rangle+e^{i\phi}\sin\theta|11\rangle.\]

RY creates cosθ|0⟩+sinθ|1⟩; conditioned RY(π)|0⟩=|1⟩ copies the support into the pair; RZ supplies relative phase e^{iφ}. C=|sin2θ|. In 3Q, role 2 remains separate and maps to the requested Qi; pair roles may be permuted. Arbitrary subsequent local rotations preserve the partition, and no later gate couples Qi to the pair. The two pair-qubit cut spectra have coefficients |cosθ|,|sinθ|; the separated cut has (1,0).

The low-level core requires 0<θ<π/2. Sampling uses θ∈[m,π/2−m) for the uniform-angle law, default m=.03, or stratifies invariant strength with the same lower safety strength. The configuration permits m from 1e−3 through .2. This sampling margin is not the classifier's zero tolerance.

## Generalized GHZ

Append RY(2θ,u), CRY(π,u→v), CRY(π,u→w), RZ(φ,u). The only occupied core basis states are |000⟩ and |111⟩, with amplitudes cosθ and e^{iφ}sinθ up to global phase. D=cos²θ sin²θ e^{2iφ}, so τ₃=sin²2θ. All cut spectra coincide. Local rotations preserve this equality; therefore this family does not explore every GHZ-class entanglement structure. The classifier still verifies the output independently.

## W1 and W2: stage-by-stage derivation

Let nonnegative normalized amplitudes satisfy a²+b²+c²+d²=1, with b,c,d≥m. W1 sets a=0; W2 requires a≥m. Define t=√(b²+c²+d²), r=√(c²+d²), θ=2atan2(t,a), α=2atan2(r,b), β=2atan2(d,c).

Starting from |000⟩ in role order |w v u⟩:

| Stage | Operation | State up to accumulated global phase |
|---|---|---|
| 1 | RY(θ,u) | a\|000⟩+t\|001⟩ |
| 2 | CRY(α,u→v) | a\|000⟩+b\|001⟩+r\|011⟩ |
| 3 | CNOT-equivalent v→u | a\|000⟩+b\|001⟩+r\|010⟩ |
| 4 | CRY(β,v→w) | a\|000⟩+b\|001⟩+c\|010⟩+d\|110⟩ |
| 5 | CNOT-equivalent w→v | a\|000⟩+b\|001⟩+c\|010⟩+d\|100⟩ |

Each CNOT-equivalent is **CRX(π) then RZ(π/2) on its control**, giving common phase e^{−iπ/4}; two contribute −i. The logged core contains seven approved gates. This phase does not change the target ray. The derivation checks support at every stage rather than assuming the recipe is correct.

Local RZ phases on u,v,w give, up to a global phase,

\[a|000\rangle+b e^{i\phi_u}|001\rangle+c e^{i\phi_v}|010\rangle+d e^{i\phi_w}|100\rangle.\]

All hyperdeterminant monomials vanish on this support. Nonzero b,c,d give rank two across every cut: for example det(ρu)=b²(c²+d²)>0; the other expressions follow cyclically. The vacuum amplitude does not enter that determinant except through normalization. For the core, pair concurrences are 2bc,2bd,2cd; subsequent local unitaries preserve them. Uniform/Dirichlet amplitude policies vary these strengths, unlike repeated local rotations of one canonical W.

`w_analytical_state` constructs this expected vector directly by setting index `1 << physical_qubit`. The certificate checks permutation, parameter domain, exact stage log, local-only post-operations, exact replay and analytical agreement up to global phase. A different circuit cannot inherit a certificate merely through a family string.

```python
import numpy as np
from qiskit.quantum_info import Statevector
from xpookynet_slocc import circuit_from_gates
from xpookynet_slocc.targeted_templates import w_core_gates, w_analytical_state
amplitudes = (0., 1/np.sqrt(3), 1/np.sqrt(3), 1/np.sqrt(3))
actual = Statevector.from_instruction(circuit_from_gates(3,w_core_gates(amplitudes))).data
expected = w_analytical_state(amplitudes)
assert abs(abs(np.vdot(expected,actual))-1) < 1e-12
```

These families provide constructive coverage, not a uniform measure over a SLOCC orbit. Strict amplitude margins intentionally exclude singular boundaries. New families would require new derivations, certificate semantics and independent tests; none is added by this documentation work.
