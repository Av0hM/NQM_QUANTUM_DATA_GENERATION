"""Provenance, Git fingerprinting and field-level audit diagnostics."""
import json
import sqlite3
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest
from qiskit.quantum_info import Statevector

from xpookynet_slocc.dataset_pipeline import environment, git_provenance, source_digest
from xpookynet_slocc.release_specification import make_release, validate_release
from xpookynet_slocc.scientific_audit import audit_dataset, quality_gates
from xpookynet_slocc.dataset_schema import CLASSES
from xpookynet_slocc.random_generator import SamplingConfig
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig
from xpookynet_slocc.dataset_pipeline import run_dataset


def small_jobs():
    jobs = []
    for n, labels in CLASSES.items():
        for label in sorted(labels):
            jobs.append(dict(job_id=label, engine='targeted',
                             config=TargetedSamplingConfig(n, label).to_record(),
                             count=1, start_index=0, max_requests=3))
    for n in (2, 3):
        jobs.append(dict(job_id=f'e{n}', engine='exploratory',
                         config=SamplingConfig(n).to_record(), count=3,
                         start_index=0, max_requests=3))
    return jobs


def small_spec(tmp_path):
    return make_release(dict(master_seed=123, jobs=small_jobs(),
                             rows_per_batch=2, rows_per_shard=2, row_group_size=2,
                             split_proportions=[0.8, 0.1, 0.1],
                             execution_backend={'statevector_backend': 'qiskit',
                                                'observables_backend': 'bitmask'}))


def test_git_provenance_detects_repo():
    result = git_provenance()
    assert result['code_revision'] == 'fbf61cd7ce9f4faee1c0002ee75a9aba2f1ac266'
    assert result['code_revision_note'].startswith('HEAD fbf61cd7')
    assert result['git_dirty'] is True
    assert '.gitignore' in result['git_tracked_modified']


def test_git_provenance_records_dirty_explicitly():
    result = git_provenance()
    assert isinstance(result['git_tracked_modified'], list)
    assert isinstance(result['git_untracked'], list)
    assert 'git_dirty' in result


def test_git_provenance_no_repo(monkeypatch):
    import xpookynet_slocc.dataset_pipeline as module
    monkeypatch.setattr(module, '_git_repo_root', lambda: None)
    result = git_provenance()
    assert result['code_revision'] is None
    assert result['code_revision_note'] == 'no Git repository detected at the source tree'
    assert result['git_dirty'] is False
    assert result['git_tracked_modified'] == []
    assert result['git_untracked'] == []


def test_git_provenance_head_unavailable(monkeypatch):
    import xpookynet_slocc.dataset_pipeline as module
    monkeypatch.setattr(module, '_git_repo_root', lambda: Path('/tmp'))
    def fake_run(args, cwd):
        class R:
            returncode = 1
            stdout = ''
        return R()
    monkeypatch.setattr(module, '_git_run', fake_run)
    result = git_provenance()
    assert result['code_revision'] is None
    assert 'HEAD revision unavailable' in result['code_revision_note']


def test_source_digest_deterministic_and_matches_environment():
    a = source_digest(); b = source_digest()
    assert a == b and len(a) == 64
    env = environment()
    assert env['source_sha256'] == a
    assert env['software_version'] == 'slocc_storage_v1'
    assert set(env) >= {'python', 'numpy', 'qiskit', 'pyarrow',
                        'source_sha256', 'software_version',
                        'code_revision', 'code_revision_note',
                        'git_dirty', 'git_tracked_modified', 'git_untracked'}


def test_environment_stable_across_calls():
    assert environment() == environment()


def _manifest_env(overrides=None):
    env = {'code_revision': None,
           'code_revision_note': 'Active research workspace is not a Git checkout',
           'numpy': '2.5.4', 'pyarrow': '26.0.1', 'python': '3.14.8',
           'qiskit': '2.6.1', 'software_version': 'slocc_storage_v1',
           'source_sha256': source_digest()}
    if overrides:
        env.update(overrides)
    return env


def test_provenance_legacy_manifest_matches_legacy_spec():
    failures = []; warnings = []
    env = _manifest_env()
    spec_prov = deepcopy(env)
    from xpookynet_slocc.scientific_audit import _validate_provenance
    _validate_provenance(env, spec_prov, failures, warnings)
    assert failures == [], failures
    assert 'DIRTY_WORKING_TREE' not in warnings


