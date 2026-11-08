"""Versioned sampling primitives; no process-global random state."""
from numbers import Integral
import numpy as np

ANGLE_DISTRIBUTION_IDS = ("uniform_0_2pi_v1",)
INITIAL_LABEL_ORDER = ("X+", "X-", "Y+", "Y-", "Z+", "Z-")


def nonnegative_integer(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return int(value)


def sample_rng(master_seed: int, sample_index: int, config_digest: str) -> np.random.Generator:
    """PCG64 seeded by fixed-width uint64 seed/index and SHA256 config words."""
    values = [nonnegative_integer(v, name) for v, name in
              ((master_seed, "master_seed"), (sample_index, "sample_index"))]
    if any(v >= 2**64 for v in values):
        raise ValueError("master_seed and sample_index must be below 2**64")
    words = [word for v in values for word in (v & 0xffffffff, v >> 32)]
    words.extend(int(config_digest[i:i+8], 16) for i in range(0, 64, 8))
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(words)))


def sample_angle(rng: np.random.Generator, distribution_id: str) -> float:
    """Named distribution dispatch; new distributions require new stable IDs."""
    if distribution_id != "uniform_0_2pi_v1":
        raise ValueError(f"Unknown angle distribution: {distribution_id}")
    return float(rng.uniform(0.0, 2.0 * np.pi))


def sample_initial_labels(rng: np.random.Generator, n_qubits: int) -> tuple[str, ...]:
    from .gates import validate_num_qubits
    validate_num_qubits(n_qubits)
    return tuple(INITIAL_LABEL_ORDER[int(i)] for i in rng.integers(0, 6, size=n_qubits))
