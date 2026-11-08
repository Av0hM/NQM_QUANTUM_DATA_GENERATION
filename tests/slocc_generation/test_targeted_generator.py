from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from itertools import permutations, product
import json
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from xpookynet_slocc.gates import ALLOWED_GATES, Gate, circuit_from_gates
from xpookynet_slocc.initial_states import PAULI_LABELS, preparation_gates
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig, generate_targeted_sample, generate_targeted_samples
from xpookynet_slocc.targeted_templates import (TARGET_CLASSES,inverse_initialization,
    phase_aligned_residual,schmidt_core_gates,validate_w_parameters)
from xpookynet_slocc.w_certificate import WFamilyCertificate
from xpookynet_slocc.slocc_classifier import classify_pure_state
from xpookynet_slocc.observables import PauliReferenceResult
from xpookynet_slocc.random_generator import circuit_from_record

CONFIGS = [TargetedSamplingConfig(n,label) for n,labels in TARGET_CLASSES.items() for label in labels]
CONFIGS.append(TargetedSamplingConfig(3,'W','vacuum_w'))


@pytest.mark.parametrize('config',CONFIGS)
@pytest.mark.parametrize('index',[0,1,19,77,500])
def test_end_to_end(config,index):
    sample = generate_targeted_sample(config,20261107,index)
    assert sample.accepted, sample.record['attempt_history']
    assert sample.record['generator_engine'] == 'targeted'
    assert sample.record['target_class'] == sample.classification.verified_slocc_class == config.target_class
    assert sample.record['verified_slocc_class'] == config.target_class
    assert sample.classification.certificate['status'] == 'VALIDATED'
    assert sample.pauli_reference.validation_status == 'VALIDATED'
    assert len(sample.pauli_reference.expectations) == 4**config.n_qubits-1
    assert abs(sample.pauli_reference.squared_expectation_sum-(2**config.n_qubits-1)) < 1e-11
    record = json.loads(json.dumps(sample.record,allow_nan=False))
    assert record == sample.record
    np.testing.assert_array_equal(Statevector.from_instruction(circuit_from_record(record)).data,sample.statevector.data)
    assert set(sample.circuit.count_ops()) <= {name.lower() for name in ALLOWED_GATES}
    stages = sample.record['operation_stages']
    assert [op for stage in stages.values() for op in stage] == sample.record['ordered_gate_sequence']
    assert sample.record['attempt_counts']['attempted'] == 1
    assert sample.record['targeted_validation']['analytical_state_residual'] < 1e-12
    assert sample.record['targeted_validation']['invariant_residual'] < 1e-12
    assert all(op['control'] is None for op in stages['local_randomization'])
    if config.target_class.startswith('BISEPARABLE'):
        separated = int(config.target_class[-1])
        assert sample.classification.schmidt_rank_decisions == [1 if q==separated else 2 for q in range(3)]
        assert all(separated not in (op['control'],op['target']) for op in stages['targeted_preparation'] if op['control'] is not None)
    if config.target_class in ('SEPARABLE','FULLY_SEPARABLE'):
        assert sample.record['controlled_gate_count'] == 0
    if config.target_class == 'W':
        cert = WFamilyCertificate.from_record(json.loads(json.dumps(sample.certificate.to_record())))
        assert classify_pure_state(sample.statevector,certificate=cert).verified_slocc_class == 'W'
        assert classify_pure_state(sample.statevector).verified_slocc_class is None


@pytest.mark.parametrize('labels',list(product(PAULI_LABELS,repeat=2)))
def test_explicit_initial_adaptation(labels):
    prepared = preparation_gates(labels)
    inverse = inverse_initialization(labels)
    assert [op.angle for op in inverse] == [-op.angle for op in reversed(prepared)]
    state = Statevector.from_instruction(circuit_from_gates(2,prepared+inverse))
    np.testing.assert_allclose(state.data,[1,0,0,0],atol=1e-12,rtol=0)


@pytest.mark.parametrize('config',CONFIGS)
def test_reproduction_batches_workers(config):
    indices=[500,7,18]
    alone = generate_targeted_sample(config,7,500).record
    sequential = [s.record for s in generate_targeted_samples(config,7,indices)]
    assert alone == sequential[0]
    assert [s.record for s in generate_targeted_samples(config,7,reversed(indices))] == list(reversed(sequential))
    with ThreadPoolExecutor(max_workers=3) as workers:
        concurrent = list(workers.map(lambda i: generate_targeted_sample(config,7,i).record,indices))
    assert concurrent == sequential
    assert generate_targeted_sample(config,8,500).record['sample_id'] != alone['sample_id']
    assert generate_targeted_sample(replace(config,local_rotation_layers=2),7,500).record['sample_id'] != alone['sample_id']


