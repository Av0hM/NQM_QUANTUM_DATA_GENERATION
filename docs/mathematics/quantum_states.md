# Statevectors, phases and indexing

A single qubit is |ψ⟩=α|0⟩+β|1⟩, α,β∈ℂ, with |α|²+|β|²=1. The column vector is (α,β)ᵀ. Multiplying every component by e^{iγ} changes no expectation value. Relative phase between components does matter. Calculations use complex128 amplitudes and float64 real references; the program rejects an invalid norm rather than silently normalizing an input record.

For two qubits the array is (a₀,a₁,a₂,a₃), representing a₀|00⟩+a₁|01⟩+a₂|10⟩+a₃|11⟩ in **|q1 q0⟩** order. For three, array index j=q0+2q1+4q2 represents **|q2 q1 q0⟩**. Index 1 is |001⟩, an excitation on q0; index 4 is |100⟩, an excitation on q2.

A product with physical labels [q0,q1,q2] has tensor vector |q2⟩⊗|q1⟩⊗|q0⟩. For example labels [X+,Z−] give (0,0,1/√2,1/√2), i.e. (|10⟩+|11⟩)/√2. Labels [Z−,Z+,Z+] give the three-qubit array with a₁=1. Never reverse a label list implicitly to match a displayed ket.

| Label | Column vector | Chronological preparation from \|0⟩ |
|---|---|---|
| Z+ | (1,0) | Empty sequence |
| Z− | (0,1) | RY(π) |
| X+ | (1,1)/√2 | RY(π/2) |
| X− | (1,−1)/√2 | RY(−π/2) |
| Y+ | (1,i)/√2 | RX(−π/2) |
| Y− | (1,−i)/√2 | RX(π/2) |

Each vector satisfies P|P±⟩=±|P±⟩. The recipes in [initial_states.py](../../src/xpookynet_slocc/initial_states.py) give the displayed phase convention, not merely equivalent rays. `pauli_eigenstate` returns a fresh vector; `prepare_pauli_product` records labels and operations in circuit metadata.

```python
import numpy as np
from qiskit.quantum_info import Statevector
from xpookynet_slocc import prepare_pauli_product
state = Statevector.from_instruction(prepare_pauli_product(['X+', 'Z-']))
np.testing.assert_allclose(state.data, np.array([0,0,1,1])/np.sqrt(2), atol=1e-12)
```

This example and other complete Python fences in the new guides are executed by the documentation checker. Circuit drawing order and statevector bit significance are different concepts; use physical qubit indices and the explicit basis rule whenever transposing coefficient matrices.
