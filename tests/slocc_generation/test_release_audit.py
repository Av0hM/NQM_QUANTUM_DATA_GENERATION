"""Known physical fixtures, corruption and policy tests for Phase 8."""
from copy import deepcopy
from dataclasses import asdict
import json
import sqlite3
import numpy as np
import pytest
from qiskit.quantum_info import Statevector
from xpookynet_slocc.release_specification import make_release,validate_release,release_digest
from xpookynet_slocc.resource_planner import plan_resources,ResourceGuard
from xpookynet_slocc.duplicate_audit import pauli_fidelity,DuplicateIndex,held_out_family_analysis
from xpookynet_slocc.coverage_metrics import CoverageMetrics,state_metrics
from xpookynet_slocc.scientific_audit import audit_dataset,quality_gates
from xpookynet_slocc.dataset_pipeline import run_dataset
from xpookynet_slocc.dataset_schema import CLASSES,adapt_sample
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig,generate_targeted_sample
from xpookynet_slocc.random_generator import SamplingConfig
from xpookynet_slocc.observables import compute_pauli_expectations,pauli_specification


def small_spec():
    jobs=[]
    for n,labels in CLASSES.items():
        for label in sorted(labels):
            cfg=TargetedSamplingConfig(n,label)
            jobs.append(dict(job_id=label,engine='targeted',config=cfg.to_record(),count=1,start_index=0,max_requests=3))
    for n in (2,3):
        jobs.append(dict(job_id=f'e{n}',engine='exploratory',config=SamplingConfig(n).to_record(),count=3,start_index=0,max_requests=3))
    return make_release(dict(master_seed=123,jobs=jobs,rows_per_batch=2,rows_per_shard=2,row_group_size=2,split_proportions=[.8,.1,.1],execution_backend={'statevector_backend':'qiskit','observables_backend':'bitmask'}))


def minimal(state,ident='a',split='train',engine='targeted',lineage=None):
    r=compute_pauli_expectations(state)
    return dict(sample_id=ident,n_qubits=r.n_qubits,pauli_expectations=r.expectations,observable_ordering_version=pauli_specification(r.n_qubits).ordering_version,split=split,generator_engine=engine,state_group_id=lineage)

@pytest.mark.parametrize('n',[2,3])
@pytest.mark.parametrize('phase',[0,.7,2.9])
def test_fidelity_overlap(n,phase):
    rng=np.random.default_rng(17)
    a=rng.normal(size=2**n)+1j*rng.normal(size=2**n); a/=np.linalg.norm(a)
    b=rng.normal(size=2**n)+1j*rng.normal(size=2**n); b/=np.linalg.norm(b)
    x=minimal(a); y=minimal(b*np.exp(1j*phase))
    assert pauli_fidelity(x['pauli_expectations'],y['pauli_expectations'],n,x['observable_ordering_version'])==pytest.approx(abs(np.vdot(a,b))**2,abs=1e-14)
    assert pauli_fidelity(x['pauli_expectations'],minimal(a*np.exp(1j*phase))['pauli_expectations'],n,x['observable_ordering_version'])==pytest.approx(1,abs=1e-14)

@pytest.mark.parametrize('change',['dimension','nan','norm','order','range'])
def test_bad_fidelity(change):
    r=minimal(np.array([1,0,0,0])); a=np.array(r['pauli_expectations']); order=r['observable_ordering_version']
    if change=='dimension':a=a[:-1]
    if change=='nan':a[0]=np.nan
    if change=='norm':a*=.5
    if change=='order':order='wrong'
    if change=='range':a[0]=2
    with pytest.raises(ValueError):pauli_fidelity(a,a,2,order)


