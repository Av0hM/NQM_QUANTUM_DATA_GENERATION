"""Exploratory Qiskit reference generation. Topology is not a SLOCC label."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import combinations
import json
from typing import Any, Iterable, Iterator

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from .gates import Gate, circuit_from_gates, operation_log, validate_num_qubits
from .initial_states import preparation_gates, prepare_pauli_product
from .numerics import ATOL
from .sampling import (ANGLE_DISTRIBUTION_IDS, nonnegative_integer, sample_angle,
                       sample_initial_labels, sample_rng)

GENERATOR_VERSION = "exploratory_v1"


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class SamplingConfig:
    """Exact sampled counts exclude preparation; depth includes preparation.

    G1 requires >=1 controlled gate. G2 requires 3Q and >=2 controlled gates.
    G3 permits any nonnegative counts (including zero); choose larger counts
    for deeper experiments. Pair endpoints are physical indices, undirected.
    """
    n_qubits: int = 2
    topology_group: str = "G3"
    local_gate_count: int = 8
    controlled_gate_count: int = 4
    angle_distribution_id: str = "uniform_0_2pi_v1"
    local_axes: tuple[str, ...] = ("X", "Y", "Z")
    controlled_axes: tuple[str, ...] = ("X", "Y", "Z")
    interaction_pair: tuple[int, int] | None = None

    def __post_init__(self) -> None:
        validate_num_qubits(self.n_qubits)
        object.__setattr__(self, "n_qubits", int(self.n_qubits))
        for name in ("local_gate_count", "controlled_gate_count"):
            object.__setattr__(self, name, nonnegative_integer(getattr(self, name), name))
        if self.topology_group not in ("G0", "G1", "G2", "G3"):
            raise ValueError("Unknown topology group")
        if self.angle_distribution_id not in ANGLE_DISTRIBUTION_IDS:
            raise ValueError("Unknown angle distribution")
        for name in ("local_axes", "controlled_axes"):
            axes = tuple(getattr(self, name))
            if not axes or any(a not in ("X", "Y", "Z") for a in axes) or len(set(axes)) != len(axes):
                raise ValueError("Axes must be a nonempty sequence of distinct X/Y/Z")
            object.__setattr__(self, name, axes)
        count = self.controlled_gate_count
        if self.topology_group == "G0" and count != 0:
            raise ValueError("G0 requires zero controlled gates")
        if self.topology_group == "G1" and count < 1:
            raise ValueError("G1 requires at least one controlled gate")
        if self.topology_group == "G2" and (self.n_qubits != 3 or count < 2):
            raise ValueError("G2 requires three qubits and at least two controlled gates")
        if self.interaction_pair is not None:
            pair = tuple(self.interaction_pair)
            if self.topology_group != "G1" or len(pair) != 2:
                raise ValueError("interaction_pair is a pair for G1 only")
            pair = tuple(nonnegative_integer(q, "pair qubit") for q in pair)
            if pair[0] == pair[1] or max(pair) >= self.n_qubits:
                raise ValueError("Invalid interaction pair")
            object.__setattr__(self, "interaction_pair", tuple(sorted(pair)))

    def to_record(self) -> dict[str, Any]:
        return json.loads(canonical_json(asdict(self)))

    @property
    def digest(self) -> str:
        return sha256(canonical_json({"version": GENERATOR_VERSION, "config": self.to_record()}).encode()).hexdigest()


@dataclass
class CircuitSample:
    """JSON-compatible record plus transient scientific inspection objects."""
    record: dict[str, Any]
    circuit: QuantumCircuit
    statevector: Statevector


def validate_statevector(state: Statevector, n_qubits: int) -> dict[str, Any]:
    validate_num_qubits(n_qubits)
    data = state.data
    if data.shape != (2**n_qubits,) or not np.isfinite(data).all():
        raise ValueError("Invalid statevector dimension or nonfinite amplitudes")
    norm_squared = float(np.vdot(data, data).real)
    if abs(norm_squared - 1.0) > ATOL:
        raise ValueError("Statevector normalization failed")
    return {"status": "passed", "dimension": len(data), "finite": True,
            "norm_squared": norm_squared, "normalization_residual": abs(norm_squared - 1.0),
            "absolute_tolerance": ATOL}


def circuit_from_record(record: dict[str, Any]) -> QuantumCircuit:
    """Reload the full ordered operation log, validating every gate.

    This is circuit reconstruction, not certification of untrusted metadata.
    """
    if record["schema_version"] != "circuit_sample_v1":
        raise ValueError("Unsupported circuit sample schema")
    return circuit_from_gates(record["n_qubits"], (Gate(**op) for op in record["ordered_gate_sequence"]))


def generate_sample(config: SamplingConfig, master_seed: int, sample_index: int) -> CircuitSample:
    rng = sample_rng(master_seed, sample_index, config.digest)
    labels = sample_initial_labels(rng, config.n_qubits)
    pairs = list(combinations(range(config.n_qubits), 2))
    selected_pair = None
    if config.topology_group == "G1":
        selected_pair = config.interaction_pair or pairs[int(rng.integers(len(pairs)))]
        edges = [selected_pair] * config.controlled_gate_count
    elif config.topology_group == "G2":
        # Uniform ordered choice of two distinct triangle edges: always a tree.
        indices = rng.choice(len(pairs), size=2, replace=False)
        edges = [pairs[int(i)] for i in indices]
        edges += [pairs[int(rng.integers(len(pairs)))] for _ in range(config.controlled_gate_count - 2)]
    else:
        edges = [pairs[int(rng.integers(len(pairs)))] for _ in range(config.controlled_gate_count)]
    gates = []
    for _ in range(config.local_gate_count):
        axis = config.local_axes[int(rng.integers(len(config.local_axes)))]
        gates.append(Gate("R" + axis, sample_angle(rng, config.angle_distribution_id),
                          int(rng.integers(config.n_qubits)), config.n_qubits))
    for a, b in edges:
        control, target = (a, b) if rng.integers(2) == 0 else (b, a)
        axis = config.controlled_axes[int(rng.integers(len(config.controlled_axes)))]
        gates.append(Gate("CR" + axis, sample_angle(rng, config.angle_distribution_id),
                          target, config.n_qubits, control))
    # Uniform permutation of sampled operations, leaving preparation untouched.
    gates = [gates[int(i)] for i in rng.permutation(len(gates))]
    preparation = preparation_gates(labels)
    circuit = prepare_pauli_product(labels)
    circuit.compose(circuit_from_gates(config.n_qubits, gates), inplace=True)
    state = Statevector.from_instruction(circuit)
    validation = validate_statevector(state, config.n_qubits)
    identity = {"master_seed": int(master_seed), "sample_index": int(sample_index), "config_digest": config.digest}
    record = {
        "schema_version": "circuit_sample_v1", "generator_version": GENERATOR_VERSION,
        "sample_id": "exploratory-" + sha256(canonical_json(identity).encode()).hexdigest(),
        **identity, "n_qubits": config.n_qubits, "initial_pauli_labels": list(labels),
        "generator_engine": "exploratory", "topology_group": config.topology_group,
        "angle_distribution_id": config.angle_distribution_id, "sampling_config": config.to_record(),
        "rng_scheme": "PCG64_SeedSequence_u64_seed_index_sha256_config_v1",
        "ordered_gate_sequence": operation_log((*preparation, *gates)),
        "preparation_gate_count": len(preparation),
        "local_gate_count": config.local_gate_count, "controlled_gate_count": config.controlled_gate_count,
        "total_local_gate_count": len(preparation) + config.local_gate_count,
        "logical_circuit_depth": circuit.depth(),
        "interaction_edges": [list(edge) for edge in sorted(set(edges))],
        "selected_interaction_pair": list(selected_pair) if selected_pair else None,
        "simulation_validation": validation,
    }
    return CircuitSample(record, circuit, state)


def generate_samples(config: SamplingConfig, master_seed: int, indices: Iterable[int]) -> Iterator[CircuitSample]:
    """Bounded-memory iterator; index order never changes any sample's stream."""
    for index in indices:
        yield generate_sample(config, master_seed, index)
