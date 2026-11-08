"""Pauli eigenvectors and rotation-only product preparation.

Labels are q0 first; tensor products and displayed kets are q(n-1) first.
All preparations below equal the declared vector, including its phase.
Z+ uses the empty operation sequence, i.e. the simulator's |0> input.
"""
from collections.abc import Sequence
import numpy as np
from numpy.typing import NDArray
from qiskit import QuantumCircuit

from .gates import Gate, circuit_from_gates, operation_log, validate_num_qubits

PAULI_LABELS = ("Z+", "Z-", "X+", "X-", "Y+", "Y-")
_PREPARATION = {
    "Z+": (), "Z-": (("RY", np.pi),),
    "X+": (("RY", np.pi / 2),), "X-": (("RY", -np.pi / 2),),
    "Y+": (("RX", -np.pi / 2),), "Y-": (("RX", np.pi / 2),),
}


def pauli_eigenstate(label: str) -> NDArray[np.complex128]:
    """Return a fresh normalized vector in the |0>, |1> basis."""
    vectors = {"Z+": [1, 0], "Z-": [0, 1], "X+": [1, 1],
               "X-": [1, -1], "Y+": [1, 1j], "Y-": [1, -1j]}
    if not isinstance(label, str) or label not in vectors:
        raise ValueError(f"Unknown Pauli label: {label!r}")
    vector = np.array(vectors[label], dtype=np.complex128)
    return vector if label.startswith("Z") else vector / np.sqrt(2.0)


def preparation_gates(labels: Sequence[str]) -> tuple[Gate, ...]:
    """Return the actual initialization operations without cancellation."""
    labels = tuple(labels)
    validate_num_qubits(len(labels))
    for label in labels:
        pauli_eigenstate(label)  # validate even labels requiring no gates
    return tuple(Gate(name, angle, q, len(labels))
                 for q, label in enumerate(labels) for name, angle in _PREPARATION[label])


def prepare_pauli_product(labels: Sequence[str]) -> QuantumCircuit:
    """Prepare a 2Q/3Q product, recording labels in physical-qubit order."""
    labels = tuple(labels)
    gates = preparation_gates(labels)
    circuit = circuit_from_gates(len(labels), gates)
    circuit.metadata = {"initial_pauli_labels": list(labels),
                        "preparation_operations": operation_log(gates),
                        "preparation_method": "pauli_rotations_v1"}
    return circuit
