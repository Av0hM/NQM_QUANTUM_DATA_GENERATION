"""Phase 2 construction, provenance and reproducibility checks."""
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from xpookynet_slocc import ALLOWED_GATES, pauli_eigenstate, preparation_gates, operation_log
from xpookynet_slocc.random_generator import (SamplingConfig, generate_sample,
    generate_samples, circuit_from_record, validate_statevector)
from xpookynet_slocc.sampling import sample_angle, sample_initial_labels
from xpookynet_slocc.numerics import ATOL, RTOL

CONFIGS = [SamplingConfig(n, group, 5, 0 if group == "G0" else 5)
           for n in (2, 3) for group in ("G0", "G1", "G2", "G3") if not (n == 2 and group == "G2")]


@pytest.mark.parametrize("config", CONFIGS)
@pytest.mark.parametrize("index", range(12))
def test_samples(config, index):
    sample = generate_sample(config, 818, index)
    record = sample.record
    prep = preparation_gates(record["initial_pauli_labels"])
    log = record["ordered_gate_sequence"]
    assert log[:len(prep)] == operation_log(prep)
    sampled = log[len(prep):]
    assert len(sampled) == config.local_gate_count + config.controlled_gate_count
    assert sum(op["control"] is None for op in sampled) == config.local_gate_count
    assert record["total_local_gate_count"] == len(prep) + config.local_gate_count
    assert record["generator_engine"] == "exploratory"
    assert not any("slocc" in key.lower() for key in record)
    for op in sampled:
        assert op["name"] in ALLOWED_GATES
        assert 0 <= op["angle"] < 2*np.pi
        assert 0 <= op["target"] < config.n_qubits
        if op["control"] is not None:
            assert 0 <= op["control"] < config.n_qubits
            assert op["control"] != op["target"]
    assert record["logical_circuit_depth"] == sample.circuit.depth()
    assert record["logical_circuit_depth"] <= len(log)
    assert record["logical_circuit_depth"] >= config.controlled_gate_count
    actual_edges = sorted({tuple(sorted([op["control"], op["target"]])) for op in sampled if op["control"] is not None})
    assert record["interaction_edges"] == [list(edge) for edge in actual_edges]
    if config.topology_group == "G0":
        assert not actual_edges
    if config.topology_group == "G1":
        assert len(actual_edges) == 1
        assert record["selected_interaction_pair"] == list(actual_edges[0])
    if config.topology_group == "G2":
        # BFS, independent of the generation algorithm.
        reached = {0}
        while True:
            expanded = reached | {q for edge in actual_edges if reached.intersection(edge) for q in edge}
            if expanded == reached:
                break
            reached = expanded
        assert reached == {0, 1, 2}
    assert sample.statevector.data.shape == (2**config.n_qubits,)
    assert sample.statevector.data.dtype == np.complex128
    assert np.isfinite(sample.statevector.data).all()
    assert abs(np.linalg.norm(sample.statevector.data) - 1) < ATOL
    assert record["simulation_validation"]["status"] == "passed"
    # Full log must match the actual Qiskit circuit, including qarg order.
    for op, instruction in zip(log, sample.circuit.data, strict=True):
        assert instruction.operation.name == op["name"].lower()
        assert float(instruction.operation.params[0]) == op["angle"]
        expected = [op["target"]] if op["control"] is None else [op["control"], op["target"]]
        assert [sample.circuit.find_bit(q).index for q in instruction.qubits] == expected
    restored = circuit_from_record(json.loads(json.dumps(record, allow_nan=False)))
    np.testing.assert_allclose(Statevector.from_instruction(restored).data, sample.statevector.data, atol=ATOL, rtol=RTOL)
    assert SamplingConfig(**record["sampling_config"]) == config


@pytest.mark.parametrize("config", CONFIGS)
def test_order_worker_and_batch_independence(config):
    alone = generate_sample(config, 42, 500).record
    records = list(generate_samples(config, 42, [501, 500, 499]))
    assert records[1].record == alone
    assert generate_sample(config, 42, 500).record == alone
    indices = [2, 8, 500, 77]
    sequential = [generate_sample(config, 42, i).record for i in indices]
    with ThreadPoolExecutor(max_workers=3) as pool:
        concurrent = list(pool.map(lambda i: generate_sample(config, 42, i).record, indices))
    assert sequential == concurrent
    batched = [s.record for chunk in (indices[:1], indices[1:]) for s in generate_samples(config, 42, chunk)]
    assert sequential == batched
    assert generate_sample(config, 43, 500).record["sample_id"] != alone["sample_id"]
    assert generate_sample(replace(config, local_gate_count=6), 42, 500).record["sample_id"] != alone["sample_id"]


