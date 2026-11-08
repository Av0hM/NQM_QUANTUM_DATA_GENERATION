"""Assemble genuine executed RC evidence; never approves final release/publication."""
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import statistics
import subprocess
import tarfile
import zipfile
from xpookynet_slocc.dataset_pipeline import environment,validate_run_config
from xpookynet_slocc.release_readiness import inventory

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'releases/1.0.0rc1'
DATA=ROOT/'data/slocc_generation/phase8_2'


def result(name):
    text=(DATA/name).read_text();matches=re.findall(r'\d+ passed in [\d.]+s',text)
    if not matches:raise RuntimeError('No passing result: '+name)
    return matches[-1]


def main():
    pilot=json.loads((ROOT/'datasets/slocc/standalone_1_0_0rc1_release/report.json').read_text())
    prior=json.loads((ROOT/'docs/slocc_phase7_benchmark.json').read_text())
    old=json.loads((ROOT/'docs/slocc_phase8_1_review.json').read_text())
    unchanged=inventory(ROOT/old['candidate'])==old['original_inventory']
    scientific_modified=[]
    frozen=ROOT/'data/slocc_generation/phase8-final-source/xpookynet_slocc'
    for path in frozen.glob('*.py'):
        if path.name!='__init__.py' and path.read_bytes()!=(ROOT/'src/xpookynet_slocc'/path.name).read_bytes():scientific_modified.append(path.name)
    assert unchanged and not scientific_modified
    assert environment()==pilot['environment']
    assert validate_run_config(prior['optimized']['runs'][0]['configuration'])==pilot['configuration']['generation']
    sibling=subprocess.check_output(['git','-C',str(ROOT.parent/'xpookynet'),'status','--porcelain'],text=True)
    assert not sibling
    notebook_log=(DATA/'installed_notebooks.log').read_text()
    notebook_count=len(re.findall(r'^PASS .*ipynb',notebook_log,re.M));assert notebook_count==12
    verification=json.loads((DATA/'frozen_verification.json').read_text());assert verification['status']=='PASS'
    experiments=pilot['experiments'];assert pilot['logical_and_audit_equality']
    for e in experiments.values():assert e['accepted']==2737 and e['rejected']==63 and len(e['class_counts'])==8
    current=statistics.median(experiments[k]['timings']['end_to_end_seconds'] for k in 'AC')
    system={'os':platform.platform(),'python':platform.python_version(), 'cpu':next((l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),'unknown')}
    report={'version':'1.0.0rc1','assessment':'WARN','technical_status':'PASS','final_release_approved':False,
        'production_authorized':False,'public_publication_authorized':False,
        'source_environment':environment(),'system':system,
        'baseline_tests':result('baseline.log'),'source_tests':result('tests.log'),
        'installed_tests':result('installed_tests.log'),'sdist_tests':result('sdist_tests.log'),
        'api_examples':(DATA/'api_examples.log').read_text().strip(),
        'notebook_python_cells':notebook_count,'jupyter_transport':'UNVERIFIED: socket creation denied by sandbox (PermissionError)',
        'build':{'backend':'setuptools','frontend':'build 1.5.1 from preinstalled local Conda','method':'PEP517 build --no-isolation; wheel built from sdist','sdist_test_scope':'Historical Phase 8.1 review tests are checkout-only; frozen audit evidence excluded.'},
        'installation':{'wheel_installed':True,'source_import_shortcuts':False,'installed_module':'isolated-venv/lib/python3.14/site-packages/xpookynet_slocc/__init__.py',
            'dependency_resolution':'UNVERIFIED: network DNS denied; reference dependency files copied offline into new venv, excluding source .pth hooks','pip_check':'passed'},
        'frozen_candidate_unchanged':unchanged,'frozen_candidate_verified_rows':verification['verified_rows'],
        'scientific_modules_modified':scientific_modified,'sibling_checkout_clean':not sibling,
        'pilot_configuration':pilot['configuration'],'pilot_relative_path':'datasets/slocc/standalone_1_0_0rc1_release',
        'experiments':experiments,'logical_and_audit_equality':True,
        'performance_comparison':{'same_normalized_configuration':True,'historical_phase7_reference_median_seconds':prior['baseline']['median_seconds'],
            'historical_phase7_optimized_median_seconds':prior['optimized']['median_seconds'],
            'current_uninterrupted_pipeline_median_seconds':current,'current_uninterrupted_repetitions':2,
            'ratio_to_historical_optimized':current/prior['optimized']['median_seconds'],
            'interpretation':'Historical same-machine reference, not a contemporaneous controlled speedup study. Wall timings include CLI startup; internal pipeline timings do not. Targeted generator/classification/certificates/observables remain a combined timing.'},
        'limitations':['Scientific and evaluation policy approvals pending','License decision pending','Only Linux/Python 3.14 reference versions tested','Fresh dependency-resolution installation unavailable','Actual Jupyter kernel transport unavailable','Million-scale recovery and audit scratch uncalibrated','Approximate duplicate search and restricted families unchanged'],
        'recovery':'Installed CLI checkpoint/resume plus completed resume matched full logical/audit hashes. Full suite additionally executes established abrupt-process-exit, before/after rename, manifest, corruption and rejection/quota regressions.'}
    (ROOT/'docs/standalone/release_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    decision_path=ROOT/'docs/standalone/release_decision.json';decision=json.loads(decision_path.read_text())
    for item in decision['items']:
        if item['id']=='technical_gates':item.update(status='Resolved',finding='Mandatory executed technical checks passed; see release_validation.json. Unexecuted platform/dependency-resolution/Jupyter checks remain explicitly limited.')
    decision_path.write_text(json.dumps(decision,indent=2)+'\n')
    summary=['# Standalone release validation — 1.0.0rc1','',
        '**Technical PASS; release assessment WARN.** No final-release, production or public-publication approval is inferred.','',
        f"Baseline: {report['baseline_tests']}. Source: {report['source_tests']}. Installed imports: {report['installed_tests']}. Extracted sdist: {report['sdist_tests']}. All 12 notebooks passed installed-package Python-cell execution. Actual kernel transport was denied by sandbox sockets.",'',
        'Both build formats succeeded offline using existing build tooling. The wheel was installed with pip into an isolated venv and tested from /tmp without PYTHONPATH. Validated dependencies were copied offline; pip check passed. Fresh dependency resolution is unverified. The historical approval-evidence test module is not redistributed in the sdist; all original tests remain executed in the research checkout.','',
        f"Source digest: `{report['source_environment']['source_sha256']}`. Frozen candidate: {verification['verified_rows']} records verified read-only; all file hashes unchanged. The sibling checkout is clean. Scientific modules are byte-identical to the frozen source; only package __init__ gains version/docstring metadata.",'',
        '| History | Accepted | Rejected | Generation wall s | Internal pipeline s | Completed resume s | Parquet bytes | Total bytes | Child-process high-water MiB |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key,e in experiments.items():summary.append(f"| {key} | {e['accepted']} | {e['rejected']} | {e['generation_wall_seconds']:.3f} | {e['timings']['end_to_end_seconds']:.3f} | {e['completed_resume_seconds']:.3f} | {e['parquet_bytes']} | {e['disk_bytes']} | {e['child_process_peak_rss_mib_high_water']:.2f} |")
    summary += ['', 'B internal timing covers its resume invocation; wall time includes interruption plus resume. RSS is a child-process high-water mark that can include verification/audit, not retained live heap. Generation/classification/Pauli/adapter/writer stage timings are in JSON; targeted stages are combined.','',
        f"A/B/C full logical hashes, certificates, gates, parameters, labels, Pauli vectors, splits, rejected work and complete audits match. The 800 targeted rows include 100 per class and 50 per W family. Exploratory acceptance is 990 2Q and 947 3Q, with 63 total rejections. No replicas are counted as extra training data.",'',
        f"Uninterrupted pipeline median {current:.3f} s versus historical Phase 7 optimized {prior['optimized']['median_seconds']:.3f} s ({current/prior['optimized']['median_seconds']:.3f}× runtime); historical unoptimized {prior['baseline']['median_seconds']:.3f} s. Same normalized configuration, two current repetitions versus three historical. No major regression or new acceleration claim. Current A throughput: {experiments['A']['accepted_per_second']:.2f} accepted/s including CLI startup.",'',
        'Retained scientific WARN items: nearby independent cross-split states, incomplete duplicate search, restricted GHZ/W families, provenance shortcut risk, and unmeasured million-scale audit/recovery. Feature inputs remain observed values and masks, not labels/provenance/hidden references. Professor approval, licensing decision and separate production specification/authorization remain pending.','',
        'Files: pyproject/MANIFEST/README; package __init__, cli.py, dataset_inspection.py; four packaged JSON examples; standalone CLI tests; installed-release validator/finalizer scripts; twelve notebook import bootstraps; developer guide appendix; standalone user/API/scientific/reproducibility/decision/card/validation documents. Existing scientific and durability modules were not redesigned.','',
        'Preliminary engineering pilots are retained separately as development evidence. Only standalone_1_0_0rc1_release is the final installed-package validation pilot. No dataset is included in the release artifacts.']
    (ROOT/'docs/standalone/release_validation.md').write_text('\n'.join(summary)+'\n')
    print(report['source_tests'],report['installed_tests'],report['sdist_tests'])

if __name__=='__main__':main()