def test_known_duplicates_near_and_collision():
    policy=small_spec()['quality']; policy['block_width']=100
    db=sqlite3.connect(':memory:'); index=DuplicateIndex(db,policy)
    zero=np.array([1,0,0,0]); near=np.array([np.cos(.01),0,0,np.sin(.01)]); orthogonal=np.array([0,0,0,1])
    index.add(minimal(zero,'a',lineage='known'))
    index.add(minimal(zero*1j,'b','test','exploratory','known'))
    index.add(minimal(near,'c','validation'))
    index.add(minimal(orthogonal,'d'))
    report=index.report()
    assert report['numerically_identical_pairs']==1
    assert report['cross_split_identical']==1 and report['lineage_cross_split']==1
    assert report['confirmed_near_pairs']==2
    assert not any('d' in p['ids'] for p in report['examples'])
    index.add(minimal(zero,'a'))
    assert index.report()['duplicate_ids']==1


def test_candidate_bound():
    p=small_spec()['quality']; p['max_candidates_per_record']=2
    index=DuplicateIndex(sqlite3.connect(':memory:'),p)
    for i in range(10):index.add(minimal(np.array([1,0,0,0]),str(i)))
    assert index.report()['candidate_truncations']>0
    assert index.report()['candidate_pairs']<=20


def test_histograms_quantiles():
    metrics=CoverageMetrics(sqlite3.connect(':memory:'))
    values=[-.1,0,.2,.5,.8,1,1.1]
    for x in values:metrics.add('g','x',x,[0,.5,1])
    r=metrics.report()['g']['x']
    assert r['mean']==pytest.approx(np.mean(values)); assert r['std']==pytest.approx(np.std(values))
    assert r['quantiles_05_50_95']==pytest.approx(np.quantile(values,[.05,.5,.95]))
    assert r['histogram_counts']==[2,3] and r['underflow']==r['overflow']==1
    with pytest.raises(ValueError):metrics.add('g','x',np.nan)

@pytest.mark.parametrize('n,label',[(n,c) for n,cs in CLASSES.items() for c in cs])
def test_class_metrics(n,label):
    sample=generate_targeted_sample(TargetedSamplingConfig(n,label),10,2)
    row=adapt_sample(sample,run_id='test'); m=state_metrics(row)
    assert all(np.isfinite(v) for v in m.values())
    if n==3 and label.startswith('BISEPARABLE'):
        q=int(label[-1]); assert abs(m[f'entropy_q{q}'])<1e-12
    if label=='W': assert max(m[f'pair_concurrence_q{i}q{j}'] for i,j in ((0,1),(0,2),(1,2)))>0

@pytest.mark.parametrize('field',['version','classes','observable_specifications','numerical_policy','targeted_quotas','split_policy','distribution_claim','quality','budget'])
def test_invalid_spec(field):
    spec=small_spec()
    if field=='version':spec[field]='bad'
    elif field=='distribution_claim':spec[field]='Haar'
    else:spec[field]={}
    with pytest.raises((ValueError,KeyError)):validate_release(spec)


def test_budget_and_low_disk(tmp_path):
    spec=small_spec(); p=plan_resources(spec,tmp_path,free_bytes=10**12)
    assert p['status']=='PASS' and p['maximum_accepted']==14
    assert plan_resources(spec,tmp_path,free_bytes=0)['status']=='FAIL'
    spec['budget']['max_disk_bytes']=1
    with pytest.raises(ValueError,match='RESOURCE_PREFLIGHT'):ResourceGuard(spec,tmp_path)


def test_heldout_policy():
    r=held_out_family_analysis({'single':{'W':2},'vacuum':{'W':2},'ghz':{'GHZ':2}},['vacuum'])
    assert not r['held_out_classes_missing_from_training']
    assert held_out_family_analysis({'vacuum':{'W':2}},['vacuum'])['held_out_classes_missing_from_training']==['W']
    with pytest.raises(ValueError):held_out_family_analysis({},['unknown'])

@pytest.mark.parametrize('fail,warn,status',[([],[],'PASS'),([],['coverage'],'WARN'),(['corrupt'],[],'FAIL')])
def test_quality(fail,warn,status):assert quality_gates(fail,warn)['status']==status