def test_initial_uniform_coverage_and_no_cancellation():
    rng = np.random.default_rng(192)
    counts = Counter(label for _ in range(1000) for label in sample_initial_labels(rng, 3))
    assert set(counts) == {"X+", "X-", "Y+", "Y-", "Z+", "Z-"}
    assert all(400 < count < 600 for count in counts.values())  # fixed-seed broad sanity check
    config = SamplingConfig(2, "G0", 0, 0)
    seen = set()
    for sample in generate_samples(config, 1, range(100)):
        labels = sample.record["initial_pauli_labels"]
        seen.update(labels)
        expected = np.kron(pauli_eigenstate(labels[1]), pauli_eigenstate(labels[0]))
        np.testing.assert_allclose(sample.statevector.data, expected, atol=ATOL, rtol=RTOL)
    assert len(seen) == 6


@pytest.mark.parametrize("kwargs", [
    {"n_qubits": 1}, {"n_qubits": 4}, {"n_qubits": True},
    {"topology_group": "G4"}, {"topology_group": "G0"},
    {"topology_group": "G1", "controlled_gate_count": 0},
    {"topology_group": "G2"}, {"n_qubits": 3, "topology_group": "G2", "controlled_gate_count": 1},
    {"local_gate_count": -1}, {"controlled_gate_count": 0.5}, {"local_gate_count": True},
    {"angle_distribution_id": "gaussian"}, {"local_axes": ()}, {"controlled_axes": ("H",)},
    {"local_axes": ("X", "X")}, {"interaction_pair": (0, 1)},
    {"topology_group": "G1", "interaction_pair": (0, 0)},
    {"topology_group": "G1", "interaction_pair": (0, 2)},
    {"topology_group": "G1", "interaction_pair": (-1, 1)},
    {"topology_group": "G1", "interaction_pair": (False, 1)},
    {"topology_group": "G1", "interaction_pair": (0,)},
])
def test_invalid_config(kwargs):
    with pytest.raises(ValueError):
        SamplingConfig(**kwargs)


@pytest.mark.parametrize("seed,index", [(-1, 0), (0, -1), (True, 0), (0, 0.5), (2**64, 0), (0, 2**64)])
def test_invalid_rng_identity(seed, index):
    with pytest.raises(ValueError):
        generate_sample(SamplingConfig(), seed, index)


def test_fixed_pair_axes_and_zero_controlled():
    config = SamplingConfig(3, "G1", 8, 4, local_axes=("Z",), controlled_axes=("Y",), interaction_pair=(2, 0))
    for sample in generate_samples(config, 88, range(10)):
        record = sample.record
        assert record["interaction_edges"] == [[0, 2]]
        assert {op["name"] for op in record["ordered_gate_sequence"][record["preparation_gate_count"]:]} == {"RZ", "CRY"}
    for n in (2, 3):
        sample = generate_sample(SamplingConfig(n, "G3", 0, 0), 0, 0)
        assert sample.record["interaction_edges"] == []
        assert sample.circuit.depth() <= 1


def test_no_global_rng_usage():
    before = np.random.get_state()
    generate_sample(SamplingConfig(), 42, 8)
    after = np.random.get_state()
    assert before[0] == after[0]
    np.testing.assert_array_equal(before[1], after[1])
    assert before[2:] == after[2:]


def test_validation_and_reload_rejections():
    for state in (Statevector([1, 0]), Statevector([2, 0, 0, 0]), Statevector([np.nan, 0, 0, 0])):
        with pytest.raises(ValueError):
            validate_statevector(state, 2)
    record = generate_sample(SamplingConfig(), 1, 1).record
    record["ordered_gate_sequence"][0]["target"] = 9
    with pytest.raises(ValueError):
        circuit_from_record(record)
    record["schema_version"] = "future"
    with pytest.raises(ValueError):
        circuit_from_record(record)
    with pytest.raises(ValueError):
        sample_angle(np.random.default_rng(0), "unknown")
