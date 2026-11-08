"""Closed W-template certificate: structural proof plus exact replay binding."""
from dataclasses import dataclass
from hashlib import sha256
import json
import numpy as np
from qiskit.quantum_info import Statevector

from .gates import Gate, circuit_from_gates, operation_log
from .initial_states import preparation_gates
from .targeted_templates import (inverse_initialization, w_core_gates, phase_gates,
    w_analytical_state, phase_aligned_residual, validate_w_parameters, validate_permutation)


@dataclass(frozen=True)
class WFamilyCertificate:
    initial_pauli_labels: tuple[str, ...]
    amplitudes: tuple[float, ...]
    phases: tuple[float, ...]
    permutation: tuple[int, ...]
    local_operations: tuple[Gate, ...]
    operations: tuple[Gate, ...]
    family: str = 'single_excitation_w'
    boundary_margin: float = .03
    origin: str = 'audited rotation-only W preparation v1'

    @classmethod
    def create(cls, amplitudes, *, family='single_excitation_w', phases=(0.,0.,0.),
               permutation=(0,1,2), initial_pauli_labels=('Z+','Z+','Z+'),
               local_operations=(), boundary_margin=.03, origin='analytical W reference'):
        labels = tuple(initial_pauli_labels)
        local = tuple(local_operations)
        operations = (preparation_gates(labels)+inverse_initialization(labels)
            +w_core_gates(amplitudes,permutation,family=family,boundary_margin=boundary_margin)
            +phase_gates(phases,permutation)+local)
        return cls(labels,tuple(amplitudes),tuple(phases),tuple(permutation),local,operations,
                   family,boundary_margin,origin)

    def replay(self) -> Statevector:
        return Statevector.from_instruction(circuit_from_gates(3,self.operations))

    def to_record(self) -> dict:
        return {'type':'W_ROTATION_TEMPLATE_V1','initial_pauli_labels':list(self.initial_pauli_labels),
                'amplitudes':list(self.amplitudes),'phases':list(self.phases),'permutation':list(self.permutation),
                'local_operations':operation_log(self.local_operations),'operations':operation_log(self.operations),
                'family':self.family,'boundary_margin':self.boundary_margin,'origin':self.origin}

    @classmethod
    def from_record(cls, record: dict):
        if record['type'] != 'W_ROTATION_TEMPLATE_V1':
            raise ValueError('Unknown W certificate version')
        return cls(tuple(record['initial_pauli_labels']),tuple(record['amplitudes']),tuple(record['phases']),
                   tuple(record['permutation']),tuple(Gate(**op) for op in record['local_operations']),
                   tuple(Gate(**op) for op in record['operations']),record['family'],record['boundary_margin'],record['origin'])


def validate_w_certificate(certificate: WFamilyCertificate, a, policy):
    if not isinstance(certificate.origin,str) or not certificate.origin.strip():
        raise ValueError('W certificate requires an auditable origin')
    if len(certificate.initial_pauli_labels) != 3:
        raise ValueError('W certificate requires three Pauli inputs')
    validate_w_parameters(certificate.amplitudes,certificate.family,certificate.boundary_margin)
    validate_permutation(certificate.permutation,3)
    if any(op.control is not None or op.num_qubits != 3 for op in certificate.local_operations):
        raise ValueError('Only local 3Q rotations may follow the W core')
    kwargs = {'family':certificate.family,'boundary_margin':certificate.boundary_margin}
    expected_log = (preparation_gates(certificate.initial_pauli_labels)
                    + inverse_initialization(certificate.initial_pauli_labels)
                    + w_core_gates(certificate.amplitudes,certificate.permutation,**kwargs)
                    + phase_gates(certificate.phases,certificate.permutation)
                    + certificate.local_operations)
    if certificate.operations != expected_log:
        raise ValueError('Logged circuit is not the certified canonical W template')
    replay = certificate.replay().data
    if not np.array_equal(a,replay):
        raise ValueError('W certificate replay does not exactly match supplied state')
    canonical = w_analytical_state(certificate.amplitudes,certificate.phases,certificate.permutation,**kwargs)
    expected = Statevector(canonical).evolve(circuit_from_gates(3,certificate.local_operations)).data
    residual = phase_aligned_residual(a,expected)
    if residual > policy.consistency_tolerance:
        raise ValueError('W circuit disagrees with independent analytical amplitude model')
    # Structural support <= one excitation annihilates every monomial of Det.
    # Permutations and local unitaries preserve that exact zero in the ideal model.
    audit = {'type':'W_ROTATION_TEMPLATE_V1','status':'VALIDATED','origin':certificate.origin,
             'replay_match':'EXACT','analytical_state_residual':residual,
             'analytical_state_tolerance':policy.consistency_tolerance,
             'zero_cuts_q0_first':[False,False,False],'zero_hyperdeterminant':True,
             'proof':'vacuum plus three nonzero single excitations; approved template; permutations and local unitaries',
             'fixed_constant_semantics':'pi and pi/2 in canonical CNOT slots denote exact ideal constants, represented by float64 for Qiskit replay',
             'witness':certificate.to_record()}
    audit['witness_sha256'] = sha256(json.dumps(audit,sort_keys=True).encode()).hexdigest()
    return audit,[False,False,False],True
