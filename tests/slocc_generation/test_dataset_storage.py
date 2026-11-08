"""Phase 6 storage contracts, scientific round trips and controlled crash recovery."""
from copy import deepcopy
import csv
import json
from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from xpookynet_slocc.dataset_schema import *
from xpookynet_slocc.parquet_writer import *
from xpookynet_slocc.dataset_pipeline import run_dataset
from xpookynet_slocc.dataset_csv import export_small_csv
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig, generate_targeted_sample


def config(count=5):
    jobs=[]
    for n,target in ((2,'ENTANGLED'),(3,'W')):
        jobs.append({'job_id':f't{n}','engine':'targeted','config':TargetedSamplingConfig(n,target).to_record(),
                     'count':count,'max_requests':count*2,'start_index':0})
    for n in (2,3):
        jobs.append({'job_id':f'e{n}','engine':'exploratory','config':{'n_qubits':n,'topology_group':'G3','local_gate_count':3,'controlled_gate_count':2},
                     'count':count,'max_requests':count,'start_index':0})
    return {'master_seed':20261107,'jobs':jobs,'rows_per_batch':2,'rows_per_shard':3,'row_group_size':1,'split_proportions':[.8,.1,.1]}


def rows(root):
    result=[]
    for path in sorted(Path(root).glob('*/*q/*.parquet')):
        result.extend(pq.ParquetFile(path).read().to_pylist())
    return sorted(result,key=lambda r:r['sample_id'])


@pytest.fixture
def row():
    return adapt_sample(generate_targeted_sample(TargetedSamplingConfig(2,'ENTANGLED'),42,0),run_id='test')


@pytest.mark.parametrize('n,target',[(2,'SEPARABLE'),(2,'ENTANGLED'),(3,'FULLY_SEPARABLE'),(3,'BISEPARABLE_Q0'),(3,'BISEPARABLE_Q1'),(3,'BISEPARABLE_Q2'),(3,'W'),(3,'GHZ')])
def test_schema_roundtrip(tmp_path,n,target):
    sample=generate_targeted_sample(TargetedSamplingConfig(n,target),1,15)
    row=adapt_sample(sample,run_id='test')
    schema=dataset_schema(n)
    assert schema.field('pauli_expectations').type==pa.list_(pa.float64(),4**n-1)
    assert json.loads(schema.metadata[b'pauli_specification'])==pauli_specification(n).to_record()
    with StreamingParquetWriter(tmp_path,schema,rows_per_batch=1) as writer: writer.write_record(row)
    paths=list(tmp_path.glob('*.parquet')); assert len(paths)==1
    restored=pq.ParquetFile(paths[0]).read().to_pylist()[0]
    assert restored==row
    assert json.loads(restored['source_record_json'])==sample.record
    assert json.loads(restored['certificate_json'])==sample.classification.certificate
    np.testing.assert_array_equal(restored['pauli_expectations'],sample.pauli_reference.expectations)


@pytest.mark.parametrize('field,value,reason',[
    ('schema_version','bad','SCHEMA'),('n_qubits',4,'QUBIT'),('validation_status','REJECTED_AMBIGUOUS','ACCEPTED'),
    ('verified_slocc_class',None,'ACCEPTED'),('pauli_expectations',[0.]*15,'REFERENCE'),
    ('pauli_expectations',[float('nan')]*15,'PAULI'),('pauli_expectations',[1.]*14,'PAULI'),
    ('observable_ordering_version','bad','ORDERING'),('configuration_hash','bad','CONFIGURATION'),
    ('target_slocc_class','SEPARABLE','TARGET'),('sample_id','targeted-fake','SOURCE'),
    ('concurrence',.2,'INVARIANT'),('generator_engine','wrong','ENGINE'),('sample_index',-1,'SOURCE'),
    ('basis_adaptation',[],'ADAPTATION'),('attempt_index',7,'ATTEMPT'),('split','bad','SPLIT'),
])
def test_invalid_records(row,field,value,reason):
    row[field]=value
    with pytest.raises(RecordValidationError,match=reason): validate_record(row)


def test_sum_identity_independent(row):
    row['pauli_expectations']=[0.]*15
    p=json.loads(row['pauli_validation_json']); p['expectations']=[0.]*15; p.update(squared_expectation_sum=0.,minimum_expectation=0.,maximum_expectation=0.)
    row['pauli_validation_json']=canonical_json(p)
    with pytest.raises(RecordValidationError,match='PURE_STATE_SUM'): validate_record(row)


