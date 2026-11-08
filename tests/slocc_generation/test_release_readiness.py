"""Independent Phase 8.1 review fixtures; no committed data mutations."""
import copy
from itertools import product
import json
from pathlib import Path
import sqlite3
import numpy as np
import pytest
from qiskit.quantum_info import Statevector
from xpookynet_slocc.measurement_masks import mask_reference, observable_mask, setting_mask
from xpookynet_slocc.observables import pauli_specification, compute_pauli_expectations
from xpookynet_slocc.release_readiness import review_pair, evaluation_assignment, production_budget, decision, inventory
from xpookynet_slocc.review_benchmarks import CandidateReview, duplicate_fixture_benchmark, synthetic_catalog_benchmark

ROOT=Path(__file__).resolve().parents[2]
POLICY=json.loads((ROOT/'configs/slocc_review_policy_v1.json').read_text())
PAIRS=json.loads((Path(__file__).parent/'fixtures/phase8_cross_split_pairs.json').read_text())

@pytest.mark.parametrize('case',PAIRS,ids=['cross_engine','targeted_neighbors'])
def test_original_pair_replay(case):
    left,right=case['records']; before=copy.deepcopy((left,right))
    result=review_pair(left,right,POLICY)
    assert result['interpretation']=='C_INDEPENDENT_SAMPLING_NEIGHBORS'
    assert result['fidelity_residual']<1e-13
    assert result['pauli_fidelity']==pytest.approx(case['pauli_fidelity'],abs=1e-14)
    assert max(result['replayed_pauli_max_errors'])<1e-13
    assert (left,right)==before

@pytest.mark.parametrize('lineage',[None,'shared-core'])
def test_identity_vs_lineage(lineage):
    a,b=copy.deepcopy(PAIRS[0]['records']); a['state_group_id']=b['state_group_id']=lineage
    assert review_pair(a,b,POLICY)['interpretation']==('B_KNOWN_LINEAGE' if lineage else 'C_INDEPENDENT_SAMPLING_NEIGHBORS')
    b=copy.deepcopy(a);b['sample_id']='another';b['split']='test'
    assert review_pair(a,b,POLICY)['interpretation']=='A_NUMERICAL_IDENTITY'

@pytest.mark.parametrize('n',[2,3])
def test_all_local_settings(n):
    labels=pauli_specification(n).labels
    for symbols in product('XYZ',repeat=n):
        setting=''.join(symbols);mask=setting_mask(n,[setting])
        assert mask.sum()==2**n-1
        assert {p for p,m in zip(labels,mask) if m}=={p for p in labels if all(a=='I' or a==b for a,b in zip(p,setting))}
    assert setting_mask(n,[''.join(s) for s in product('XYZ',repeat=n)]).all()

@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('phase',[0,.3,1.7])
def test_hidden_targets_do_not_enter_features(n,phase):
    # GHZ relative phase changes hidden X/Y correlations, keeps observed Z values.
    state=np.zeros(2**n,complex);state[0]=1/np.sqrt(2);state[-1]=np.exp(1j*phase)/np.sqrt(2)
    ref=compute_pauli_expectations(state);mask=setting_mask(n,['Z'*n])
    result=mask_reference(ref.expectations,n,mask,pauli_specification(n).ordering_version)
    features=result.features()
    assert set(features)=={'observed_values','observed_mask','n_qubits','ordering_version','mask_version'}
    assert np.array(features['observed_values'])[~mask].tolist()==[0.]*(len(mask)-sum(mask))
    zero_phase=state.copy();zero_phase[-1]=1/np.sqrt(2)
    other=mask_reference(compute_pauli_expectations(zero_phase).expectations,n,mask,pauli_specification(n).ordering_version)
    np.testing.assert_allclose(features['observed_values'],other.features()['observed_values'],atol=1e-15)
    assert len(result.hidden_targets()['indices'])==len(mask)-sum(mask)

@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('mode',['none','all','one'])
def test_mask_extremes(n,mode):
    spec=pauli_specification(n);state=Statevector.from_label('0'*n)
    labels=[] if mode=='none' else spec.labels if mode=='all' else spec.labels[:1]
    mask=observable_mask(n,labels);ref=compute_pauli_expectations(state)
    result=mask_reference(ref.expectations,n,mask,spec.ordering_version)
    assert sum(result.features()['observed_mask'])==len(labels)
    assert result.hidden_targets()['values']==ref.expectations[~mask].tolist()

