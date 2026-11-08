"""Complete ideal Pauli references, using cached Qiskit operators.

Canonical labels use Cartesian product I,X,Y,Z, with identity removed.
The rightmost character acts on q0. No shots, circuits or density matrices
are constructed for calculating observables.
"""
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from itertools import product
from typing import Any

import numpy as np
from numpy.typing import NDArray
from qiskit.quantum_info import Pauli, Statevector

from .classification_policy import DEFAULT_POLICY, EPS
from .gates import validate_num_qubits

ORDERING_VERSION = "pauli_IXYZ_lexicographic_no_identity_v1"
IMAGINARY_TOLERANCE = 128 * EPS
RANGE_TOLERANCE = DEFAULT_POLICY.normalization_tolerance + 128 * EPS


@dataclass(frozen=True)
class PauliSpecification:
    n_qubits: int
    labels: tuple[str, ...] = field(init=False)
    ordering_version: str = field(default=ORDERING_VERSION, init=False)

    def __post_init__(self) -> None:
        validate_num_qubits(self.n_qubits)
        object.__setattr__(self, "n_qubits", int(self.n_qubits))
        object.__setattr__(self, "labels", tuple("".join(chars) for chars in
            product("IXYZ", repeat=self.n_qubits) if any(c != "I" for c in chars)))

    def to_record(self) -> dict[str, Any]:
        return {"n_qubits": self.n_qubits, "labels": list(self.labels),
                "ordering_version": self.ordering_version}


@lru_cache(maxsize=2)
def _specification(n_qubits: int) -> PauliSpecification:
    return PauliSpecification(n_qubits)


def pauli_specification(n_qubits: int) -> PauliSpecification:
    validate_num_qubits(n_qubits)
    return _specification(int(n_qubits))


def pauli_labels(n_qubits: int) -> tuple[str, ...]:
    return pauli_specification(n_qubits).labels


@lru_cache(maxsize=2)
def _operators(n_qubits: int) -> tuple[Pauli, ...]:
    return tuple(Pauli(label) for label in pauli_labels(n_qubits))


def squared_sum_tolerance(n_qubits: int) -> float:
    """Norm drift budget plus 256 eps per observable accumulated roundoff.

    For norm_squared=r, the unnormalized pure-vector sum is (d-1)*r**2.
    Accepted drift |r-1|<=t contributes at most (d-1)*(2*t+t*t).
    """
    validate_num_qubits(n_qubits)
    t = DEFAULT_POLICY.normalization_tolerance
    return (2**n_qubits-1)*(2*t+t*t) + 256*(4**n_qubits-1)*EPS


@dataclass
class PauliReferenceResult:
    n_qubits: int | None = None
    ordered_pauli_labels: tuple[str, ...] = ()
    ordering_version: str = ORDERING_VERSION
    expectations: NDArray[np.float64] | None = None
    maximum_imaginary_residual: float | None = None
    minimum_expectation: float | None = None
    maximum_expectation: float | None = None
    squared_expectation_sum: float | None = None
    validation_status: str = "REJECTED_INVALID"
    rejection_reason: str | None = None
    validation_diagnostics: dict[str, Any] = field(default_factory=dict)
    reference_version: str = "qiskit_pauli_reference_v1"

    def to_record(self) -> dict[str, Any]:
        result = asdict(self)
        result["ordered_pauli_labels"] = list(self.ordered_pauli_labels)
        result["expectations"] = None if self.expectations is None else self.expectations.tolist()
        return result


def compute_pauli_expectations(statevector, n_qubits: int | None = None,
                               validate: bool = True) -> PauliReferenceResult:
    """Return validated float64 ideal references or a structured failure.

    Input and per-observable checks are mandatory. validate=False skips only
    the whole-vector identity check and returns NOT_VALIDATED, never VALIDATED.
    No input normalization or output clipping is performed.
    """
    return _compute_validated(statevector, n_qubits, validate)


