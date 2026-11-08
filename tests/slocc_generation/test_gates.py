import json
from itertools import permutations
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector
from xpookynet_slocc import Gate, circuit_from_gates, operation_log, prepare_pauli_product
from xpookynet_slocc.numerics import ATOL, RTOL

PAULIS = {"X": np.array([[0, 1], [1, 0]]), "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.diag([1, -1])}


def analytic_matrix(gate):
    """Independent basis-bit construction, not Qiskit gate dispatch."""
    rotation = np.cos(gate.angle / 2) * np.eye(2) - 1j * np.sin(gate.angle / 2) * PAULIS[gate.name[-1]]
    matrix = np.zeros((2**gate.num_qubits,) * 2, dtype=np.complex128)
    for column in range(len(matrix)):
        if gate.control is not None and not (column >> gate.control) & 1:
            matrix[column, column] = 1
        else:
            bit = (column >> gate.target) & 1
            for output in (0, 1):
                row = (column & ~(1 << gate.target)) | (output << gate.target)
                matrix[row, column] = rotation[output, bit]
    return matrix


CASES = [(n, name, t, c) for n in (2, 3) for name in ("RX", "RY", "RZ", "CRX", "CRY", "CRZ")
         for c, t in (list(permutations(range(n), 2)) if name.startswith("C") else [(None, q) for q in range(n)])]


@pytest.mark.parametrize("n,name,target,control", CASES)
@pytest.mark.parametrize("angle", [0.0, np.pi / 2, -np.pi, 2 * np.pi, 0.731])
def test_matrices(n, name, target, control, angle):
    gate = Gate(name, angle, target, n, control)
    np.testing.assert_allclose(Operator(circuit_from_gates(n, [gate])).data, analytic_matrix(gate), atol=ATOL, rtol=RTOL)


@pytest.mark.parametrize("kwargs", [
    {"name": "H"}, {"name": "CX"}, {"name": "rx"}, {"angle": float("nan")},
    {"angle": float("inf")}, {"angle": 1j}, {"angle": True}, {"angle": "1"},
    {"target": -1}, {"target": 2}, {"target": 0.5}, {"target": True},
    {"num_qubits": 1}, {"num_qubits": 4}, {"num_qubits": 2.0}, {"num_qubits": True},
    {"control": 1}, {"name": "CRY"}, {"name": "CRY", "control": 0},
    {"name": "CRX", "control": 3}, {"name": "CRZ", "control": False}])
def test_invalid_gate(kwargs):
    values = dict(name="RX", angle=0.1, target=0, num_qubits=2)
    values.update(kwargs)
    with pytest.raises(ValueError):
        Gate(**values)


def test_log_roundtrip_and_order():
    gates = [Gate("RX", np.float64(0.7), np.int64(0), np.int64(2)), Gate("CRZ", 7.3, 1, 2, 0)]
    records = json.loads(json.dumps(operation_log(gates), allow_nan=False))
    assert [Gate(**record) for record in records] == gates
    expected = analytic_matrix(gates[1]) @ analytic_matrix(gates[0])
    np.testing.assert_allclose(Operator(circuit_from_gates(2, gates)).data, expected, atol=ATOL, rtol=RTOL)
    with pytest.raises(ValueError):
        circuit_from_gates(3, gates)


@pytest.mark.parametrize("n", [2, 3])
def test_complex_random_sequence(n):
    rng = np.random.default_rng(20261106)
    circuit = prepare_pauli_product(["Y+", "X-"] if n == 2 else ["Y-", "X+", "Z-"])
    expected = Statevector.from_instruction(circuit).data
    gates = []
    for _ in range(40):
        _, name, target, control = CASES[int(rng.choice([i for i, case in enumerate(CASES) if case[0] == n]))]
        gate = Gate(name, rng.uniform(-4*np.pi, 4*np.pi), target, n, control)
        gates.append(gate)
        expected = analytic_matrix(gate) @ expected
    circuit.compose(circuit_from_gates(n, gates), inplace=True)
    np.testing.assert_allclose(Statevector.from_instruction(circuit).data, expected, atol=ATOL, rtol=RTOL)


def test_controlled_phase_and_cnot_reference():
    # CRX(pi) alone is NOT CX. RZ(pi/2) on control repairs the relative phase.
    gates = [Gate("CRX", np.pi, 1, 2, 0), Gate("RZ", np.pi / 2, 0, 2)]
    reference = QuantumCircuit(2)
    reference.cx(0, 1)
    actual = Operator(circuit_from_gates(2, gates)).data
    np.testing.assert_allclose(actual, np.exp(-1j*np.pi/4) * Operator(reference).data, atol=ATOL, rtol=RTOL)
    assert not Operator(circuit_from_gates(2, gates[:1])).equiv(Operator(reference))
    assert not Operator(circuit_from_gates(2, [Gate("CRX", 2*np.pi, 1, 2, 0)])).equiv(Operator(np.eye(4)))
