from itertools import permutations
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector

from xpookynet_slocc.gates import circuit_from_gates
from xpookynet_slocc.targeted_templates import (cnot_rotations,w_preparation_stages,
    w_core_gates,w_analytical_state,phase_gates,phase_aligned_residual)


@pytest.mark.parametrize('n',[2,3])
def test_cnot_decomposition_all_directions(n):
    for control,target in permutations(range(n),2):
        reference = QuantumCircuit(n)
        reference.cx(control,target)
        actual = Operator(circuit_from_gates(n,cnot_rotations(n,control,target))).data
        np.testing.assert_allclose(actual,np.exp(-1j*np.pi/4)*Operator(reference).data,atol=1e-12,rtol=0)


@pytest.mark.parametrize('raw',[(0,1,1,1),(0,1,2,3),(2,1,2,3),(1,3,2,1)])
def test_w_each_stage(raw):
    amplitudes = np.asarray(raw,dtype=float)/np.linalg.norm(raw)
    a,b,c,d = amplitudes
    family = 'single_excitation_w' if a == 0 else 'vacuum_w'
    t,r = np.sqrt(b*b+c*c+d*d),np.hypot(c,d)
    analytical = [{0:a,1:t},{0:a,1:b,3:r},{0:a,1:b,2:r},
                  {0:a,1:b,2:c,6:d},{0:a,1:b,2:c,4:d}]
    circuit = QuantumCircuit(3)
    for stage,entries in zip(w_preparation_stages(amplitudes,family=family),analytical,strict=True):
        circuit.compose(circuit_from_gates(3,stage),inplace=True)
        expected = np.zeros(8,complex)
        for index,value in entries.items():
            expected[index] = value
        assert phase_aligned_residual(Statevector.from_instruction(circuit).data,expected) < 1e-12


@pytest.mark.parametrize('permutation',list(permutations(range(3))))
@pytest.mark.parametrize('raw',[(0,1,1,1),(0,1,2,3),(2,1,2,3)])
def test_complex_w_permutations(permutation,raw):
    amplitudes = np.asarray(raw,dtype=float)/np.linalg.norm(raw)
    family = 'single_excitation_w' if amplitudes[0] == 0 else 'vacuum_w'
    phases = (.31,-.72,2.13)
    ops = w_core_gates(amplitudes,permutation,family=family)+phase_gates(phases,permutation)
    actual = Statevector.from_instruction(circuit_from_gates(3,ops)).data
    # Independent direct indexing (not the production analytical helper).
    expected = np.zeros(8,complex)
    expected[0] = amplitudes[0]
    for amplitude,phase,q in zip(amplitudes[1:],phases,permutation,strict=True):
        expected[1<<q] = amplitude*np.exp(1j*phase)
    np.testing.assert_allclose(actual,(-1j)*np.exp(-.5j*sum(phases))*expected,atol=1e-12,rtol=0)
    np.testing.assert_allclose(w_analytical_state(amplitudes,phases,permutation,family=family),expected,atol=1e-12,rtol=0)
