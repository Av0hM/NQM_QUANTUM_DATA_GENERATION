"""Replay-bound evidence, never a claimed target class.

Exact-reference certificates concern the ideal local-unitary orbit of the
specified binary-rational amplitudes. Replay equality binds that model to the
floating representation; approximate matching is intentionally forbidden.
"""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
import math

import numpy as np
from qiskit.quantum_info import Statevector

from .gates import Gate, circuit_from_gates, operation_log
from .slocc_invariants import coefficient_matrix, hyperdeterminant


@dataclass(frozen=True)
class _Q:
    r: Fraction
    i: Fraction = Fraction(0)

    def __add__(self, other):
        return _Q(self.r + other.r, self.i + other.i)

    def __sub__(self, other):
        return _Q(self.r - other.r, self.i - other.i)

    def __mul__(self, other):
        if isinstance(other, int):
            other = _Q(Fraction(other))
        return _Q(self.r*other.r - self.i*other.i, self.r*other.i + self.i*other.r)

    __rmul__ = __mul__

    def __pow__(self, power):
        if power != 2:
            raise ValueError("Only squares needed")
        return self * self


def _exact(value: complex) -> _Q:
    return _Q(Fraction(float(value.real)), Fraction(float(value.imag)))


@dataclass(frozen=True)
class ReferenceCertificate:
    """Exact reference amplitudes, followed only by logged local rotations."""
    base_amplitudes: tuple[complex, ...]
    local_operations: tuple[Gate, ...] = ()
    global_phase: float = 0.0
    origin: str = "explicit analytical reference"

    def replay(self) -> Statevector:
        a = np.asarray(self.base_amplitudes, dtype=np.complex128)
        if a.shape not in ((4,), (8,)) or not np.isfinite(a).all():
            raise ValueError("Invalid reference amplitudes")
        n = 2 if len(a) == 4 else 3
        if any(op.control is not None for op in self.local_operations):
            raise ValueError("Reference orbit supports only local rotations")
        state = Statevector(a).evolve(circuit_from_gates(n, self.local_operations))
        return Statevector(state.data * np.exp(1j * self.global_phase))


@dataclass(frozen=True)
class CircuitCertificate:
    """Product |0...0> input and full strict-gate log; cuts proven by no crossing."""
    n_qubits: int
    operations: tuple[Gate, ...]
    origin: str = "full logical circuit replay"
    global_phase: float = 0.0

    def replay(self) -> Statevector:
        state = Statevector.from_instruction(circuit_from_gates(self.n_qubits, self.operations))
        return Statevector(state.data * np.exp(1j * self.global_phase))


def validate_certificate(certificate, a, policy):
    """Return audit data and exact zero-cut/tangle evidence, or raise ValueError."""
    from .w_certificate import WFamilyCertificate, validate_w_certificate
    if isinstance(certificate, WFamilyCertificate):
        return validate_w_certificate(certificate, a, policy)
    if not isinstance(certificate, (ReferenceCertificate, CircuitCertificate)):
        raise ValueError("Unknown certificate type; class/family strings are not certificates")
    if not isinstance(certificate.origin, str) or not certificate.origin.strip() or not math.isfinite(certificate.global_phase):
        raise ValueError("Certificate needs origin and finite phase")
    replay = certificate.replay().data
    if not np.array_equal(a, replay):
        raise ValueError("Certificate replay does not exactly match supplied amplitudes")
    n = 2 if a.size == 4 else 3
    if isinstance(certificate, ReferenceCertificate):
        base = np.asarray(certificate.base_amplitudes, dtype=np.complex128)
        if abs(float(np.vdot(base, base).real) - 1) > policy.normalization_tolerance:
            raise ValueError("Reference is not normalized")
        zero_cuts = []
        for q in range(n):
            matrix = coefficient_matrix(base, q)
            zero_cuts.append(all(_exact(matrix[0, j])*_exact(matrix[1, k]) ==
                                 _exact(matrix[0, k])*_exact(matrix[1, j])
                                 for j, k in combinations(range(matrix.shape[1]), 2)))
        zero_tangle = n == 3 and hyperdeterminant([_exact(x) for x in base]) == _Q(Fraction(0))
        witness = {"base_binary64_hex": [[float(x.real).hex(), float(x.imag).hex()] for x in base],
                   "local_operations": operation_log(certificate.local_operations)}
        kind = "EXACT_REFERENCE_LOCAL_ORBIT"
    else:
        touched = {q for op in certificate.operations if op.control is not None
                   for q in (op.control, op.target)}
        zero_cuts = [q not in touched for q in range(n)]
        zero_tangle = n == 3 and any(zero_cuts)
        witness = {"n_qubits": certificate.n_qubits, "operations": operation_log(certificate.operations)}
        kind = "DISCONNECTED_CIRCUIT"
    audit = {"type": kind, "status": "VALIDATED", "origin": certificate.origin,
             "global_phase": certificate.global_phase, "replay_match": "EXACT",
             "zero_cuts_q0_first": zero_cuts, "zero_hyperdeterminant": bool(zero_tangle),
             "witness": witness}
    audit["witness_sha256"] = sha256(json.dumps(audit, sort_keys=True).encode()).hexdigest()
    return audit, zero_cuts, bool(zero_tangle)