@pytest.mark.parametrize('permutation',list(permutations(range(3))))
@pytest.mark.parametrize('family',['single_excitation_w','vacuum_w','generalized_ghz'])
def test_all_permutations(permutation,family):
    target = 'GHZ' if family=='generalized_ghz' else 'W'
    s = generate_targeted_sample(TargetedSamplingConfig(3,target,family,qubit_permutation=permutation,local_rotation_layers=2),99,5)
    assert s.accepted
    assert s.record['sampled_parameters']['permutation'] == list(permutation)


@pytest.mark.parametrize('separated',range(3))
def test_biseparable_pair_orientations(separated):
    pair=[q for q in range(3) if q!=separated]
    for order in (pair,list(reversed(pair))):
        config=TargetedSamplingConfig(3,f'BISEPARABLE_Q{separated}',qubit_permutation=tuple(order)+(separated,))
        assert generate_targeted_sample(config,11,3).accepted


@pytest.mark.parametrize('n,ghz',[(2,False),(3,False),(3,True)])
@pytest.mark.parametrize('theta,phi',[(.13,.71),(.37,-1.2),(np.pi/4,.3),(1.3,2.2)])
def test_schmidt_ghz_against_native_cx_reference(n,ghz,theta,phi):
    permutation=tuple(range(n))
    ops=schmidt_core_gates(n,theta,phi,permutation,ghz=ghz)
    qc=QuantumCircuit(n)
    qc.ry(2*theta,0)
    qc.cx(0,1)
    if ghz:
        qc.cx(0,2)
    qc.rz(phi,0)
    actual=Statevector.from_instruction(circuit_from_gates(n,ops)).data
    np.testing.assert_allclose(actual,Statevector.from_instruction(qc).data,atol=1e-12,rtol=0)
    expected=np.zeros(2**n,complex)
    expected[0]=np.cos(theta)
    expected[7 if ghz else 3]=np.sin(theta)*np.exp(1j*phi)
    assert phase_aligned_residual(actual,expected)<1e-12


@pytest.mark.parametrize('target,n',[('ENTANGLED',2),('GHZ',3)])
def test_stratified_strength_diversity(target,n):
    config=TargetedSamplingConfig(n,target,amplitude_distribution='stratified_strength_v1')
    samples=list(generate_targeted_samples(config,9,range(40)))
    strengths=[s.record['targeted_validation']['actual_invariant'] for s in samples]
    assert max(strengths)-min(strengths)>.85
    assert {s.record['sampled_parameters']['strength_stratum'] for s in samples}==set(range(20))
    assert all(s.accepted for s in samples)


@pytest.mark.parametrize('family',['single_excitation_w','vacuum_w'])
@pytest.mark.parametrize('distribution',['uniform_amplitude_angles_v1','margin_dirichlet_squared_v1'])
def test_w_amplitude_diversity(family,distribution):
    config=TargetedSamplingConfig(3,'W',family,amplitude_distribution=distribution)
    samples=list(generate_targeted_samples(config,17,range(20)))
    weights=np.array([s.record['sampled_parameters']['amplitudes'] for s in samples])
    assert np.std(weights[:,1])>.05
    np.testing.assert_allclose(np.sum(weights**2,axis=1),1,atol=1e-12,rtol=0)
    assert np.min(weights[:,1:])>=config.boundary_margin
    assert all(s.accepted for s in samples)


def test_initial_state_coverage_and_cancelled_influence():
    samples=list(generate_targeted_samples(TargetedSamplingConfig(2,'SEPARABLE',local_rotation_layers=0),3,range(80)))
    assert {label for s in samples for label in s.record['initial_pauli_labels']}==set(PAULI_LABELS)
    for sample in samples:
        assert sample.record['initial_state_adaptation_policy']=='explicit_inverse_to_zero_v1'
        np.testing.assert_allclose(sample.statevector.data,[1,0,0,0],atol=1e-12,rtol=0)


