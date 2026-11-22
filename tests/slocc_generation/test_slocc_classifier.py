"""Analytical fixtures, independent reduced-state/CKW checks, and rejection tests."""
import json
from dataclasses import replace
from itertools import permutations
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, partial_trace, concurrence as qiskit_concurrence

from xpookynet_slocc import Gate
from xpookynet_slocc.classification_policy import DEFAULT_POLICY, ClassificationPolicy
from xpookynet_slocc.classification_certificates import ReferenceCertificate
from xpookynet_slocc.slocc_classifier import classify_pure_state, classify_generated_sample
from xpookynet_slocc.slocc_invariants import coefficient_matrix, three_tangle
from xpookynet_slocc.random_generator import SamplingConfig, generate_sample


def vector(n, entries):
    a = np.zeros(2**n, complex)
    for i, value in entries.items():
        a[i] = value
    return a / np.linalg.norm(a)


def references():
    cases = [("SEPARABLE", vector(2, {0: 1})),
             ("SEPARABLE", np.ones(4, complex)/2),
             ("ENTANGLED", vector(2, {0: 1, 3: 1})),
             ("ENTANGLED", vector(2, {1: 1, 2: -1j})),
             ("ENTANGLED", vector(2, {0: 2, 3: 1j})),
             ("FULLY_SEPARABLE", vector(3, {0: 1})),
             ("FULLY_SEPARABLE", np.ones(8, complex)/np.sqrt(8)),
             ("GHZ", vector(3, {0: 1, 7: 1})),
             ("GHZ", vector(3, {0: 2, 7: 1j})),
             ("W", vector(3, {1: 1, 2: 1, 4: 1})),
             ("W", vector(3, {1: 1j, 2: 2, 4: -3})),
             ("W", vector(3, {0: 2j, 1: 1, 2: 2, 4: 3}))]
    for q in range(3):
        pair = [k for k in range(3) if k != q]
        cases.append((f"BISEPARABLE_Q{q}", vector(3, {0: 1, (1<<pair[0])+(1<<pair[1]): 1j})))
    return cases


@pytest.mark.parametrize("label,a", references())
def test_all_classes(label, a):
    cert = ReferenceCertificate(tuple(a), origin="analytical fixture in test_all_classes")
    result = classify_pure_state(a, certificate=cert)
    assert result.validation_status == "ACCEPTED", result
    assert result.verified_slocc_class == label
    assert result.provisional_class is None
    assert result.rejection_reason is None
    assert json.loads(json.dumps(result.to_record(), allow_nan=False)) == result.to_record()
    assert result.diagnostics["normalization_action"] == "NONE"
    if a.size == 4:
        assert result.concurrence == pytest.approx(qiskit_concurrence(Statevector(a)), abs=1e-12)
        assert result.concurrence == pytest.approx(result.diagnostics["schmidt_concurrence"], abs=1e-12)
    else:
        assert result.three_tangle == pytest.approx(0 if label != "GHZ" else (1 if abs(a[0]) == abs(a[7]) else .64), abs=1e-12)
        for q, singular in enumerate(result.schmidt_singular_values):
            rho = partial_trace(Statevector(a), [k for k in range(3) if k != q]).data
            np.testing.assert_allclose(np.sort(np.linalg.eigvalsh(rho)), np.sort(np.square(singular)), atol=1e-12)


@pytest.mark.parametrize("label,a", references())
@pytest.mark.parametrize("seed", [3, 19, 88])
def test_local_unitary_and_global_phase(label, a, seed):
    rng = np.random.default_rng(seed)
    n = 2 if len(a) == 4 else 3
    operations = tuple(Gate("R"+axis, float(rng.uniform(-6, 6)), q, n)
                       for q in range(n) for axis in "XYZ")
    phase = float(rng.uniform(-np.pi, np.pi))
    cert = ReferenceCertificate(tuple(a), operations, phase, "reference and independently replayed local unitaries")
    qc = QuantumCircuit(n)
    for op in operations:
        getattr(qc, op.name.lower())(op.angle, op.target)
    independent = Statevector(a).evolve(qc).data * np.exp(1j*phase)
    np.testing.assert_array_equal(cert.replay().data, independent)
    result = classify_pure_state(independent, certificate=cert)
    assert result.verified_slocc_class == label, result
    base = classify_pure_state(a, certificate=ReferenceCertificate(tuple(a)))
    if n == 2:
        assert result.concurrence == pytest.approx(base.concurrence, abs=1e-12)
    else:
        assert result.three_tangle == pytest.approx(base.three_tangle, abs=1e-12)