def test_end_to_end_resume_audit(tmp_path):
    spec=small_spec(); cfg=spec['generation']
    run_dataset(cfg,tmp_path/'a','pilot')
    run_dataset(cfg,tmp_path/'b','pilot',stop_after_commits=2)
    run_dataset(cfg,tmp_path/'b','pilot',resume=True)
    a=audit_dataset(tmp_path/'a/pilot',spec); b=audit_dataset(tmp_path/'b/pilot',spec)
    assert not a['quality']['failures'],a['quality']
    assert a==b
    assert a['targeted_quotas']['W']['accepted']==1
    assert len(a['initial_products']['exploratory/3q'])==216
    assert len(a['initial_products']['exploratory/2q'])==36
    manifest=json.loads((tmp_path/'a/pilot/manifest.json').read_text())
    shard=tmp_path/'a/pilot'/manifest['shards'][0]['path']
    shard.write_bytes(shard.read_bytes()[:-8])
    assert audit_dataset(tmp_path/'a/pilot',spec)['quality']['status']=='FAIL'


def test_manifest_corruption(tmp_path):
    spec=small_spec(); root=tmp_path/'pilot';root.mkdir();(root/'manifest.json').write_text('{')
    assert audit_dataset(root,spec)['quality']['status']=='FAIL'


def test_quantized_fingerprint_is_not_identity():
    p=small_spec()['quality'];p['fingerprint_decimals']=1;p['near_duplicate_fidelity']=.9999
    index=DuplicateIndex(sqlite3.connect(':memory:'),p)
    a=np.array([1,0,0,0]);b=np.array([np.cos(.024),0,0,np.sin(.024)])
    index.add(minimal(a,'a'));index.add(minimal(b,'b'))
    assert index.report()['candidate_pairs']==1
    assert index.report()['numerically_identical_pairs']==index.report()['confirmed_near_pairs']==0


def test_ckw_standard_w():
    w=np.zeros(8);w[[1,2,4]]=1/np.sqrt(3)
    row=minimal(w);row.update(schmidt_singular_values=[[np.sqrt(2/3),np.sqrt(1/3)]]*3,concurrence=None,three_tangle=0)
    m=state_metrics(row)
    for pair in ('q0q1','q0q2','q1q2'):assert m['pair_concurrence_'+pair]==pytest.approx(2/3)
    assert m['bloch_Z_q0']==pytest.approx(1/3)


def test_guard_periodic_disk(tmp_path,monkeypatch):
    import xpookynet_slocc.resource_planner as module
    guard=ResourceGuard(small_spec(),tmp_path)
    from collections import namedtuple
    usage=namedtuple('usage','total used free')
    monkeypatch.setattr(module.shutil,'disk_usage',lambda path:usage(100,100,0))
    with pytest.raises(RuntimeError,match='LOW_DISK_RESERVE'):guard('before_shard_rename')

@pytest.mark.parametrize('key',['max_accepted','max_attempts','max_shards','max_disk_bytes'])
def test_budget_caps(tmp_path,key):
    spec=small_spec();spec['budget'][key]=1
    assert key.upper()+'_EXCEEDED' in plan_resources(spec,tmp_path,free_bytes=10**12)['failures']


def test_report_card_consistency(tmp_path):
    from xpookynet_slocc.release_reporting import render_audit,render_dataset_card
    spec=small_spec();run_dataset(spec['generation'],tmp_path,'pilot');audit=audit_dataset(tmp_path/'pilot',spec)
    report={'audit':audit,'experiments':{'A':{'generation_seconds':1,'audit_seconds':1,'peak_rss_mib':100}},'reproducibility':{'equal':True}}
    for text in (render_audit(report),render_dataset_card(report,spec)):
        assert str(audit['accepted']) in text and audit['quality']['status'] in text
    card=render_dataset_card(report,spec)
    assert 'not Haar-uniform' in card and 'No finite-shot' in card and pauli_specification(2).ordering_version in card


def test_changed_quota_audit_fail(tmp_path):
    spec=small_spec();run_dataset(spec['generation'],tmp_path,'pilot')
    changed=deepcopy(spec)
    for j in changed['generation']['jobs']:
        if j['job_id']=='W':j['count']=2
    changed['targeted_quotas']['W']=2
    result=audit_dataset(tmp_path/'pilot',changed)
    assert 'TARGETED_QUOTA_MISSING_W' in result['quality']['failures']
    assert 'RELEASE_CONFIGURATION_MISMATCH' in result['quality']['failures']