def test_w_certificate_tampering():
    sample=generate_targeted_sample(TargetedSamplingConfig(3,'W','vacuum_w'),7,12)
    cert=sample.certificate
    modified=replace(cert,amplitudes=(.1,.2,.3,.4))
    assert classify_pure_state(sample.statevector,certificate=modified).rejection_reason=='INVALID_CERTIFICATE'
    bad_op=Gate('CRX',.7,1,3,0)
    modified=replace(cert,local_operations=cert.local_operations+(bad_op,),operations=cert.operations+(bad_op,))
    assert classify_pure_state(modified.replay(),certificate=modified).rejection_reason=='INVALID_CERTIFICATE'
    operations=list(cert.operations)
    operations[0]=replace(operations[0],angle=operations[0].angle+.001)
    modified=replace(cert,operations=tuple(operations))
    assert classify_pure_state(modified.replay(),certificate=modified).rejection_reason=='INVALID_CERTIFICATE'
    near=sample.statevector.data.copy()
    near[7]+=1e-16
    assert classify_pure_state(near,certificate=cert).rejection_reason=='INVALID_CERTIFICATE'
    modified=replace(cert,permutation=(0,0,2))
    assert classify_pure_state(sample.statevector,certificate=modified).rejection_reason=='INVALID_CERTIFICATE'


def test_attempt_budget_and_wrong_target(monkeypatch):
    import xpookynet_slocc.targeted_generator as module
    real=module.classify_pure_state
    def wrong(*args,**kwargs):
        return replace(real(*args,**kwargs),verified_slocc_class='ENTANGLED')
    monkeypatch.setattr(module,'classify_pure_state',wrong)
    config=TargetedSamplingConfig(2,'SEPARABLE',max_attempts=3)
    sample=module.generate_targeted_sample(config,12,8)
    assert not sample.accepted
    assert sample.record['verified_slocc_class'] is None
    assert sample.record['rejection_reason']=='TARGET_CLASS_MISMATCH'
    assert sample.record['attempt_counts']['rejected']==3
    assert len({a['stream_digest'] for a in sample.record['attempt_history']})==3
    assert sample.record['attempt_budget_exhausted']
    assert sample.pauli_reference is None
    assert sample.record==module.generate_targeted_sample(config,12,8).record


def test_retry_then_accept_and_pauli_failure(monkeypatch):
    import xpookynet_slocc.targeted_generator as module
    real=module.classify_pure_state
    count=0
    def first_bad(*args,**kwargs):
        nonlocal count
        count+=1
        result=real(*args,**kwargs)
        return replace(result,validation_status='REJECTED_AMBIGUOUS',verified_slocc_class=None,
                       rejection_reason='SCHMIDT_RANK_UNRESOLVED') if count==1 else result
    monkeypatch.setattr(module,'classify_pure_state',first_bad)
    sample=module.generate_targeted_sample(TargetedSamplingConfig(3,'W'),8,1)
    assert sample.accepted and sample.record['attempt_index']==1
    assert sample.record['attempt_counts']['rejected']==1
    assert [a['attempt_index'] for a in sample.record['attempt_history']]==[0,1]
    monkeypatch.setattr(module,'classify_pure_state',real)
    monkeypatch.setattr(module,'compute_pauli_expectations',lambda *a,**kw: PauliReferenceResult(rejection_reason='PURE_STATE_SUM_MISMATCH'))
    sample=module.generate_targeted_sample(TargetedSamplingConfig(2,'ENTANGLED',max_attempts=2),8,1)
    assert not sample.accepted
    assert sample.record['rejection_reason']=='PAULI_REFERENCE_REJECTED'
    assert sample.record['attempt_history'][0]['pauli_reference_reason']=='PURE_STATE_SUM_MISMATCH'


@pytest.mark.parametrize('changes',[{'n_qubits':4},{'target_class':'W'},{'family':'vacuum_w'},
    {'boundary_margin':0},{'boundary_margin':.3},{'boundary_margin':float('nan')},
    {'max_attempts':0},{'max_attempts':True},{'local_rotation_layers':-1},
    {'amplitude_distribution':'garbage'},{'phase_distribution':'normal'},
    {'initial_pauli_policy':'undo_silently'},{'strength_strata':0},{'dirichlet_alpha':0},
    {'qubit_permutation':(0,0)},{'qubit_permutation':(True,0)}])
def test_invalid_config(changes):
    values={'n_qubits':2,'target_class':'ENTANGLED'}
    values.update(changes)
    with pytest.raises(ValueError):
        TargetedSamplingConfig(**values)


@pytest.mark.parametrize('amplitudes,family',[((0,0,.6,.8),'single_excitation_w'),
    ((.5,.5,.5,.5),'single_excitation_w'),((0,1,1,1),'single_excitation_w'),
    ((0,1/np.sqrt(3),1/np.sqrt(3),1/np.sqrt(3)),'vacuum_w'),
    ((0,-.5,.5,np.sqrt(.5)),'single_excitation_w'),((0,float('nan'),.5,.5),'single_excitation_w')])
def test_invalid_w_boundaries(amplitudes,family):
    with pytest.raises(ValueError):
        validate_w_parameters(amplitudes,family,.03)
