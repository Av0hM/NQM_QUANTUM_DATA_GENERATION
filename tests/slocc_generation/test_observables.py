from dataclasses import FrozenInstanceError, replace
from itertools import product
import json

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, DensityMatrix

from xpookynet_slocc.observables import (compute_pauli_expectations, pauli_labels,
    pauli_specification, squared_sum_tolerance, ORDERING_VERSION)
from xpookynet_slocc.observable_enrichment import enrich_sample_with_observables
from xpookynet_slocc.random_generator import generate_sample, SamplingConfig
from xpookynet_slocc.slocc_classifier import classify_generated_sample, classify_pure_state

MATRICES = {'I': np.eye(2), 'X': np.array([[0,1],[1,0]]),
            'Y': np.array([[0,-1j],[1j,0]]), 'Z': np.diag([1,-1])}


def reference_vector(n, entries):
    a = np.zeros(2**n, complex)
    for index, value in entries.items():
        a[index] = value
    return a / np.linalg.norm(a)


def observed(a):
    result = compute_pauli_expectations(a)
    assert result.validation_status == 'VALIDATED', result
    return dict(zip(result.ordered_pauli_labels, result.expectations, strict=True))


@pytest.mark.parametrize('n,count', [(2,15), (3,63)])
def test_specification(n,count):
    spec = pauli_specification(n)
    assert spec is pauli_specification(n)
    assert spec.ordering_version == ORDERING_VERSION
    assert len(spec.labels) == len(set(spec.labels)) == count
    assert 'I'*n not in spec.labels
    assert spec.labels == tuple(''.join(s) for s in product('IXYZ',repeat=n))[1:]
    assert all(set(label) <= set('IXYZ') for label in spec.labels)
    assert spec.labels == pauli_labels(n)
    if n == 2:
        assert spec.labels == ('IX','IY','IZ','XI','XX','XY','XZ','YI','YX','YY','YZ','ZI','ZX','ZY','ZZ')
    with pytest.raises(FrozenInstanceError):
        spec.n_qubits = 4
    json.dumps(spec.to_record(), allow_nan=False)


@pytest.mark.parametrize('n', [0,1,4,-1,2.0,True])
def test_invalid_spec(n):
    with pytest.raises(ValueError):
        pauli_specification(n)


def test_zero_and_bell_complete_vectors():
    zero = observed(reference_vector(2,{0:1}))
    bell = observed(reference_vector(2,{0:1,3:1}))
    for label in zero:
        assert zero[label] == pytest.approx(1 if label in ('ZI','IZ','ZZ') else 0, abs=1e-12)
        assert bell[label] == pytest.approx({'XX':1,'YY':-1,'ZZ':1}.get(label,0), abs=1e-12)


@pytest.mark.parametrize('theta', [0, .13, .41, np.pi/4, .91, np.pi/2, -0.63])
def test_generalized_bell(theta):
    result = observed(np.array([np.cos(theta),0,0,np.sin(theta)],complex))
    expected = {'XX':np.sin(2*theta),'YY':-np.sin(2*theta),'ZZ':1,
                'ZI':np.cos(2*theta),'IZ':np.cos(2*theta)}
    for label in result:
        assert result[label] == pytest.approx(expected.get(label,0), abs=1e-12)


def test_zero3_ghz_w():
    z = observed(reference_vector(3,{0:1}))
    ghz = observed(reference_vector(3,{0:1,7:1}))
    w = observed(reference_vector(3,{1:1,2:1,4:1}))
    for label in z:
        assert z[label] == pytest.approx(1 if set(label) <= {'I','Z'} else 0,abs=1e-12)
        assert ghz[label] == pytest.approx({'XXX':1,'XYY':-1,'YXY':-1,'YYX':-1,
            'ZZI':1,'ZIZ':1,'IZZ':1}.get(label,0),abs=1e-12)
    for label in ('ZII','IZI','IIZ'):
        assert w[label] == pytest.approx(1/3,abs=1e-12)
    for label in ('XXI','YYI'):
        assert w[label] == pytest.approx(2/3,abs=1e-12)