@pytest.mark.parametrize('tamper',['manifest','rejections','missing_shard','unlisted_shard'])
def test_audit_integrity_failures(tmp_path,tamper):
    spec=small_spec();run_dataset(spec['generation'],tmp_path,'pilot');root=tmp_path/'pilot'
    manifest=json.loads((root/'manifest.json').read_text())
    if tamper=='manifest':
        manifest['committed_samples']+=1;(root/'manifest.json').write_text(json.dumps(manifest))
    elif tamper=='rejections':
        (root/'diagnostics/rejected_attempts.jsonl').write_text('{}\n')
    elif tamper=='missing_shard':(root/manifest['shards'][0]['path']).unlink()
    else:
        original=root/manifest['shards'][0]['path'];original.with_name('extra.parquet').write_bytes(original.read_bytes())
    assert audit_dataset(root,spec)['quality']['status']=='FAIL'


def test_guard_runtime(tmp_path,monkeypatch):
    import xpookynet_slocc.resource_planner as module
    guard=ResourceGuard(small_spec(),tmp_path)
    monkeypatch.setattr(module.time,'monotonic',lambda:guard.started+4000)
    with pytest.raises(RuntimeError,match='RUNTIME_BUDGET_EXCEEDED'):guard('before_shard_rename')

@pytest.mark.parametrize('tamper',['commit_digest','class_summary','job_request_count'])
def test_rehashed_or_corrupted_ledger_fails_structurally(tmp_path,tamper):
    from xpookynet_slocc.dataset_pipeline import publish_manifest
    spec=small_spec();run_dataset(spec['generation'],tmp_path,'pilot');root=tmp_path/'pilot'
    manifest=json.loads((root/'manifest.json').read_text())
    if tamper=='commit_digest':
        path=root/manifest['commits'][0]['path'];entry=json.loads(path.read_text());entry['rows']+=1;path.write_text(json.dumps(entry))
    elif tamper=='class_summary':
        manifest['classes']['W']+=1;publish_manifest(root/'manifest.json',manifest)
    else:
        manifest['jobs']['e2']['requests']+=1;publish_manifest(root/'manifest.json',manifest)
    result=audit_dataset(root,spec)
    assert result['quality']['status']=='FAIL'


def test_unphysical_fidelity_negative():
    r=minimal(np.array([1,0,0,0]))
    with pytest.raises(ValueError,match='FIDELITY_OUT_OF_RANGE'):
        pauli_fidelity(r['pauli_expectations'],-r['pauli_expectations'],2,r['observable_ordering_version'])


def test_derived_release_report(tmp_path):
    import importlib.util
    from pathlib import Path
    script=Path(__file__).resolve().parents[2]/'scripts/audit_slocc_phase8.py'
    loading=importlib.util.spec_from_file_location('phase8_report_runner',script)
    module=importlib.util.module_from_spec(loading);loading.loader.exec_module(module)
    spec=small_spec();run_dataset(spec['generation'],tmp_path,'pilot')
    audit=audit_dataset(tmp_path/'pilot',spec)
    report={'audit':audit,'release_specification':spec,
        'experiments':{'A':{'generation_seconds':1},'C':{'generation_seconds':2}},
        'metadata_scaling':{'results':{'2':[{'shards':4,'completed_resume_seconds':1},{'shards':4,'completed_resume_seconds':3}]}},
        'million_scale_proposal':{}}
    result=module.complete_report(report)
    assert result['metadata_scaling_medians']['2']['completed_resume_seconds']==2
    assert result['acceptance_by_engine']['targeted']['accepted']==8
    assert not result['missing_classes']['targeted/3q']
    assert result['release_readiness']['production_authorized'] is False
    assert result['million_scale_proposal']['recommended_disk_budget_bytes']==40000000000
