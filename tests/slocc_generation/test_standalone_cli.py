"""Release wrapper regression: scientific algorithms stay in existing modules."""
import json
from pathlib import Path
import pytest
from xpookynet_slocc.cli import main, load_config, resource_estimate
from xpookynet_slocc.dataset_inspection import verify_dataset
from xpookynet_slocc.parquet_writer import StorageIntegrityError
from xpookynet_slocc import __version__

EXAMPLES=Path(__file__).resolve().parents[2]/'src/xpookynet_slocc/examples'

@pytest.mark.parametrize('name',['exploratory_2q','exploratory_3q','eight_class_targeted','mixed_source'])
def test_examples_end_to_end(tmp_path,name,capsys):
    args=['--config',str(EXAMPLES/f'{name}.json'),'--output-dir',str(tmp_path),'--run-id','run']
    assert main(['generate',*args])==0
    result=verify_dataset(tmp_path/'run');assert result['status']=='PASS'
    assert main(['generate',*args])==1
    assert main(['resume',*args])==0
    assert main(['verify','--run-dir',str(tmp_path/'run')])==0
    assert main(['inspect','--run-dir',str(tmp_path/'run')])==0
    if 'targeted' in name or name=='mixed_source':assert len(result['classes'])==8

@pytest.mark.parametrize('command',[[],['generate'],['verify'],['export-csv']])
def test_missing_arguments(command):
    with pytest.raises(SystemExit) as exc:main(command)
    assert exc.value.code==2


def test_version_help(capsys):
    assert __version__=='1.0.0rc1'
    assert main(['version'])==0;assert json.loads(capsys.readouterr().out)['package_version']==__version__
    assert main(['help'])==0


def test_budget_fail_before_write(tmp_path,capsys):
    path=tmp_path/'config.json';cfg=load_config(EXAMPLES/'exploratory_2q.json');cfg['budget']['max_disk_bytes']=1
    path.write_text(json.dumps(cfg))
    assert main(['generate','--config',str(path),'--output-dir',str(tmp_path),'--run-id','run'])==1
    assert not (tmp_path/'run').exists()


def test_dry_run_and_unsafe_id(tmp_path,capsys):
    args=['--config',str(EXAMPLES/'exploratory_2q.json'),'--output-dir',str(tmp_path),'--run-id','run']
    assert main(['generate',*args,'--dry-run'])==0;assert not (tmp_path/'run').exists()
    args[-1]='../unsafe';assert main(['generate',*args])==1


def test_verify_corruption_and_no_mutation(tmp_path,capsys):
    from xpookynet_slocc.release_readiness import inventory
    args=['--config',str(EXAMPLES/'exploratory_2q.json'),'--output-dir',str(tmp_path),'--run-id','run']
    assert main(['generate',*args])==0
    before=inventory(tmp_path/'run');verify_dataset(tmp_path/'run');assert inventory(tmp_path/'run')==before
    shard=next((tmp_path/'run').rglob('*.parquet'))
    with shard.open('ab') as stream:stream.write(b'corrupt')
    assert main(['verify','--run-dir',str(tmp_path/'run')])==1


def test_checkpoint_resume(tmp_path,capsys):
    args=['--config',str(EXAMPLES/'mixed_source.json'),'--output-dir',str(tmp_path),'--run-id','run']
    assert main(['generate',*args,'--stop-after-commits','1'])==0
    assert main(['verify','--run-dir',str(tmp_path/'run')])==1
    assert main(['resume',*args])==0
    assert verify_dataset(tmp_path/'run')['status']=='PASS'


def test_bounded_csv(tmp_path,capsys):
    args=['--config',str(EXAMPLES/'exploratory_2q.json'),'--output-dir',str(tmp_path),'--run-id','run']
    assert main(['generate',*args])==0
    shard=next((tmp_path/'run').rglob('*.parquet'));out=tmp_path/'sample.csv'
    assert main(['export-csv','--shard',str(shard),'--output',str(out),'--max-rows','100'])==0
    assert main(['export-csv','--shard',str(shard),'--output',str(out),'--max-rows','100'])==1


def test_work_identity_tampering(tmp_path,capsys):
    from hashlib import sha256
    from xpookynet_slocc.random_generator import canonical_json
    from xpookynet_slocc.dataset_pipeline import publish_manifest
    args=['--config',str(EXAMPLES/'exploratory_2q.json'),'--output-dir',str(tmp_path),'--run-id','run']
    assert main(['generate',*args])==0
    root=tmp_path/'run';manifest=json.loads((root/'manifest.json').read_text());commit=root/manifest['commits'][0]['path']
    entry=json.loads(commit.read_text());entry['work_units'][0]['work_id']='forged'
    entry['entry_sha256']=sha256(canonical_json({k:v for k,v in entry.items() if k!='entry_sha256'}).encode()).hexdigest()
    commit.write_text(canonical_json(entry));manifest['commits'][0]['sha256']=entry['entry_sha256'];publish_manifest(root/'manifest.json',manifest)
    with pytest.raises(StorageIntegrityError,match='WORK_IDENTITY_MISMATCH'):verify_dataset(root)

@pytest.mark.parametrize('field,value',[('manifest_version','unknown'),('schema_version','unknown'),('observable_specifications',{})])
def test_manifest_scientific_versions(tmp_path,capsys,field,value):
    from xpookynet_slocc.dataset_pipeline import publish_manifest
    args=['--config',str(EXAMPLES/'exploratory_2q.json'),'--output-dir',str(tmp_path),'--run-id','run']
    assert main(['generate',*args])==0
    root=tmp_path/'run';manifest=json.loads((root/'manifest.json').read_text());manifest[field]=value;publish_manifest(root/'manifest.json',manifest)
    with pytest.raises(StorageIntegrityError):verify_dataset(root)