@pytest.mark.parametrize("q", range(3))
@pytest.mark.parametrize("permutation", list(permutations(range(3))))
def test_permuted_biseparable_indices(q, permutation):
    pair = [k for k in range(3) if k != q]
    a = vector(3, {0: 1, sum(1<<k for k in pair): 1})
    b = np.zeros(8, complex)
    for index, value in enumerate(a):
        new_index = sum(((index >> old) & 1) << permutation[old] for old in range(3))
        b[new_index] = value
    result = classify_pure_state(b, certificate=ReferenceCertificate(tuple(b)))
    assert result.verified_slocc_class == f"BISEPARABLE_Q{permutation[q]}"


@pytest.mark.parametrize("seed", range(8))
def test_ckw_independent_of_polynomial(seed):
    rng = np.random.default_rng(seed)
    a = rng.normal(size=8) + 1j*rng.normal(size=8)
    a /= np.linalg.norm(a)
    # CKW: 4 det(rho_q0) - C(q0,q1)^2 - C(q0,q2)^2.
    rho0 = partial_trace(Statevector(a), [1, 2]).data
    c01 = qiskit_concurrence(partial_trace(Statevector(a), [2]))
    c02 = qiskit_concurrence(partial_trace(Statevector(a), [1]))
    ckw = 4*np.linalg.det(rho0).real - c01**2 - c02**2
    assert three_tangle(a) == pytest.approx(ckw, abs=2e-7)


@pytest.mark.parametrize("label,a", references())
def test_ckw_known_states(label, a):
    if len(a) != 8:
        return
    rho0 = partial_trace(Statevector(a), [1, 2]).data
    ckw = 4*np.linalg.det(rho0).real - sum(qiskit_concurrence(partial_trace(Statevector(a), [q]))**2 for q in (1, 2))
    assert three_tangle(a) == pytest.approx(ckw, abs=2e-7)


@pytest.mark.parametrize("a,reason", [
    (np.zeros(4, complex), "INVALID_NORM"), (np.ones(4, complex), "INVALID_NORM"),
    (np.eye(4, dtype=complex)/4, "INVALID_DIMENSION"), (np.ones((4,1)), "INVALID_DIMENSION"),
    (np.ones(16), "INVALID_DIMENSION"), (np.array([np.nan,0,0,0]), "NONFINITE_AMPLITUDE"),
    (np.array([1j*np.inf,0,0,0]), "NONFINITE_AMPLITUDE"), (np.array([1e308,0,0,0]), "INVALID_NORM"),
    (np.array(['1','0','0','0']), "INVALID_AMPLITUDE_TYPE"), ([1,0,0,0], "INVALID_INPUT_TYPE")])
def test_invalid(a, reason):
    result = classify_pure_state(a)
    assert result.validation_status == "REJECTED_INVALID"
    assert result.rejection_reason == reason
    assert result.verified_slocc_class is None
    json.dumps(result.to_record(), allow_nan=False)


@pytest.mark.parametrize("amplitude", [0, 1e-16, 1e-12, 1e-10, 1e-9])
def test_near_zero_concurrence_not_certified(amplitude):
    a = vector(2, {0: 1, 3: amplitude})
    result = classify_pure_state(a)
    assert result.validation_status == "REJECTED_AMBIGUOUS"
    assert result.rejection_reason == "CONCURRENCE_UNRESOLVED"
    assert result.verified_slocc_class is None


@pytest.mark.parametrize("amplitude,reason", [(1e-14,"SCHMIDT_RANK_UNRESOLVED"),
                                              (1e-9,"SCHMIDT_RANK_UNRESOLVED"),
                                              (1e-7,"THREE_TANGLE_UNRESOLVED")])
def test_small_nonzero_ghz_never_w(amplitude, reason):
    a = vector(3, {0: 1, 7: amplitude})
    for cert in (None, ReferenceCertificate(tuple(a))):
        result = classify_pure_state(a, certificate=cert)
        assert result.validation_status == "REJECTED_AMBIGUOUS"
        assert result.rejection_reason == reason
        assert result.verified_slocc_class is None


def test_w_requires_certificate_and_no_approximate_binding():
    a = vector(3, {1: 1, 2: 1, 4: 1})
    cert = ReferenceCertificate(tuple(a))
    result = classify_pure_state(a)
    assert result.rejection_reason == "THREE_TANGLE_UNRESOLVED"
    assert result.provisional_class == "W"
    assert classify_pure_state(a, certificate=cert).verified_slocc_class == "W"
    b = a.copy()
    b[7] = 1e-16  # arbitrarily nearby GHZ; norm difference rounds away
    assert classify_pure_state(b, certificate=cert).rejection_reason == "INVALID_CERTIFICATE"
    assert classify_pure_state(b, certificate=ReferenceCertificate(tuple(b))).verified_slocc_class != "W"
    assert classify_pure_state(a, certificate="target=W").rejection_reason == "INVALID_CERTIFICATE"
    bad = ReferenceCertificate(tuple(a), (Gate("CRX", .5, 1, 3, 0),))
    assert classify_pure_state(a, certificate=bad).rejection_reason == "INVALID_CERTIFICATE"


