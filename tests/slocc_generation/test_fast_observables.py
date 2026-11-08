from itertools import product
from copy import deepcopy
import numpy as np
import pytest
from qiskit.quantum_info import Statevector
from xpookynet_slocc.initial_states import prepare_pauli_product
from xpookynet_slocc.observables import compute_pauli_expectations
from xpookynet_slocc.fast_observables import compute_fast_pauli_expectations, bitmask_batch_values, pauli_action
from xpookynet_slocc.performance import dense_values, PARITY_ATOL
from xpookynet_slocc.execution_backend import ExecutionBackendConfig
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig,generate_targeted_sample
from xpookynet_slocc.random_generator import SamplingConfig,generate_sample
from xpookynet_slocc.slocc_classifier import classify_generated_sample
from xpookynet_slocc.dataset_pipeline import run_dataset
from xpookynet_slocc.parquet_writer import StorageIntegrityError


def check(state):
    q=compute_pauli_expectations(state); f=compute_fast_pauli_expectations(state)
    assert q.validation_status==f.validation_status=='VALIDATED'
    assert q.ordered_pauli_labels==f.ordered_pauli_labels
    np.testing.assert_allclose(f.expectations,q.expectations,atol=PARITY_ATOL,rtol=0)
    raw=state.data if isinstance(state,Statevector) else state
    np.testing.assert_allclose(f.expectations,dense_values(raw,f.n_qubits),atol=PARITY_ATOL,rtol=0)
    phase=compute_fast_pauli_expectations(raw*np.exp(.731j))
    np.testing.assert_allclose(f.expectations,phase.expectations,atol=PARITY_ATOL,rtol=0)


@pytest.mark.parametrize('labels',list(product(('X+','X-','Y+','Y-','Z+','Z-'),repeat=2))+list(product(('X+','X-','Y+','Y-','Z+','Z-'),repeat=3)))
def test_all_initial_products(labels): check(Statevector.from_instruction(prepare_pauli_product(labels)))


@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('index',range(20))
def test_random_complex_and_circuits(n,index):
    rng=np.random.default_rng(index); a=rng.normal(size=2**n)+1j*rng.normal(size=2**n); a/=np.linalg.norm(a)
    check(a)
    sample=generate_sample(SamplingConfig(n_qubits=n),20261107,index)
    before=classify_generated_sample(sample).to_record(); check(sample.statevector)
    assert classify_generated_sample(sample).to_record()==before
    batch=bitmask_batch_values(np.stack([a,a*np.exp(.2j)]),n)
    np.testing.assert_allclose(batch[0],batch[1],atol=PARITY_ATOL,rtol=0)


@pytest.mark.parametrize('n,target',[(2,'SEPARABLE'),(2,'ENTANGLED')]+[(3,c) for c in ('FULLY_SEPARABLE','BISEPARABLE_Q0','BISEPARABLE_Q1','BISEPARABLE_Q2','W','GHZ')])
@pytest.mark.parametrize('index',range(4))
def test_targeted_decision_and_certificate(n,target,index):
    cfg=TargetedSamplingConfig(n,target)
    a=generate_targeted_sample(cfg,123,index); b=generate_targeted_sample(cfg,123,index,observables_backend='bitmask')
    assert a.accepted==b.accepted
    assert a.classification.to_record()==b.classification.to_record()
    for key in ('sample_id','initial_pauli_labels','ordered_gate_sequence','sampled_parameters','operation_stages'):
        assert a.record[key]==b.record[key]
    np.testing.assert_array_equal(a.statevector.data,b.statevector.data)
    check(b.statevector)
    np.testing.assert_allclose(a.pauli_reference.expectations,b.pauli_reference.expectations,atol=PARITY_ATOL,rtol=0)


@pytest.mark.parametrize('theta',[0,1e-15,1e-10,.13,.47,np.pi/4])
@pytest.mark.parametrize('n',[2,3])
def test_generalized_near_boundary(n,theta):
    a=np.zeros(2**n,complex);a[0]=np.cos(theta);a[-1]=np.exp(.3j)*np.sin(theta);check(a)


@pytest.mark.parametrize('amplitudes',[(0,1,1,1),(0,1,2,3),(1,2,3,4)])
def test_w(amplitudes):
    a=np.zeros(8,complex);a[[0,1,2,4]]=np.array(amplitudes)*np.exp(1j*np.arange(4)*.71);a/=np.linalg.norm(a);check(a)


