"""Auditable rotation-only cores. Functions return chronological operations."""
import math
from numbers import Real
import numpy as np
from qiskit.quantum_info import Statevector

from .gates import Gate, validate_num_qubits
from .initial_states import preparation_gates
from .classification_policy import DEFAULT_POLICY


TARGET_CLASSES = {2: ('SEPARABLE', 'ENTANGLED'), 3: (
    'FULLY_SEPARABLE', 'BISEPARABLE_Q0', 'BISEPARABLE_Q1', 'BISEPARABLE_Q2', 'W', 'GHZ')}
FAMILIES = {'SEPARABLE': ('product',), 'ENTANGLED': ('schmidt_pair',),
            'FULLY_SEPARABLE': ('product',), 'BISEPARABLE_Q0': ('schmidt_pair',),
            'BISEPARABLE_Q1': ('schmidt_pair',), 'BISEPARABLE_Q2': ('schmidt_pair',),
            'GHZ': ('generalized_ghz',), 'W': ('single_excitation_w', 'vacuum_w')}


def finite_real(value, name: str) -> float:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError(f'{name} must be finite and real')
    return float(value)


def validate_margin(margin: float) -> float:
    margin = finite_real(margin, 'boundary_margin')
    if not 1e-3 <= margin <= .2:
        raise ValueError('boundary_margin must lie in [1e-3, 0.2]')
    return margin


def validate_permutation(permutation, n: int) -> tuple[int, ...]:
    validate_num_qubits(n)
    values = tuple(permutation)
    if len(values) != n or any(isinstance(q, (bool, np.bool_)) or not isinstance(q, (int, np.integer)) for q in values):
        raise ValueError('Permutation must contain integer physical qubit indices')
    if sorted(values) != list(range(n)):
        raise ValueError('Invalid permutation')
    return tuple(int(q) for q in values)


def inverse_initialization(labels) -> tuple[Gate, ...]:
    """Explicitly undo the actual preparation, with no log cancellation."""
    return tuple(Gate(op.name, -op.angle, op.target, op.num_qubits)
                 for op in reversed(preparation_gates(labels)))


def cnot_rotations(n: int, control: int, target: int) -> tuple[Gate, ...]:
    """CRX(pi), then control RZ(pi/2) = exp(-i*pi/4) CX."""
    return (Gate('CRX', np.pi, target, n, control), Gate('RZ', np.pi/2, control, n))


def validate_w_parameters(amplitudes, family: str, boundary_margin: float) -> tuple[float, ...]:
    margin = validate_margin(boundary_margin)
    values = tuple(finite_real(x, 'W amplitude') for x in amplitudes)
    if len(values) != 4 or any(x < 0 for x in values):
        raise ValueError('W amplitudes must be four nonnegative real values (a,b,c,d)')
    a, b, c, d = values
    if family not in FAMILIES['W']:
        raise ValueError('Unknown W family')
    if (family == 'single_excitation_w' and a != 0) or (family == 'vacuum_w' and a < margin):
        raise ValueError('Vacuum amplitude incompatible with W family')
    if min(b, c, d) < margin:
        raise ValueError('Excitation amplitudes violate boundary margin')
    if abs(sum(x*x for x in values)-1) > DEFAULT_POLICY.normalization_tolerance:
        raise ValueError('W amplitudes must be normalized')
    return values


def w_preparation_stages(amplitudes, permutation=(0,1,2), *, family='single_excitation_w',
                         boundary_margin=.03) -> tuple[tuple[Gate, ...], ...]:
    """Five stages: 000/001 -> 000/001/011 -> 000/001/010 ->
    000/001/010/110 -> 000/001/010/100, in role-qubit notation.
    Each CNOT-equivalent contributes only a global exp(-i*pi/4).
    """
    a,b,c,d = validate_w_parameters(amplitudes,family,boundary_margin)
    q0,q1,q2 = validate_permutation(permutation,3)
    theta = 2*np.arctan2(np.sqrt(b*b+c*c+d*d),a)
    alpha = 2*np.arctan2(np.hypot(c,d),b)
    beta = 2*np.arctan2(d,c)
    return ((Gate('RY',theta,q0,3),), (Gate('CRY',alpha,q1,3,q0),),
            cnot_rotations(3,q1,q0), (Gate('CRY',beta,q2,3,q1),),
            cnot_rotations(3,q2,q1))


def w_core_gates(amplitudes, permutation=(0,1,2), **kwargs) -> tuple[Gate, ...]:
    return tuple(op for stage in w_preparation_stages(amplitudes,permutation,**kwargs) for op in stage)


def phase_gates(phases, permutation) -> tuple[Gate, ...]:
    permutation = validate_permutation(permutation,len(permutation))
    phases = tuple(finite_real(p,'phase') for p in phases)
    if len(phases) != len(permutation):
        raise ValueError('One phase required per role qubit')
    return tuple(Gate('RZ',phase,q,len(permutation)) for phase,q in zip(phases,permutation,strict=True))


def w_analytical_state(amplitudes, phases=(0.,0.,0.), permutation=(0,1,2), *,
                        family='single_excitation_w', boundary_margin=.03) -> np.ndarray:
    a,b,c,d = validate_w_parameters(amplitudes,family,boundary_margin)
    permutation = validate_permutation(permutation,3)
    phase_gates(phases,permutation)  # validation only
    vector = np.zeros(8,complex)
    vector[0] = a
    for amplitude,phase,q in zip((b,c,d),phases,permutation,strict=True):
        vector[1<<q] = amplitude*np.exp(1j*phase)
    return vector


def schmidt_core_gates(n: int, theta: float, phi: float, permutation, *, ghz=False) -> tuple[Gate, ...]:
    permutation = validate_permutation(permutation,n)
    theta,phi = finite_real(theta,'theta'),finite_real(phi,'phi')
    if not 0 < theta < np.pi/2 or (ghz and n != 3):
        raise ValueError('Invalid Schmidt/GHZ core parameters')
    q0,q1 = permutation[:2]
    ops = [Gate('RY',2*theta,q0,n),Gate('CRY',np.pi,q1,n,q0)]
    if ghz:
        ops.append(Gate('CRY',np.pi,permutation[2],n,q0))
    ops.append(Gate('RZ',phi,q0,n))
    return tuple(ops)


def phase_aligned_residual(actual, expected) -> float:
    """Numerical model cross-check only, never a substitute for exact replay."""
    overlap = np.vdot(expected,actual)
    if abs(overlap) == 0:
        return float(np.linalg.norm(actual-expected))
    return float(np.linalg.norm(actual-expected*overlap/abs(overlap)))