@pytest.mark.parametrize('settings',[['II'],['XA'],['X'],['XXXX'],'XX'])
def test_invalid_settings(settings):
    with pytest.raises(ValueError):setting_mask(2,settings)

@pytest.mark.parametrize('bad_mask',[[1]*15,[True]*14,[False]*16])
def test_invalid_masks(bad_mask):
    ref=compute_pauli_expectations([1,0,0,0])
    with pytest.raises(ValueError):mask_reference(ref.expectations,2,bad_mask,pauli_specification(2).ordering_version)

@pytest.mark.parametrize('mode',['held_out_states','held_out_family','domain_transfer'])
def test_evaluation_additive(mode):
    row=copy.deepcopy(PAIRS[0]['records'][1]);before=copy.deepcopy(row)
    policy={'version':'slocc_evaluation_v1','mode':mode,'held_out_families':[row['preparation_family']],'training_engine':'exploratory'}
    role=evaluation_assignment(row,policy)
    assert role==(row['split'] if mode=='held_out_states' else 'test')
    assert row==before

@pytest.mark.parametrize('policy',[{'version':'bad','mode':'held_out_states'}, {'version':'slocc_evaluation_v1','mode':'bad'},
                                  {'version':'slocc_evaluation_v1','mode':'held_out_family','held_out_families':[]},
                                  {'version':'slocc_evaluation_v1','mode':'domain_transfer','training_engine':'bad'}])
def test_bad_evaluation(policy):
    with pytest.raises(ValueError):evaluation_assignment(PAIRS[0]['records'][0],policy)

@pytest.mark.parametrize('shifted',[False,True])
def test_fingerprint_false_collision_checked(shifted):
    # |00>, |10> have identical first-three single-q0 Pauli components, but F=0.
    db=sqlite3.connect(':memory:'); search=CandidateReview(db,shifted=shifted)
    for i,state in enumerate(([1,0,0,0],[0,0,1,0])):
        search.add({'sample_id':str(i),'n_qubits':2,'split':['train','test'][i],
                    'pauli_expectations':compute_pauli_expectations(np.asarray(state, dtype=complex)).expectations,
                    'observable_ordering_version':pauli_specification(2).ordering_version})
    report=search.report();assert report['candidate_pairs']==1;assert report['verified_pairs']['0.999']==0
    db.close()

@pytest.mark.parametrize('phase',[0,.7,2.4])
def test_exact_global_phase_recall(phase):
    db=sqlite3.connect(':memory:');search=CandidateReview(db)
    state=np.array([1,2j,3,4j])/np.sqrt(30)
    for i,vector in enumerate((state,np.exp(1j*phase)*state)):
        search.add({'sample_id':str(i),'n_qubits':2,'split':['train','test'][i],
                    'pauli_expectations':compute_pauli_expectations(vector).expectations,
                    'observable_ordering_version':pauli_specification(2).ordering_version})
    assert search.report()['cross_split_pairs']['0.999']==1
    db.close()


def test_fixture_recall_and_bounded_diagnostics():
    policy={**POLICY,'duplicate_fixture_pairs':32,'candidate_widths':[.25]}
    reports=duplicate_fixture_benchmark(policy)
    assert all(0<r['known_fixture_recall']<=1 for r in reports)
    assert all(r['known_fixture_detected']>=16 for r in reports) # exact phase pairs
    assert all(r['candidate_pairs']<=r['records']*POLICY['candidate_cap'] for r in reports)


def test_synthetic_catalog_is_labeled():
    result=synthetic_catalog_benchmark((5,20),1)
    assert all(r['real_payload_rows']==0 and r['kind']=='synthetic_catalog_only' for r in result)
    assert result[1]['manifest_bytes']>result[0]['manifest_bytes']


def test_production_budget():
    r=production_budget(bytes_per_record=6634.74,acceptance=.96775,records_per_second=172.8)
    assert r['expected_accepted']==pytest.approx(1000000.05375)
    assert r['conservative_working_bytes']>r['compressed_payload_bytes']+10e9
    assert r['working_budget_sufficient_under_assumptions']
    assert r['estimated_shards_lower_bound']==1001

@pytest.mark.parametrize('overrides',[{'acceptance':0},{'acceptance':1.1},{'bytes_per_record':-1},{'records_per_second':0},
                                      {'rows_per_shard':0},{'max_attempts':1}])
def test_invalid_budget(overrides):
    with pytest.raises(ValueError):production_budget(**{'bytes_per_record':6600,'acceptance':.96,'records_per_second':170,**overrides})