@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('q',[0,1])
def test_rightmost_q0_and_complex_rx_rz(n,q):
    theta, phi = .731, -.413
    qc = QuantumCircuit(n)
    qc.rx(theta,q)
    qc.rz(phi,q)
    actual = observed(Statevector.from_instruction(qc))
    # Bloch vector after RX then RZ: (sin(theta)sin(phi), -sin(theta)cos(phi), cos(theta)).
    for axis, value in zip('XYZ',(np.sin(theta)*np.sin(phi),-np.sin(theta)*np.cos(phi),np.cos(theta))):
        label = list('I'*n)
        label[n-1-q] = axis
        assert actual[''.join(label)] == pytest.approx(value,abs=1e-12)
    bits = np.zeros(2**n,complex)
    bits[1<<q] = 1
    values = observed(bits)
    for measured in range(n):
        label = list('I'*n)
        label[n-1-measured] = 'Z'
        assert values[''.join(label)] == (-1 if measured == q else 1)


@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('seed',range(16))
def test_independent_tensor_reference(n,seed):
    rng = np.random.default_rng(seed)
    a = rng.normal(size=2**n) + 1j*rng.normal(size=2**n)
    a /= np.linalg.norm(a)
    result = compute_pauli_expectations(a)
    assert result.validation_status == 'VALIDATED'
    expected = []
    for label in result.ordered_pauli_labels:
        operator = np.array([[1]],complex)
        for axis in label:
            operator = np.kron(operator,MATRICES[axis])
        expected.append(np.vdot(a, operator @ a))
    np.testing.assert_allclose(result.expectations, expected, atol=1e-12, rtol=0)
    assert result.expectations.dtype == np.float64
    assert result.expectations.shape == (4**n-1,)
    assert result.squared_expectation_sum == pytest.approx(2**n-1,abs=1e-12)
    for phase in (0.0,.731,-2.2):
        phased = compute_pauli_expectations(a*np.exp(1j*phase))
        assert phased.ordered_pauli_labels == result.ordered_pauli_labels
        np.testing.assert_allclose(phased.expectations,result.expectations,atol=1e-12,rtol=0)
    np.testing.assert_array_equal(result.expectations,compute_pauli_expectations(a).expectations)
    assert json.loads(json.dumps(result.to_record(),allow_nan=False)) == result.to_record()


@pytest.mark.parametrize('a,reason',[
    (np.zeros(4),'INVALID_NORM'),(np.ones(4),'INVALID_NORM'),
    (np.array([1e308,0,0,0]),'INVALID_NORM'),
    (np.ones((4,1)),'INVALID_DIMENSION'),(np.eye(4)/4,'INVALID_DIMENSION'),
    (np.ones(16),'INVALID_DIMENSION'),(np.array([np.nan,0,0,0]),'NONFINITE_AMPLITUDE'),
    (np.array([np.inf,0,0,0]),'NONFINITE_AMPLITUDE'),
    (np.array(['a','b','c','d']),'INVALID_AMPLITUDE_TYPE'),
    ([1,0,0,0],'INVALID_INPUT_TYPE'),(DensityMatrix.from_label('00'),'INVALID_INPUT_TYPE')])
def test_invalid_input(a,reason):
    result = compute_pauli_expectations(a)
    assert result.rejection_reason == reason
    assert result.validation_status == 'REJECTED_INVALID'
    assert result.expectations is None
    json.dumps(result.to_record(),allow_nan=False)


def test_count_and_flags():
    a = reference_vector(2,{0:1})
    assert compute_pauli_expectations(a,3).rejection_reason == 'QUBIT_COUNT_MISMATCH'
    assert compute_pauli_expectations(a,2.0).rejection_reason == 'INVALID_QUBIT_COUNT'
    assert compute_pauli_expectations(a,validate=1).rejection_reason == 'INVALID_VALIDATION_FLAG'
    result = compute_pauli_expectations(a,validate=False)
    assert result.validation_status == 'NOT_VALIDATED'
    assert result.validation_diagnostics['whole_vector_check_performed'] is False
    assert compute_pauli_expectations(a*2,validate=False).rejection_reason == 'INVALID_NORM'


@pytest.mark.parametrize('value,reason',[(1j*.001,'NONREAL_EXPECTATION'),
    (1.2,'EXPECTATION_OUT_OF_RANGE'),(-1.2,'EXPECTATION_OUT_OF_RANGE'),
    (complex(np.nan,0),'NONFINITE_EXPECTATION'),(0,'PURE_STATE_SUM_MISMATCH')])
def test_reference_failure_paths(monkeypatch,value,reason):
    monkeypatch.setattr(Statevector,'expectation_value',lambda *args,**kwargs: value)
    result = compute_pauli_expectations(reference_vector(2,{0:1}))
    assert result.rejection_reason == reason
    assert result.expectations is None