@pytest.mark.parametrize('value',[np.zeros(4),np.ones(4),np.array([np.nan]*4),np.array([np.inf]*8),np.zeros((2,2)),[1,0,0,0]])
def test_invalid_parity(value):
    q=compute_pauli_expectations(value);f=compute_fast_pauli_expectations(value)
    assert (q.validation_status,q.rejection_reason)==(f.validation_status,f.rejection_reason)


@pytest.mark.parametrize('kwargs',[{'statevector_backend':'numpy'},{'observables_backend':'fake'}])
def test_invalid_backend(kwargs):
    with pytest.raises(ValueError):ExecutionBackendConfig(**kwargs)


def test_storage_backend_provenance_and_resume(tmp_path):
    cfg={'master_seed':42,'jobs':[{'job_id':'w','engine':'targeted','config':TargetedSamplingConfig(3,'W').to_record(),'count':3,'max_requests':3,'start_index':0}],
         'rows_per_batch':1,'rows_per_shard':2,'row_group_size':1,'split_proportions':[.8,.1,.1],
         'execution_backend':ExecutionBackendConfig(observables_backend='bitmask').to_record()}
    m=run_dataset(cfg,tmp_path,'r')
    assert m['execution_backend']['observables_algorithm']=='numpy_bitmask_pauli_v1'
    assert run_dataset(cfg,tmp_path,'r',resume=True)['commits']==m['commits']
    other=deepcopy(cfg);other['execution_backend']['observables_backend']='qiskit'
    with pytest.raises(StorageIntegrityError,match='INCOMPATIBLE'):run_dataset(other,tmp_path,'r',resume=True)


@pytest.mark.parametrize('stage',['before_shard_rename','after_shard_rename','after_commit','before_manifest_update'])
def test_bitmask_fault_recovery(tmp_path,stage):
    import pyarrow.parquet as pq
    cfg={'master_seed':42,'jobs':[{'job_id':'w','engine':'targeted','config':TargetedSamplingConfig(3,'W',family='vacuum_w').to_record(),'count':4,'max_requests':4,'start_index':0}],
         'rows_per_batch':1,'rows_per_shard':2,'row_group_size':1,'split_proportions':[.8,.1,.1],
         'execution_backend':ExecutionBackendConfig(observables_backend='bitmask').to_record()}
    normal=run_dataset(cfg,tmp_path/'normal','r')
    def fault(where):
        if where==stage: raise RuntimeError('crash')
    with pytest.raises(RuntimeError,match='crash'):run_dataset(cfg,tmp_path/'crash','r',fault=fault)
    recovered=run_dataset(cfg,tmp_path/'crash','r',resume=True)
    def records(folder,manifest):
        return sorted([row for s in manifest['shards'] for row in pq.ParquetFile(folder/'r'/s['path']).read().to_pylist()],key=lambda r:r['sample_id'])
    assert records(tmp_path/'normal',normal)==records(tmp_path/'crash',recovered)


@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('sign',[1,-1])
def test_canonical_bell_ghz(n,sign):
    a=np.zeros(2**n,complex);a[0]=1/np.sqrt(2);a[-1]=sign/np.sqrt(2);check(a)


@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('name',['RX','RY','RZ','CRX','CRY','CRZ'])
def test_every_gate_direction_complex_input(n,name):
    from xpookynet_slocc.gates import Gate,circuit_from_gates
    initial=prepare_pauli_product(('Y+','X-','Y-')[:n])
    for target in range(n):
        controls=[q for q in range(n) if q!=target] if name.startswith('C') else [None]
        for control in controls:
            gates=[Gate(name,np.pi,target,n,control),Gate(name,.731,target,n,control)]
            circuit=initial.compose(circuit_from_gates(n,gates))
            check(Statevector.from_instruction(circuit))


def test_validation_flag_parity():
    a=np.array([1,0,0,0],complex)
    assert compute_fast_pauli_expectations(a,validate=False).validation_status=='NOT_VALIDATED'
    assert compute_fast_pauli_expectations(a,validate=1).rejection_reason=='INVALID_VALIDATION_FLAG'