def test_no_normalization_and_guard_policy():
    a = vector(2, {0: 1, 3: 1}) * (1+1e-14)
    before = a.copy()
    result = classify_pure_state(a)
    assert result.verified_slocc_class == "ENTANGLED"
    assert result.diagnostics["norm_squared"] != 1
    np.testing.assert_array_equal(a, before)
    with pytest.raises(ValueError):
        ClassificationPolicy(tangle_nonzero_margin=1e-20)
    with pytest.raises(ValueError):
        ClassificationPolicy(normalization_tolerance=float('nan'))
    with pytest.raises(ValueError):
        coefficient_matrix(np.ones(8), 3)


@pytest.mark.parametrize("n,group", [(2,"G0"),(2,"G1"),(2,"G3"),(3,"G0"),(3,"G1"),(3,"G2"),(3,"G3")])
def test_phase2_enrichment_without_mutation(n, group):
    sample = generate_sample(SamplingConfig(n, group, 6, 0 if group == "G0" else 4), 20261107, 8)
    before = json.dumps(sample.record, sort_keys=True)
    state_before = sample.statevector.data.copy()
    circuit_before = sample.circuit.copy()
    result, enriched = classify_generated_sample(sample, enrich=True)
    assert result.certificate["status"] == "VALIDATED"
    assert result.validation_status != "REJECTED_INVALID"
    assert enriched["sample_id"] == sample.record["sample_id"]
    assert json.dumps(sample.record, sort_keys=True) == before
    np.testing.assert_array_equal(state_before, sample.statevector.data)
    assert sample.circuit == circuit_before
    if group == "G0":
        assert result.verified_slocc_class == ("SEPARABLE" if n == 2 else "FULLY_SEPARABLE")
    # Topology strings cannot override a verified physical construction.
    sample.record["topology_group"] = "GHZ"
    assert classify_generated_sample(sample).verified_slocc_class == result.verified_slocc_class


def test_inconsistent_patterns_report_failure(monkeypatch):
    import xpookynet_slocc.slocc_classifier as module
    a = vector(3, {0: 1})
    monkeypatch.setattr(module, 'validate_certificate', lambda *args: ({"status":"VALIDATED"}, [True,True,False], True))
    monkeypatch.setattr(module, 'schmidt_singular_values', lambda a: [[1.,0.],[1.,0.],[np.sqrt(.5),np.sqrt(.5)]])
    result = module.classify_pure_state(a, certificate=object())
    assert result.rejection_reason == "INCONSISTENT_INVARIANTS"
    assert result.validation_status == "REJECTED_INVALID"


def test_qiskit_density_matrix_rejected():
    from qiskit.quantum_info import DensityMatrix
    result = classify_pure_state(DensityMatrix.from_label('00'))
    assert result.rejection_reason == 'INVALID_INPUT_TYPE'
    assert result.verified_slocc_class is None


@pytest.mark.parametrize('scale', [1e-5, 1e-4, .01, .2])
def test_resolved_generalized_ghz_above_guards(scale):
    a = vector(3, {0: 1, 7: 1j*scale})
    result = classify_pure_state(a)
    assert result.verified_slocc_class == 'GHZ'
    assert result.three_tangle == pytest.approx(4*scale**2/(1+scale**2)**2)
    assert result.numerical_margins['three_tangle']['nonzero_excess'] > 0


def test_certified_tiny_w_rank_still_rejected():
    a = vector(3, {1: 1, 2: 1, 4: 1e-12})
    result = classify_pure_state(a, certificate=ReferenceCertificate(tuple(a)))
    assert result.certificate['zero_hyperdeterminant'] is True
    assert result.validation_status == 'REJECTED_AMBIGUOUS'
    assert result.rejection_reason == 'SCHMIDT_RANK_UNRESOLVED'
    assert result.verified_slocc_class is None


def test_genuine_rank_two_near_w_nonzero_tangle_not_w():
    a = vector(3, {1: 1, 2: 1, 4: 1, 7: 1e-16})
    result = classify_pure_state(a, certificate=ReferenceCertificate(tuple(a)))
    assert result.schmidt_rank_decisions == [2,2,2]
    assert result.certificate['zero_hyperdeterminant'] is False
    assert result.rejection_reason == 'THREE_TANGLE_UNRESOLVED'
    assert result.verified_slocc_class is None