def _compute_validated(statevector, n_qubits=None, validate=True, *, evaluator=None,
                       reference_version="qiskit_pauli_reference_v1") -> PauliReferenceResult:
    """Shared validation policy; evaluator changes only Pauli arithmetic."""
    result = PauliReferenceResult(reference_version=reference_version)

    def reject(reason: str) -> PauliReferenceResult:
        result.rejection_reason = reason
        return result

    if not isinstance(validate, bool):
        return reject("INVALID_VALIDATION_FLAG")
    if n_qubits is not None:
        try:
            validate_num_qubits(n_qubits)
        except ValueError:
            return reject("INVALID_QUBIT_COUNT")
    if not isinstance(statevector, (np.ndarray, Statevector)):
        return reject("INVALID_INPUT_TYPE")
    raw = statevector.data if isinstance(statevector, Statevector) else statevector
    if raw.shape not in ((4,), (8,)):
        return reject("INVALID_DIMENSION")
    inferred = 2 if raw.size == 4 else 3
    if n_qubits is not None and n_qubits != inferred:
        return reject("QUBIT_COUNT_MISMATCH")
    result.n_qubits = inferred
    result.ordered_pauli_labels = pauli_labels(inferred)
    if raw.dtype.kind not in "fciub":
        return reject("INVALID_AMPLITUDE_TYPE")
    with np.errstate(over="ignore", invalid="ignore"):
        data = np.asarray(raw, dtype=np.complex128)
        norm = float(np.vdot(data, data).real)
    if not np.isfinite(data).all():
        return reject("NONFINITE_AMPLITUDE")
    if not np.isfinite(norm) or norm == 0:
        return reject("INVALID_NORM")
    result.validation_diagnostics = {
        "norm_squared": norm, "normalization_action": "NONE", "clipping_action": "NONE",
        "normalization_tolerance": DEFAULT_POLICY.normalization_tolerance,
        "imaginary_tolerance": IMAGINARY_TOLERANCE, "range_tolerance": RANGE_TOLERANCE,
        "squared_sum_tolerance": squared_sum_tolerance(inferred),
        "whole_vector_check_performed": validate,
    }
    if abs(norm-1) > DEFAULT_POLICY.normalization_tolerance:
        return reject("INVALID_NORM")
    # Reuse the supplied Statevector when it has standard qubit subsystem dims.
    state = statevector if isinstance(statevector, Statevector) and statevector.dims() == (2,)*inferred else Statevector(data)
    values = (np.asarray([state.expectation_value(op) for op in _operators(inferred)], dtype=np.complex128)
              if evaluator is None else np.asarray(evaluator(data, inferred), dtype=np.complex128))
    if not np.isfinite(values).all():
        return reject("NONFINITE_EXPECTATION")
    result.maximum_imaginary_residual = float(np.max(np.abs(values.imag)))
    if result.maximum_imaginary_residual > IMAGINARY_TOLERANCE:
        return reject("NONREAL_EXPECTATION")
    real = values.real.astype(np.float64, copy=True)
    result.minimum_expectation = float(real.min())
    result.maximum_expectation = float(real.max())
    if np.max(np.abs(real)) > 1 + RANGE_TOLERANCE:
        return reject("EXPECTATION_OUT_OF_RANGE")
    squared = float(np.dot(real, real))
    result.squared_expectation_sum = squared
    expected = 2**inferred - 1
    residual = abs(squared-expected)
    result.validation_diagnostics.update(expected_squared_sum=expected,
        squared_sum_residual=residual,
        squared_sum_margin=squared_sum_tolerance(inferred)-residual)
    if validate and residual > squared_sum_tolerance(inferred):
        return reject("PURE_STATE_SUM_MISMATCH")
    real.setflags(write=False)
    result.expectations = real
    result.validation_status = "VALIDATED" if validate else "NOT_VALIDATED"
    return result