def test_duplicate_ids_and_empty_writer(tmp_path,row):
    with StreamingParquetWriter(tmp_path,dataset_schema(2)) as writer:
        writer.write_batch([])
    assert not list(tmp_path.glob('*.parquet'))
    with StreamingParquetWriter(tmp_path,dataset_schema(2)) as writer: writer.write_record(row)
    with StreamingParquetWriter(tmp_path,dataset_schema(2)) as writer:
        with pytest.raises(StorageIntegrityError,match='DUPLICATE'): writer.write_record(row)


def test_many_batches_and_shards(tmp_path):
    expected=[]
    with StreamingParquetWriter(tmp_path,dataset_schema(2),rows_per_batch=2,rows_per_shard=3,row_group_size=1) as writer:
        for i in range(10):
            row=adapt_sample(generate_targeted_sample(TargetedSamplingConfig(2,'ENTANGLED'),2,i),run_id='test')
            writer.write_record(row); expected.append(row)
        assert writer.max_buffered_records<=2
    paths=sorted(tmp_path.glob('*.parquet'))
    assert len(paths)==4
    actual=[r for p in paths for r in pq.ParquetFile(p).read().to_pylist()]
    assert actual==expected
    assert all(pq.ParquetFile(p).metadata.row_group(0).num_rows==1 for p in paths)


@pytest.mark.parametrize('stage',['before_shard_rename','after_shard_rename','after_commit','before_manifest_update'])
def test_crash_resume(tmp_path,stage):
    cfg=config(); normal=run_dataset(cfg,tmp_path/'normal','same')
    fired=False
    def crash(where):
        nonlocal fired
        if where==stage and not fired:
            fired=True; raise RuntimeError('injected crash')
    with pytest.raises(RuntimeError,match='injected'):
        run_dataset(cfg,tmp_path/'crashed','same',fault=crash)
    assert fired
    resumed=run_dataset(cfg,tmp_path/'crashed','same',resume=True)
    assert resumed['status']=='COMPLETE'
    assert rows(tmp_path/'crashed'/'same')==rows(tmp_path/'normal'/'same')
    for key in ('jobs','classes','engines','rejection_reasons','attempts','committed_samples'):
        assert resumed[key]==normal[key]
    again=run_dataset(cfg,tmp_path/'crashed','same',resume=True)
    assert again['commits']==resumed['commits']
    assert not list((tmp_path/'crashed').rglob('*.tmp'))


def test_manifest_and_configuration_errors(tmp_path):
    cfg=config(1); run_dataset(cfg,tmp_path,'run')
    changed=deepcopy(cfg); changed['master_seed']+=1
    with pytest.raises(StorageIntegrityError,match='INCOMPATIBLE'): run_dataset(changed,tmp_path,'run',resume=True)
    with pytest.raises(FileExistsError): run_dataset(cfg,tmp_path,'run')
    (tmp_path/'run'/'manifest.json').write_text('{')
    with pytest.raises(StorageIntegrityError,match='CORRUPT_JSON'): run_dataset(cfg,tmp_path,'run',resume=True)


@pytest.mark.parametrize('damage',['footer','checksum','commit','missing'])
def test_corruption_detected(tmp_path,row,damage):
    with StreamingParquetWriter(tmp_path,dataset_schema(2)) as writer: writer.write_record(row)
    file=next(tmp_path.glob('*.parquet'))
    if damage=='footer': file.write_bytes(file.read_bytes()[:-9])
    elif damage=='checksum':
        data=bytearray(file.read_bytes()); data[10]^=1; file.write_bytes(data)
    elif damage=='commit':
        path=next(tmp_path.glob('*.commit.json')); data=json.loads(path.read_text()); data['rows']+=1; path.write_text(json.dumps(data))
    else: file.unlink()
    with pytest.raises(StorageIntegrityError):
        with StreamingParquetWriter(tmp_path,dataset_schema(2)): pass


