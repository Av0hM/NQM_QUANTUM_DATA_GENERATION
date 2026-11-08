"""Explicit numerical backend policy, separate from sampling identity."""
from dataclasses import dataclass, asdict
from .observables import compute_pauli_expectations
from .fast_observables import compute_fast_pauli_expectations, ALGORITHM_VERSION

@dataclass(frozen=True)
class ExecutionBackendConfig:
    statevector_backend: str = 'qiskit'
    observables_backend: str = 'qiskit'

    def __post_init__(self):
        if self.statevector_backend!='qiskit':
            raise ValueError('Only authoritative Qiskit simulation/certificate replay is supported')
        if self.observables_backend not in ('qiskit','bitmask'):
            raise ValueError('Unknown observable backend')

    def to_record(self): return asdict(self)

    @property
    def observable_function(self):
        return compute_pauli_expectations if self.observables_backend=='qiskit' else compute_fast_pauli_expectations

    def provenance(self):
        return {**asdict(self),'statevector_algorithm':'qiskit_statevector',
                'observables_algorithm':'qiskit_pauli_reference_v1' if self.observables_backend=='qiskit' else ALGORITHM_VERSION}
