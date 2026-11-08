"""Optional float64 Pauli engine; Qiskit ordering, no density reconstruction."""
from functools import lru_cache
import numpy as np
from .observables import pauli_labels, _compute_validated

ALGORITHM_VERSION='numpy_bitmask_pauli_v1'


@lru_cache(maxsize=2)
def pauli_action(n: int):
    """P|j> = i**ny * (-1)**popcount(j & zmask) |j xor xmask>."""
    labels=pauli_labels(n); indices=np.arange(2**n)
    permutations=[]; phases=[]
    for label in labels:
        xmask=sum(1<<q for q,s in enumerate(reversed(label)) if s in 'XY')
        zmask=sum(1<<q for q,s in enumerate(reversed(label)) if s in 'YZ')
        ny=label.count('Y')
        permutations.append(indices^xmask)
        phases.append([(1j**ny)*(-1)**((int(j)&zmask).bit_count()) for j in indices])
    permutation=np.asarray(permutations,dtype=np.intp); phase=np.asarray(phases,dtype=np.complex128)
    permutation.setflags(write=False); phase.setflags(write=False)
    return permutation,phase


def bitmask_values(data: np.ndarray, n: int) -> np.ndarray:
    permutation,phase=pauli_action(n)
    return np.sum(data[permutation].conj()*phase*data[None,:],axis=1)


def bitmask_batch_values(states: np.ndarray,n: int) -> np.ndarray:
    """Raw benchmark kernel: caller supplies a bounded (batch,2**n) array."""
    permutation,phase=pauli_action(n)
    return np.sum(states[:,permutation].conj()*phase[None,:,:]*states[:,None,:],axis=2)


def compute_fast_pauli_expectations(statevector,n_qubits=None,validate=True):
    return _compute_validated(statevector,n_qubits,validate,evaluator=bitmask_values,
                              reference_version=ALGORITHM_VERSION)
