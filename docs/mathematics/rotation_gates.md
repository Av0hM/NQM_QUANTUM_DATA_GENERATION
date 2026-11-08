# Rotation-only logical gates

Pauli matrices obey P²=I. Separating even and odd powers in the exponential gives

\[
R_P(\theta)=e^{-i\theta P/2}=\cos(\theta/2)I-i\sin(\theta/2)P.
\]

Writing c=cos(θ/2), s=sin(θ/2):

\[
R_X=\begin{pmatrix}c&-is\\-is&c\end{pmatrix},\quad
R_Y=\begin{pmatrix}c&-s\\s&c\end{pmatrix},\quad
R_Z=\begin{pmatrix}e^{-i\theta/2}&0\\0&e^{i\theta/2}\end{pmatrix}.
\]

Angles are radians; the half-angle convention is essential. A chronological log [A,B] acts as BA|ψ⟩. A 2π single-qubit rotation is −I, a global phase locally; under control the analogous phase is relative between control branches and cannot simply be dropped.

For each P, CRP=|0⟩⟨0|c⊗It+|1⟩⟨1|c⊗RP,t in **control-first tensor notation**. With q0 control and q1 target, Qiskit basis |q1 q0⟩ gives the explicit matrix

\[
CR_P=\begin{pmatrix}1&0&0&0\\0&r_{00}&0&r_{01}\\0&0&1&0\\0&r_{10}&0&r_{11}\end{pmatrix}.
\]

Substitution yields CRX with controlled block [[c,−is],[−is,c]], CRY with [[c,−s],[s,c]], and CRZ=diag(1,e^{−iθ/2},1,e^{iθ/2}). For q1 control/q0 target the basis matrix is diag(I₂,RP). Thus a displayed block-diagonal matrix is not valid for every endpoint ordering. `Gate` stores target and optional control explicitly and rejects equality/out-of-range indices.

## Entangling and non-entangling cases

Control |0⟩ makes CRY(θ) act trivially. Control |1⟩ applies a local target rotation, leaving an initially product input product. With control |+⟩ and target |0⟩, CRY(π) gives (|00⟩+|11⟩)/√2. More generally control superposition entangles only if the two conditional target states are not proportional. A target rotation eigenvector can leave the state product while giving the control a relative phase. Gate presence alone is therefore not an entanglement witness.

## CNOT-equivalent recipe

Chronologically append CRX(π,c,t), then RZ(π/2,c). Since RX(π)=−iX, the controlled branch initially has an extra −i. The subsequent control rotation gives phase e^{−iπ/4} on branch 0 and e^{iπ/4}(−i)=e^{−iπ/4} on branch 1. The whole operation is exactly e^{−iπ/4}CX. Omitting the RZ changes a relative phase.

```python
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
from xpookynet_slocc import circuit_from_gates
from xpookynet_slocc.targeted_templates import cnot_rotations
for control, target in ((0,1),(1,0)):
    ref = QuantumCircuit(2)
    ref.cx(control,target)  # independent reference only, not a logged preparation
    actual = circuit_from_gates(2,cnot_rotations(2,control,target))
    np.testing.assert_allclose(Operator(actual).data,
        np.exp(-1j*np.pi/4)*Operator(ref).data, atol=1e-12)
```

The six allowed operations suffice for the implemented Euler, Schmidt, GHZ and W recipes because each recipe is explicitly expressed in them. This is not a claim that any fixed gate-count/topology configuration reaches every possible state. See [gates.py](../../src/xpookynet_slocc/gates.py) and [targeted_templates.py](../../src/xpookynet_slocc/targeted_templates.py).