@pytest.mark.parametrize('n',[2,3])
def test_permitted_norm_drift_is_recorded_not_clipped(n):
    a = np.zeros(2**n,complex)
    a[0] = np.sqrt(1+5e-13)
    before = a.copy()
    result = compute_pauli_expectations(a)
    assert result.validation_status == 'VALIDATED'
    assert result.maximum_expectation > 1
    assert result.validation_diagnostics['squared_sum_residual'] < squared_sum_tolerance(n)
    assert result.validation_diagnostics['normalization_action'] == 'NONE'
    np.testing.assert_array_equal(a,before)


@pytest.mark.parametrize('n,group',[(2,'G0'),(2,'G1'),(2,'G3'),(3,'G0'),(3,'G1'),(3,'G2'),(3,'G3')])
def test_generated_enrichment(n,group):
    sample = generate_sample(SamplingConfig(n,group,6,0 if group == 'G0' else 4),20261107,8)
    before = json.dumps(sample.record,sort_keys=True)
    circuit = sample.circuit.copy()
    state = sample.statevector.data.copy()
    classification = classify_generated_sample(sample)
    enriched = enrich_sample_with_observables(sample,classification)
    assert enriched.clean_dataset_eligible == (classification.validation_status == 'ACCEPTED')
    assert enriched.original_record['sample_id'] == sample.record['sample_id']
    assert enriched.classification == classification
    if enriched.clean_dataset_eligible:
        assert enriched.pauli_reference.validation_status == 'VALIDATED'
        assert len(enriched.pauli_reference.expectations) == 4**n-1
    assert json.dumps(sample.record,sort_keys=True) == before
    assert sample.circuit == circuit
    np.testing.assert_array_equal(sample.statevector.data,state)
    json.dumps(enriched.to_record(),allow_nan=False)
    enriched.original_record['initial_pauli_labels'][0] = 'CHANGED'
    assert json.dumps(sample.record,sort_keys=True) == before


def test_rejected_diagnostics_and_reference_failure():
    sample = generate_sample(SamplingConfig(2,'G0',0,0),1,0)
    rejected = classify_pure_state(sample.statevector)  # boundary lacks structural certificate
    assert rejected.validation_status == 'REJECTED_AMBIGUOUS'
    normal = enrich_sample_with_observables(sample,rejected)
    assert normal.pauli_reference is None
    diagnostic = enrich_sample_with_observables(sample,rejected,diagnostic_rejected=True)
    assert diagnostic.pauli_reference.validation_status == 'VALIDATED'
    assert not diagnostic.clean_dataset_eligible
    assert diagnostic.classification.verified_slocc_class is None
    assert diagnostic.classification.rejection_reason == rejected.rejection_reason
    accepted = classify_generated_sample(sample)
    with pytest.raises(ValueError):
        enrich_sample_with_observables(sample,replace(accepted,n_qubits=3))
    with pytest.raises(ValueError):
        enrich_sample_with_observables(sample,replace(rejected,verified_slocc_class='SEPARABLE'))
    sample.statevector = Statevector(sample.statevector.data*2)
    failed = enrich_sample_with_observables(sample,accepted)
    assert not failed.clean_dataset_eligible
    assert failed.processing_status == 'REFERENCE_REJECTED'
    assert failed.pauli_reference.rejection_reason == 'INVALID_NORM'


@pytest.mark.parametrize('n', [2, 3])
@pytest.mark.parametrize('seed', range(8))
def test_qiskit_bitmask_backend_consistency(n, seed):
    from xpookynet_slocc.fast_observables import compute_fast_pauli_expectations
    rng = np.random.default_rng(seed)
    a = rng.normal(size=2**n) + 1j*rng.normal(size=2**n)
    a /= np.linalg.norm(a)
    qiskit = compute_pauli_expectations(a)
    bitmask = compute_fast_pauli_expectations(a)
    assert qiskit.validation_status == bitmask.validation_status == 'VALIDATED'
    assert qiskit.ordered_pauli_labels == bitmask.ordered_pauli_labels
    np.testing.assert_allclose(qiskit.expectations, bitmask.expectations, atol=1e-12, rtol=0)
    assert qiskit.maximum_imaginary_residual == pytest.approx(bitmask.maximum_imaginary_residual, abs=1e-12)
    assert qiskit.squared_expectation_sum == pytest.approx(bitmask.squared_expectation_sum, abs=1e-12)
    # Phase invariance holds on both backends.
    phased_q = compute_pauli_expectations(a*np.exp(1j*1.43))
    phased_b = compute_fast_pauli_expectations(a*np.exp(1j*1.43))
    np.testing.assert_allclose(phased_q.expectations, phased_b.expectations, atol=1e-12, rtol=0)