@pytest.mark.parametrize('failures,warnings,status',[([],[],'PASS'),([],['restricted'],'WARN'),(['leak'],[],'FAIL'),(['corrupt'],['restricted'],'FAIL')])
def test_decision(failures,warnings,status):
    r=decision(failures,warnings);assert r['status']==status;assert not r['production_authorized']


def test_inventory_additive(tmp_path):
    (tmp_path/'original').write_bytes(b'original');before=inventory(tmp_path)
    assert before==inventory(tmp_path)
    (tmp_path/'original').write_bytes(b'changed');assert inventory(tmp_path)!=before


def test_evidence_missing_is_failure():
    from xpookynet_slocc.release_readiness import assess_evidence
    assert assess_evidence({},[])['status']=='FAIL'
    evidence=dict.fromkeys(['scientific_integrity','storage_integrity','reproducibility',
                          'no_known_cross_split_identity','known_lineage_preserved','required_classes_present',
                          'crash_regressions_passed','feature_leakage_tests_passed'],True)
    assert assess_evidence(evidence,[])['status']=='PASS'
    evidence['feature_leakage_tests_passed']=False
    assert assess_evidence(evidence,[])['failures']==['TARGET_LEAKAGE']

@pytest.mark.parametrize('quantity',['bytes_per_record','acceptance','records_per_second'])
@pytest.mark.parametrize('bad',[float('nan'),float('inf')])
def test_nonfinite_budget(quantity,bad):
    kwargs={'bytes_per_record':6000,'acceptance':.96,'records_per_second':170};kwargs[quantity]=bad
    with pytest.raises(ValueError):production_budget(**kwargs)


def test_family_holdout_must_check_lineage():
    from xpookynet_slocc.release_readiness import evaluation_lineage_violations
    a,b=copy.deepcopy(PAIRS[0]['records']);a['state_group_id']=b['state_group_id']='shared'
    a['preparation_family']='single_excitation_w';b['preparation_family']='vacuum_w'
    protocol={'version':'slocc_evaluation_v1','mode':'held_out_family','held_out_families':['vacuum_w']}
    assert evaluation_lineage_violations([a,b],protocol)==['shared']
    a['state_group_id']=b['state_group_id']=None
    assert not evaluation_lineage_violations([a,b],protocol)


def test_feature_config_matches_export():
    config=json.loads((ROOT/'configs/slocc_feature_access_v1.json').read_text())
    ref=compute_pauli_expectations(np.array([1,0,0,0],complex)); spec=pauli_specification(2)
    masked=mask_reference(ref.expectations,2,setting_mask(2,['XX']),spec.ordering_version)
    assert set(masked.features())==set(config['inputs'])
    assert not set(masked.features()) & set(config['audit_only']+config['evaluation_only'])

@pytest.mark.parametrize('decimals',[2,6,10])
def test_fingerprint_precision_never_proves_identity(decimals):
    db=sqlite3.connect(':memory:');search=CandidateReview(db,fingerprint_decimals=decimals)
    for i,state in enumerate((np.array([1,0,0,0],complex),np.array([0,0,1,0],complex))):
        search.add({'sample_id':str(i),'n_qubits':2,'split':['train','test'][i],
                    'pauli_expectations':compute_pauli_expectations(state).expectations,
                    'observable_ordering_version':pauli_specification(2).ordering_version})
    assert search.report()['verified_pairs']['0.999']==0
    db.close()


def test_report_fixture_consistency():
    report=json.loads((ROOT/'docs/slocc_phase8_1_review.json').read_text())
    assert report['pair_reviews']==PAIRS
    assert report['counts']=={'accepted':11871,'rejected':129}
    assert report['candidate_files_unchanged'] and report['audit_unchanged']
    assert not report['assessment']['production_authorized']
    for case in report['pair_reviews']:
        assert case['pauli_fidelity']<1-POLICY['identity_infidelity_tolerance']


def test_engine_partitioned_coverage_gate():
    from xpookynet_slocc.release_readiness import targeted_class_coverage
    counts=json.loads((ROOT/'docs/slocc_phase8_audit.json').read_text())['audit']['class_counts']
    assert len(counts)>8 and targeted_class_coverage(counts)
    missing=dict(counts);missing.pop('targeted/3q/GHZ')
    assert missing['exploratory/3q/GHZ']>0 and not targeted_class_coverage(missing)
    missing['targeted/3q/GHZ']=0
    assert not targeted_class_coverage(missing)
