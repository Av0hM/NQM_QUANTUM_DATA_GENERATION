"""Additive review primitives. Never changes generator policies or stored splits."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import math
import numpy as np
import pyarrow.parquet as pq
from qiskit.quantum_info import Statevector
from .duplicate_audit import pauli_fidelity
from .gates import Gate, circuit_from_gates
from .observables import compute_pauli_expectations


def iter_records(root):
    for path in sorted(Path(root).glob('*/*q/*.parquet')):
        for batch in pq.ParquetFile(path).iter_batches(batch_size=32):
            yield from batch.to_pylist()


def inventory(root) -> dict[str, str]:
    """Hash all existing files, including catalogs, without opening SQLite writable."""
    result = {}
    for path in sorted(Path(root).rglob('*')):
        if path.is_file():
            digest = sha256()
            with path.open('rb') as handle:
                for chunk in iter(lambda: handle.read(1024*1024), b''): digest.update(chunk)
            result[str(path.relative_to(root))] = digest.hexdigest()
    return result


def review_pair(left: dict, right: dict, policy: dict) -> dict:
    if left['n_qubits'] != right['n_qubits'] or left['observable_ordering_version'] != right['observable_ordering_version']:
        raise ValueError('INCOMPATIBLE_PAIR')
    n = left['n_qubits']; states = []; errors = []
    for row in (left, right):
        state = Statevector.from_instruction(circuit_from_gates(n, [Gate(**op) for op in row['ordered_gate_sequence']]))
        states.append(state.data)
        ref = compute_pauli_expectations(state).expectations
        errors.append(float(np.max(np.abs(ref - row['pauli_expectations']))))
    f = pauli_fidelity(left['pauli_expectations'], right['pauli_expectations'], n, left['observable_ordering_version'])
    overlap = float(abs(np.vdot(*states))**2)
    same_lineage = bool(left.get('state_group_id') and left['state_group_id'] == right.get('state_group_id'))
    same_identity = left['sample_id'] == right['sample_id']
    unresolved = max(errors + [abs(f-overlap)]) > policy['replay_absolute_tolerance']
    kind = ('D_UNRESOLVED' if unresolved else 'A_NUMERICAL_IDENTITY' if f >= 1-policy['identity_infidelity_tolerance']
            else 'B_KNOWN_LINEAGE' if same_lineage or same_identity else 'C_INDEPENDENT_SAMPLING_NEIGHBORS')
    return {'ids': [left['sample_id'], right['sample_id']], 'pauli_fidelity': f,
            'statevector_overlap_squared': overlap, 'fidelity_residual': abs(f-overlap),
            'replayed_pauli_max_errors': errors, 'interpretation': kind,
            'shared_explicit_lineage': same_lineage, 'same_sample_identity': same_identity,
            'cross_split': left['split'] != right['split'],
            'independence_limit': 'Distinct deterministic sample identities and no declared shared lineage; not a proof of statistical independence or exhaustive ancestry.',
            'records': [left, right]}


def evaluation_assignment(row: dict, protocol: dict) -> str:
    """Return proposed role only; never edit original row or its split."""
    if protocol.get('version') != 'slocc_evaluation_v1': raise ValueError('INVALID_EVALUATION_VERSION')
    mode = protocol['mode']
    if mode == 'held_out_states': return row['split']
    if mode == 'held_out_family':
        if not protocol.get('held_out_families'): raise ValueError('EMPTY_FAMILY_HOLDOUT')
        if row.get('preparation_family') in protocol['held_out_families']: return 'test'
        return 'validation' if row['split'] == 'validation' else 'train'
    if mode == 'domain_transfer':
        engine = protocol.get('training_engine')
        if engine not in ('exploratory', 'targeted'): raise ValueError('INVALID_TRAINING_ENGINE')
        if row['generator_engine'] != engine: return 'test'
        return 'validation' if row['split'] == 'validation' else 'train'
    raise ValueError('INVALID_EVALUATION_MODE')


def production_budget(*, bytes_per_record: float, acceptance: float, records_per_second: float,
                      targeted: int = 800000, exploratory_requests: int = 206665,
                      rows_per_shard: int = 1000, max_attempts: int = 3000000) -> dict:
    if not (all(math.isfinite(v) for v in (bytes_per_record, acceptance, records_per_second)) and bytes_per_record > 0 and 0 < acceptance <= 1 and records_per_second > 0): raise ValueError('INVALID_ESTIMATE')
    if any(type(x) is not int or x <= 0 for x in (targeted, exploratory_requests, rows_per_shard, max_attempts)):
        raise ValueError('INVALID_LIMIT')
    if max_attempts < targeted + exploratory_requests: raise ValueError('INSUFFICIENT_ATTEMPT_BUDGET')
    accepted = targeted + acceptance * exploratory_requests
    payload = accepted * bytes_per_record
    temporary = 4 * rows_per_shard * bytes_per_record * 2
    # Planning bounds, not measurements: doubled payload, 4KiB/attempt, audit scratch.
    operational = max_attempts * 4096 + math.ceil(accepted / rows_per_shard) * 2048
    upper = 2 * payload + temporary + operational + 10e9
    return {'expected_accepted': accepted, 'expected_exploratory_rejections': exploratory_requests*(1-acceptance),
            'expected_attempts_no_target_retries': targeted+exploratory_requests, 'maximum_attempts': max_attempts,
            'compressed_payload_bytes': payload, 'temporary_bytes_bound': temporary,
            'journal_index_manifest_bound_bytes': operational, 'audit_scratch_allowance_bytes': 10e9,
            'conservative_working_bytes': upper, 'working_budget_bytes': 40e9, 'free_reserve_bytes': 5e9,
            'working_budget_sufficient_under_assumptions': upper <= 40e9,
            'estimated_shards_lower_bound': math.ceil(accepted/rows_per_shard),
            'generation_hours_range': [accepted/records_per_second/3600, 3*accepted/records_per_second/3600],
            'limitations': 'No upper guarantee for audit scratch or recovery time. Per-partition partial shards add to lower bound. Runtime excludes audit and uncalibrated catalog growth.'}


def decision(failures: list[str], warnings: list[str]) -> dict:
    return {'status': 'FAIL' if failures else 'WARN' if warnings else 'PASS',
            'failures': sorted(set(failures)), 'warnings': sorted(set(warnings)),
            'production_authorized': False}


def assess_evidence(evidence: dict[str, bool], warnings: list[str]) -> dict:
    """Fail closed when required independent checks are absent or unsuccessful."""
    required = {'scientific_integrity': 'SCIENTIFIC_INTEGRITY',
                'storage_integrity': 'STORAGE_INTEGRITY', 'reproducibility': 'REPRODUCIBILITY',
                'no_known_cross_split_identity': 'KNOWN_CROSS_SPLIT_IDENTITY',
                'known_lineage_preserved': 'KNOWN_LINEAGE_CROSS_SPLIT',
                'required_classes_present': 'MISSING_CLASS',
                'crash_regressions_passed': 'CRASH_REGRESSION',
                'feature_leakage_tests_passed': 'TARGET_LEAKAGE'}
    return decision([reason for key, reason in required.items() if evidence.get(key) is not True], warnings)


def evaluation_lineage_violations(rows, protocol: dict) -> list[str]:
    """Small proposal validation. Explicit lineage only; never infers ancestry.

    Caller must bound rows (use disk-backed grouping for production-size proposals).
    """
    groups = {}
    violations = set()
    for row in rows:
        group = row.get('state_group_id')
        if group:
            role = evaluation_assignment(row, protocol)
            if group in groups and groups[group] != role: violations.add(group)
            groups[group] = role
    return sorted(violations)


def targeted_class_coverage(class_counts: dict[str, int]) -> bool:
    """Audit counts are keyed engine/system/class, not one entry per class."""
    from .dataset_schema import CLASSES
    return all(class_counts.get(f'targeted/{n}q/{label}', 0) > 0
               for n, labels in CLASSES.items() for label in labels)
