"""Proposed ideal-observable masking protocol, independent of generation/storage.

Features contain only observed values (zero-filled elsewhere) and a boolean mask.
Targets are deliberately accessed separately. Zeros alone never indicate missingness.
Physical settings use q(n-1)..q0 order and supply compatible lower-order correlators.
"""
from dataclasses import dataclass
from collections.abc import Sequence
import numpy as np
from .observables import pauli_specification
from .duplicate_audit import checked_vector

VERSION = 'ideal_pauli_mask_v1'


def observable_mask(n_qubits: int, labels: Sequence[str]) -> np.ndarray:
    spec = pauli_specification(n_qubits)
    if isinstance(labels, str) or not set(labels) <= set(spec.labels):
        raise ValueError('UNKNOWN_OBSERVABLE')
    mask = np.array([label in labels for label in spec.labels], dtype=bool)
    mask.setflags(write=False)
    return mask


def setting_mask(n_qubits: int, settings: Sequence[str]) -> np.ndarray:
    """Union of correlators accessible from local XYZ settings; no finite shots."""
    if isinstance(settings, str) or any(len(s) != n_qubits or set(s)-set('XYZ') for s in settings):
        raise ValueError('INVALID_LOCAL_SETTING')
    labels = [p for p in pauli_specification(n_qubits).labels
              if any(all(a == 'I' or a == b for a, b in zip(p, s)) for s in settings)]
    return observable_mask(n_qubits, labels)


@dataclass(frozen=True)
class MaskedReference:
    n_qubits: int
    ordering_version: str
    _reference: np.ndarray
    _mask: np.ndarray

    def features(self) -> dict:
        # Explicit allowlist: no record/provenance/target dictionary is merged here.
        return {'observed_values': np.where(self._mask, self._reference, 0.0).tolist(),
                'observed_mask': self._mask.tolist(), 'n_qubits': self.n_qubits,
                'ordering_version': self.ordering_version, 'mask_version': VERSION}

    def hidden_targets(self) -> dict:
        return {'indices': np.flatnonzero(~self._mask).tolist(),
                'values': self._reference[~self._mask].tolist()}


def mask_reference(values, n_qubits: int, mask, ordering_version: str) -> MaskedReference:
    reference = checked_vector(values, n_qubits, ordering_version).copy()
    mask = np.asarray(mask)
    if mask.dtype != np.bool_ or mask.shape != reference.shape:
        raise ValueError('INVALID_OBSERVATION_MASK')
    mask = mask.copy()
    reference.setflags(write=False); mask.setflags(write=False)
    return MaskedReference(n_qubits, ordering_version, reference, mask)