def _local_unitary_2q():
    from xpookynet_slocc.gates import Gate
    return [Gate('RX',0.37,0,2),Gate('RY',-0.91,1,2),Gate('RZ',1.13,0,2),
            Gate('RX',0.21,1,2)]


def test_local_unitary_preserves_class_2q():
    from qiskit import QuantumCircuit
    from xpookynet_slocc.gates import circuit_from_gates
    cases = [('SEPARABLE', np.array([1,0,0,0],complex)),
             ('SEPARABLE', np.ones(4,complex)/2),
             ('ENTANGLED', np.array([1,0,0,1],complex)/np.sqrt(2)),
             ('ENTANGLED', np.array([0,1,1j,0],complex)/np.sqrt(2))]
    for label, base in cases:
        ops = _local_unitary_2q()
        lu = Statevector(base).evolve(circuit_from_gates(2, ops)).data
        base_r = classify_pure_state(base, certificate=ReferenceCertificate(tuple(base), origin='base'))
        lu_r = classify_pure_state(lu, certificate=ReferenceCertificate(tuple(base), local_operations=tuple(ops), origin='lu'))
        assert base_r.validation_status == 'ACCEPTED', base_r
        assert lu_r.validation_status == 'ACCEPTED', lu_r
        assert lu_r.verified_slocc_class == base_r.verified_slocc_class == label
        assert lu_r.concurrence == pytest.approx(base_r.concurrence, abs=1e-10)


def test_local_unitary_preserves_class_3q():
    from xpookynet_slocc.gates import Gate, circuit_from_gates
    ops = [Gate('RY',0.4,0,3),Gate('RX',-0.7,1,3),Gate('RZ',0.9,2,3),
           Gate('RY',0.2,1,3),Gate('RZ',-0.3,0,3)]
    cases = [('FULLY_SEPARABLE', np.ones(8,complex)/np.sqrt(8)),
             ('GHZ', np.array([1,0,0,0,0,0,0,1],complex)/np.sqrt(2)),
             ('W', np.array([0,1,1,0,1,0,0,0],complex)/np.sqrt(3)),
             ('BISEPARABLE_Q0', np.array([1,0,0,0,0,0,1j,0],complex)/np.sqrt(2))]
    for label, base in cases:
        lu = Statevector(base).evolve(circuit_from_gates(3, ops)).data
        base_r = classify_pure_state(base, certificate=ReferenceCertificate(tuple(base), origin='base'))
        lu_r = classify_pure_state(lu, certificate=ReferenceCertificate(tuple(base), local_operations=tuple(ops), origin='lu'))
        assert base_r.validation_status == 'ACCEPTED', base_r
        assert lu_r.validation_status == 'ACCEPTED', lu_r
        assert lu_r.verified_slocc_class == base_r.verified_slocc_class == label


def test_global_phase_does_not_change_classification():
    cases = [np.array([1,0,0,1],complex)/np.sqrt(2),
             np.array([0,1,1,0,1,0,0,0],complex)/np.sqrt(3),
             np.array([1,0,0,0,0,0,0,1],complex)/np.sqrt(2)]
    for base in cases:
        base_r = classify_pure_state(base, certificate=ReferenceCertificate(tuple(base), origin='base'))
        assert base_r.validation_status == 'ACCEPTED', base_r
        for phase in (0.37, -2.2, np.pi):
            phased = classify_pure_state(base*np.exp(1j*phase),
                                           certificate=ReferenceCertificate(tuple(base*np.exp(1j*phase)), origin='phased'))
            assert phased.validation_status == 'ACCEPTED', phased
            assert phased.verified_slocc_class == base_r.verified_slocc_class
            if base_r.concurrence is not None:
                assert phased.concurrence == pytest.approx(base_r.concurrence, abs=1e-12)
            if base_r.three_tangle is not None:
                assert phased.three_tangle == pytest.approx(base_r.three_tangle, abs=1e-12)


def test_ambiguous_boundary_states_rejected_conservatively():
    a = np.array([1,1e-8,0,0],complex); a/=np.linalg.norm(a)
    result = classify_pure_state(a)
    assert result.validation_status == 'REJECTED_AMBIGUOUS'
    assert result.verified_slocc_class is None
    b = np.array([np.cos(1e-9),np.sin(1e-9),0,0],complex)
    result_b = classify_pure_state(b)
    assert result_b.validation_status == 'REJECTED_AMBIGUOUS'
    assert result_b.verified_slocc_class is None