def test_provenance_source_mismatch_actionable():
    failures = []; warnings = []
    env = _manifest_env()
    spec_prov = deepcopy(env); spec_prov['source_sha256'] = '0' * 64
    from xpookynet_slocc.scientific_audit import _validate_provenance
    _validate_provenance(env, spec_prov, failures, warnings)
    assert any('RELEASE_SOURCE_MISMATCH:source_sha256' in f for f in failures), failures
    assert any('expected=' in f and 'actual=' in f for f in failures), failures


def test_provenance_dependency_mismatch_actionable():
    failures = []; warnings = []
    env = _manifest_env()
    spec_prov = deepcopy(env); spec_prov['numpy'] = '9.9.9'
    from xpookynet_slocc.scientific_audit import _validate_provenance
    _validate_provenance(env, spec_prov, failures, warnings)
    assert any('RELEASE_DEPENDENCY_MISMATCH:numpy' in f for f in failures), failures


def test_provenance_git_revision_mismatch_actionable():
    failures = []; warnings = []
    env = _manifest_env()
    spec_prov = deepcopy(env); spec_prov['code_revision'] = 'deadbeef'
    from xpookynet_slocc.scientific_audit import _validate_provenance
    _validate_provenance(env, spec_prov, failures, warnings)
    assert any('RELEASE_GIT_REVISION_MISMATCH:code_revision' in f for f in failures), failures


def test_provenance_missing_field_never_silently_passes():
    failures = []; warnings = []
    env = _manifest_env()
    spec_prov = deepcopy(env); del spec_prov['source_sha256']
    from xpookynet_slocc.scientific_audit import _validate_provenance
    _validate_provenance(env, spec_prov, failures, warnings)
    assert any('MISSING_PROVENANCE_FIELD:source_sha256' in f for f in failures), failures


def test_provenance_dirty_tree_warning():
    failures = []; warnings = []
    env = _manifest_env(); env['git_dirty'] = True
    spec_prov = deepcopy(env)
    from xpookynet_slocc.scientific_audit import _validate_provenance
    _validate_provenance(env, spec_prov, failures, warnings)
    assert failures == [], failures
    assert 'DIRTY_WORKING_TREE' in warnings


def test_provenance_format_drift_legacy_manifest_vs_git_spec():
    failures = []; warnings = []
    env = _manifest_env()  # legacy: no git_dirty
    spec_prov = deepcopy(env); spec_prov['git_dirty'] = False
    from xpookynet_slocc.scientific_audit import _validate_provenance
    _validate_provenance(env, spec_prov, failures, warnings)
    # git_dirty present in spec but missing in manifest -> format drift flagged
    assert any('MISSING_PROVENANCE_FIELD:git_dirty' in f for f in failures), failures


def test_make_release_provenance_is_current_environment(tmp_path):
    spec = small_spec(tmp_path)
    prov = spec['provenance']
    assert prov['source_sha256'] == source_digest()
    assert prov['code_revision'] == git_provenance()['code_revision']


def test_end_to_end_audit_provenance_clean(tmp_path):
    spec = small_spec(tmp_path)
    run_dataset(spec['generation'], tmp_path / 'run', 'pilot')
    report = audit_dataset(tmp_path / 'run' / 'pilot', spec)
    codes = set(report['quality']['failures'])
    assert 'RELEASE_SOURCE_MISMATCH' not in codes, report['quality']
    assert 'RELEASE_ENVIRONMENT_MISMATCH' not in codes, report['quality']
    assert 'RELEASE_DEPENDENCY_MISMATCH' not in codes, report['quality']
    assert 'MISSING_PROVENANCE_FIELD' not in str(report['quality']), report['quality']


def test_tampered_source_digest_audit_fails(tmp_path):
    spec = small_spec(tmp_path)
    run_dataset(spec['generation'], tmp_path / 'run', 'pilot')
    root = tmp_path / 'run' / 'pilot'
    manifest = json.loads((root / 'manifest.json').read_text())
    manifest['environment'] = dict(manifest['environment'], source_sha256='0' * 64)
    (root / 'manifest.json').write_text(json.dumps(manifest))
    report = audit_dataset(root, spec)
    assert any('RELEASE_SOURCE_MISMATCH' in f for f in report['quality']['failures']), report['quality']


def test_quality_gates_statuses():
    assert quality_gates([], [])['status'] == 'PASS'
    assert quality_gates([], ['x'])['status'] == 'WARN'
    assert quality_gates(['x'], [])['status'] == 'FAIL'
