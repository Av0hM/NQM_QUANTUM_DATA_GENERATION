"""Strict logical gates. R_P(t)=exp(-i*t*P/2); angles are radians.

Qubit q has statevector bit weight 2**q. Controlled qargs are (control,
target), active on control=1. Sequence order is application order (the
first matrix is rightmost in the matrix product). No transpilation occurs.
"""
from dataclasses import asdict, dataclass
from numbers import Integral, Real
from typing import Iterable, TypedDict
import math

from qiskit import QuantumCircuit

ALLOWED_GATES = frozenset({"RX", "RY", "RZ", "CRX", "CRY", "CRZ"})


def validate_num_qubits(num_qubits: int) -> None:
    if isinstance(num_qubits, bool) or not isinstance(num_qubits, Integral) or num_qubits not in (2, 3):
        raise ValueError("num_qubits must be the integer 2 or 3")


class OperationRecord(TypedDict):
    name: str
    angle: float
    target: int
    num_qubits: int
    control: int | None


@dataclass(frozen=True)
class Gate:
    """Validated immutable operation; uppercase names, finite real angles.

    Angles are never reduced modulo 2*pi: a controlled rotation's 2*pi
    shift changes a relative phase and cannot be discarded.
    """
    name: str
    angle: float
    target: int
    num_qubits: int
    control: int | None = None

    def __post_init__(self) -> None:
        validate_num_qubits(self.num_qubits)
        if not isinstance(self.name, str) or self.name not in ALLOWED_GATES:
            raise ValueError(f"Unsupported gate: {self.name!r}")
        if isinstance(self.angle, bool) or not isinstance(self.angle, Real) or not math.isfinite(self.angle):
            raise ValueError("angle must be finite and real, in radians")
        for label, value in (("target", self.target), ("control", self.control)):
            if label == "control" and value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, Integral) or not 0 <= value < self.num_qubits:
                raise ValueError(f"Invalid {label}: {value!r}")
        if self.name.startswith("C"):
            if self.control is None or self.control == self.target:
                raise ValueError("Controlled gates require a distinct control and target")
        elif self.control is not None:
            raise ValueError("Local rotations must not have a control")
        object.__setattr__(self, "angle", float(self.angle))
        object.__setattr__(self, "target", int(self.target))
        object.__setattr__(self, "num_qubits", int(self.num_qubits))
        if self.control is not None:
            object.__setattr__(self, "control", int(self.control))

    def to_record(self) -> OperationRecord:
        return OperationRecord(**asdict(self))


def operation_log(gates: Iterable[Gate]) -> list[OperationRecord]:
    """JSON-compatible ordered records, including unmodified angles."""
    return [gate.to_record() for gate in gates]


def circuit_from_gates(num_qubits: int, gates: Iterable[Gate]) -> QuantumCircuit:
    """Build a fresh circuit from |0...0>, retaining every logical operation."""
    validate_num_qubits(num_qubits)
    circuit = QuantumCircuit(int(num_qubits))
    for gate in gates:
        if gate.num_qubits != num_qubits:
            raise ValueError("Gate and circuit qubit counts differ")
        method = getattr(circuit, gate.name.lower())
        if gate.control is None:
            method(gate.angle, gate.target)
        else:
            method(gate.angle, gate.control, gate.target)
    return circuit