def test_lock_and_abandoned_temp(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    (tmp_path/'.shard-000000000000.tmp').write_text('partial')
    with StreamingParquetWriter(tmp_path,dataset_schema(2)):
        assert not list(tmp_path.glob('*.tmp'))
        with pytest.raises(StorageIntegrityError,match='LOCKED'):
            with StreamingParquetWriter(tmp_path,dataset_schema(2)): pass


def test_csv_limits_and_roundtrip(tmp_path,row):
    with StreamingParquetWriter(tmp_path,dataset_schema(2)) as writer: writer.write_record(row)
    paths=list(tmp_path.glob('*.parquet')); dest=tmp_path/'small.csv'
    assert export_small_csv(paths,dest,max_rows=1)==1
    data=list(csv.DictReader(dest.open()))[0]
    assert json.loads(data['ordered_gate_sequence'])==row['ordered_gate_sequence']
    assert [float(data[p]) for p in pauli_specification(2).labels]==row['pauli_expectations']
    for bound in (0,10001):
        with pytest.raises(ValueError): export_small_csv(paths,tmp_path/'bad.csv',max_rows=bound)
    with pytest.raises(ValueError,match='exceeded'): export_small_csv(paths*2,tmp_path/'bad.csv',max_rows=1)


def test_splits_lineage(row):
    values={deterministic_split(str(i)) for i in range(100)}
    assert values=={'train','validation','test'}
    sample=generate_targeted_sample(TargetedSamplingConfig(2,'ENTANGLED'),1,1)
    a=adapt_sample(sample,run_id='a',state_group_id='same-lineage')
    b=adapt_sample(sample,run_id='b',state_group_id='same-lineage')
    assert a['split']==b['split']
    assert deterministic_split('x',(0,0,1))=='test'
    with pytest.raises(ValueError): deterministic_split('x',(.4,.4,.4))


def test_dry_run_and_budget(tmp_path):
    out=run_dataset(config(),tmp_path/'absent','run',dry_run=True)
    assert out['valid'] and not (tmp_path/'absent').exists()


def test_rejections_resume_and_quota(tmp_path,monkeypatch):
    import xpookynet_slocc.dataset_pipeline as pipeline
    original=pipeline._generate
    def rejected(job,seed,index,timing):
        result=list(original(job,seed,index,timing))
        if index==0:
            result[3]=False; result[4]={'attempted':1,'rejected':1}; result[5]={'INJECTED_REJECTION':1}
            result[6]=[{'reason':'INJECTED_REJECTION','attempt_index':0}]
        return tuple(result)
    monkeypatch.setattr(pipeline,'_generate',rejected)
    cfg=config(4)
    partial=run_dataset(cfg,tmp_path,'run',stop_after_commits=1)
    assert partial['status']=='INTERRUPTED'
    final=run_dataset(cfg,tmp_path,'run',resume=True)
    assert final['rejection_reasons']['INJECTED_REJECTION']==4
    assert final['jobs']['t2']['accepted']==4 and final['jobs']['t2']['requests']==5
    assert final['jobs']['e2']['requests']==4 and final['jobs']['e2']['accepted']==3
    assert len({r['sample_id'] for r in rows(tmp_path/'run')})==final['committed_samples']
    again=run_dataset(cfg,tmp_path,'run',resume=True)
    assert again['rejection_reasons']==final['rejection_reasons']


def test_budget_exhaustion_and_rejection_only_commits(tmp_path,monkeypatch):
    import xpookynet_slocc.dataset_pipeline as pipeline
    original=pipeline._generate
    def reject(job,seed,index,timing):
        result=list(original(job,seed,index,timing)); result[3]=False
        result[4]={'attempted':1,'rejected':1}; result[5]={'INJECTED':1}; result[6]=[{'reason':'INJECTED'}]
        return tuple(result)
    monkeypatch.setattr(pipeline,'_generate',reject)
    cfg=config(2); cfg['jobs']=cfg['jobs'][:1]
    m=run_dataset(cfg,tmp_path,'run')
    assert m['status']=='BUDGET_EXHAUSTED' and m['committed_samples']==0 and m['rejected_attempts']==4
    assert not list((tmp_path/'run').rglob('*.parquet'))
    assert run_dataset(cfg,tmp_path,'run',resume=True)['rejected_attempts']==4


def test_exploratory_stride_and_optional_fields(tmp_path):
    cfg=config(4); cfg['jobs']=cfg['jobs'][2:3]
    cfg['jobs'][0]['config'].update(topology_group='G0',controlled_gate_count=0)
    cfg['jobs'][0].update(start_index=5,index_step=3)
    run_dataset(cfg,tmp_path,'run')
    data=rows(tmp_path/'run')
    assert sorted(r['sample_index'] for r in data)==[5,8,11,14]
    assert all(r['attempt_index'] is None and r['basis_adaptation'] is None and r['target_slocc_class'] is None for r in data)


def test_manifest_committed_work_cannot_disappear(tmp_path):
    cfg=config(1); run_dataset(cfg,tmp_path,'run')
    commit=next((tmp_path/'run').rglob('*.commit.json'))
    entry=read_commit(commit)
    if entry['filename']: (commit.parent/entry['filename']).unlink()
    commit.unlink()
    with pytest.raises(StorageIntegrityError,match='MISSING_OR_CHANGED'): run_dataset(cfg,tmp_path,'run',resume=True)


def test_run_lock_and_invalid_configuration(tmp_path):
    cfg=config(1); root=tmp_path/'run'; root.mkdir()
    with exclusive_lock(root/'.run.lock'):
        with pytest.raises(StorageIntegrityError,match='LOCKED'): run_dataset(cfg,tmp_path,'run',resume=True)
    bad=deepcopy(cfg); bad['jobs'].append(deepcopy(bad['jobs'][0]))
    with pytest.raises(ValueError): run_dataset(bad,tmp_path,'bad',dry_run=True)
    with pytest.raises(ValueError): run_dataset(cfg,tmp_path,'../escape',dry_run=True)


def test_interruption_before_flush_regenerates(tmp_path,row):
    with pytest.raises(RuntimeError):
        with StreamingParquetWriter(tmp_path,dataset_schema(2),rows_per_batch=100) as writer:
            writer.write_record(row)
            raise RuntimeError('interruption')
    assert not list(tmp_path.glob('*.parquet'))
    with StreamingParquetWriter(tmp_path,dataset_schema(2)) as writer: writer.write_record(row)
    assert len(list(tmp_path.glob('*.parquet')))==1


def test_abrupt_process_exit_after_rename(tmp_path):
    import subprocess
    import sys
    cfg=config(2)
    config_path=tmp_path/'config.json'; config_path.write_text(json.dumps(cfg))
    script="""
import json, os, sys
from xpookynet_slocc.dataset_pipeline import run_dataset
config=json.load(open(sys.argv[1]))
def crash(stage):
    if stage=='after_shard_rename': os._exit(91)
run_dataset(config,sys.argv[2],'run',fault=crash)
"""
    result=subprocess.run([sys.executable,'-c',script,str(config_path),str(tmp_path/'abrupt')])
    assert result.returncode==91
    resumed=run_dataset(cfg,tmp_path/'abrupt','run',resume=True)
    normal=run_dataset(cfg,tmp_path/'normal','run')
    assert rows(tmp_path/'abrupt'/'run')==rows(tmp_path/'normal'/'run')
    assert resumed['attempts']==normal['attempts']


def test_certificate_digest_tampering(row):
    c=json.loads(row['classification_json']); c['certificate']['origin']='forged'
    row['classification_json']=canonical_json(c); row['certificate_json']=canonical_json(c['certificate'])
    with pytest.raises(RecordValidationError,match='CERTIFICATE_DIGEST'): validate_record(row)


def test_manifest_valid_json_tampering(tmp_path):
    cfg=config(1); run_dataset(cfg,tmp_path,'run')
    path=tmp_path/'run'/'manifest.json'; m=json.loads(path.read_text()); m['committed_samples']=999
    path.write_text(json.dumps(m))
    with pytest.raises(StorageIntegrityError,match='MANIFEST_DIGEST'): run_dataset(cfg,tmp_path,'run',resume=True)


def test_completed_resume_performs_no_generation(tmp_path,monkeypatch):
    import xpookynet_slocc.dataset_pipeline as pipeline
    cfg=config(1); first=run_dataset(cfg,tmp_path,'run')
    def forbidden(*args,**kwargs): raise AssertionError('Committed work regenerated')
    monkeypatch.setattr(pipeline,'_generate',forbidden)
    again=run_dataset(cfg,tmp_path,'run',resume=True)
    assert again['committed_samples']==first['committed_samples']


def test_split_assignment_integrity(row):
    row['split']='test' if row['split']!='test' else 'train'
    with pytest.raises(RecordValidationError,match='SPLIT_ASSIGNMENT'): validate_record(row)


def test_nondefault_split_policy_roundtrip(tmp_path):
    sample=generate_targeted_sample(TargetedSamplingConfig(2,'ENTANGLED'),1,1)
    row=adapt_sample(sample,run_id='r',state_group_id='lineage',split_proportions=(0,1,0))
    assert row['split']=='validation'
    with StreamingParquetWriter(tmp_path,dataset_schema(2)) as writer: writer.write_record(row)
    with StreamingParquetWriter(tmp_path,dataset_schema(2)): pass
