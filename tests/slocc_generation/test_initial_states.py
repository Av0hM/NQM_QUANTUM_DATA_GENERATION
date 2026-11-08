from itertools import product
import numpy as np
import pytest
from qiskit.quantum_info import Pauli, Statevector
from xpookynet_slocc import PAULI_LABELS, pauli_eigenstate, prepare_pauli_product, preparation_gates, operation_log
from xpookynet_slocc.numerics import ATOL, RTOL


@pytest.mark.parametrize("label", PAULI_LABELS)
def test_eigenstate_and_preparation(label):
    expected = pauli_eigenstate(label)
    sign = 1 if label[1] == "+" else -1
    np.testing.assert_allclose(Pauli(label[0]).to_matrix() @ expected, sign * expected, atol=ATOL, rtol=RTOL)
    actual = Statevector.from_instruction(prepare_pauli_product([label, "Z+"])).data
    np.testing.assert_allclose(actual, np.kron([1, 0], expected), atol=ATOL, rtol=RTOL)


@pytest.mark.parametrize("labels", list(product(PAULI_LABELS, repeat=2)) + list(product(PAULI_LABELS, repeat=3)))
def test_all_products(labels):
    expected = np.array([1], dtype=np.complex128)
    for label in reversed(labels):
        expected = np.kron(expected, pauli_eigenstate(label))
    circuit = prepare_pauli_product(labels)
    np.testing.assert_allclose(Statevector.from_instruction(circuit).data, expected, atol=ATOL, rtol=RTOL)
    assert circuit.metadata["initial_pauli_labels"] == list(labels)
    assert circuit.metadata["preparation_operations"] == operation_log(preparation_gates(labels))
    assert set(circuit.count_ops()) <= {"rx", "ry", "rz"}
    assert circuit == prepare_pauli_product(labels)


@pytest.mark.parametrize("labels", [[], ["Z+"], ["Z+"] * 4, ["H", "Z+"], [None, "Z+"]])
def test_invalid_products(labels):
    with pytest.raises(ValueError):
        prepare_pauli_product(labels)
