"""Engine B: bounded-attempt targeted generation, independent verification.

No requested class is used as a verified label. Initial Pauli preparation is
explicitly inverted; conditional on core/local parameters, ideal output has
no dependence on those initial labels. Exploratory generation is unchanged.
"""
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Any, Iterable, Iterator
import numpy as np
from qiskit.quantum_info import Statevector

from .classification_certificates import CircuitCertificate
from .classification_policy import DEFAULT_POLICY
from .gates import Gate, circuit_from_gates, operation_log, validate_num_qubits
from .initial_states import preparation_gates
from .observables import PauliReferenceResult, compute_pauli_expectations
from .random_generator import CircuitSample, canonical_json, validate_statevector
from .sampling import nonnegative_integer, sample_initial_labels, sample_rng
from .slocc_classifier import ClassificationResult, classify_pure_state
from .targeted_templates import (FAMILIES,TARGET_CLASSES,finite_real,inverse_initialization,
    phase_aligned_residual,phase_gates,schmidt_core_gates,validate_margin,
    validate_permutation,w_analytical_state,w_core_gates)
from .w_certificate import WFamilyCertificate

TARGETED_VERSION = 'targeted_v1'


@dataclass(frozen=True)
class TargetedSamplingConfig:
    n_qubits: int
    target_class: str
    family: str = 'auto'
    amplitude_distribution: str = 'uniform_amplitude_angles_v1'
    phase_distribution: str = 'uniform_0_2pi_v1'
    local_rotation_layers: int = 1
    initial_pauli_policy: str = 'uniform'
    boundary_margin: float = .03
    max_attempts: int = 3
    strength_strata: int = 20
    dirichlet_alpha: float = 1.0
    qubit_permutation: tuple[int, ...] | None = None

    def __post_init__(self) -> None:
        validate_num_qubits(self.n_qubits)
        object.__setattr__(self,'n_qubits',int(self.n_qubits))
        if self.target_class not in TARGET_CLASSES[self.n_qubits]:
            raise ValueError('Target class incompatible with qubit count')
        family = FAMILIES[self.target_class][0] if self.family == 'auto' else self.family
        if family not in FAMILIES[self.target_class]:
            raise ValueError('Preparation family incompatible with target')
        object.__setattr__(self,'family',family)
        for name in ('local_rotation_layers','max_attempts','strength_strata'):
            value = nonnegative_integer(getattr(self,name),name)
            if name != 'local_rotation_layers' and value == 0:
                raise ValueError(f'{name} must be positive')
            object.__setattr__(self,name,value)
        object.__setattr__(self,'boundary_margin',validate_margin(self.boundary_margin))
        alpha = finite_real(self.dirichlet_alpha,'dirichlet_alpha')
        if alpha <= 0:
            raise ValueError('Dirichlet concentration must be positive')
        object.__setattr__(self,'dirichlet_alpha',alpha)
        allowed = {'uniform_amplitude_angles_v1'}
        if family in ('schmidt_pair','generalized_ghz'):
            allowed.add('stratified_strength_v1')
        if self.target_class == 'W':
            allowed.add('margin_dirichlet_squared_v1')
        if self.amplitude_distribution not in allowed:
            raise ValueError('Unsupported amplitude distribution for this family')
        if self.phase_distribution != 'uniform_0_2pi_v1' or self.initial_pauli_policy != 'uniform':
            raise ValueError('Unsupported phase or initial Pauli policy')
        if self.qubit_permutation is not None:
            permutation = validate_permutation(self.qubit_permutation,self.n_qubits)
            if self.target_class.startswith('BISEPARABLE') and permutation[2] != int(self.target_class[-1]):
                raise ValueError('Role q2 must be the requested separated physical qubit')
            object.__setattr__(self,'qubit_permutation',permutation)

    def to_record(self) -> dict[str, Any]:
        return json.loads(canonical_json(asdict(self)))

    @property
    def digest(self) -> str:
        return sha256(canonical_json({'generator_version':TARGETED_VERSION,'config':self.to_record()}).encode()).hexdigest()


@dataclass
class TargetedSample(CircuitSample):
    classification: ClassificationResult
    pauli_reference: PauliReferenceResult | None
    certificate: CircuitCertificate | WFamilyCertificate

    @property
    def accepted(self) -> bool:
        return self.record['acceptance_status'] == 'ACCEPTED'


def _w_amplitudes(config, rng):
    k = 3 if config.family == 'single_excitation_w' else 4
    margin = config.boundary_margin
    angular_draws = []
    if config.amplitude_distribution == 'margin_dirichlet_squared_v1':
        simplex = rng.dirichlet(np.full(k,config.dirichlet_alpha))
        amplitudes = np.sqrt(margin**2+(1-k*margin**2)*simplex).tolist()
    else:
        radius = 1.0
        amplitudes = []
        # Sequential hyperspherical angles, constrained so every amplitude >= m.
        for remaining in range(k,1,-1):
            lower = np.arcsin(margin*np.sqrt(remaining-1)/radius)
            upper = np.arccos(margin/radius)
            angle = float(rng.uniform(lower,upper))
            angular_draws.append(angle)
            amplitudes.append(float(radius*np.cos(angle)))
            radius *= np.sin(angle)
        amplitudes.append(float(radius))
    if k == 3:
        amplitudes.insert(0,0.0)
    return amplitudes,angular_draws


def _draw_parameters(config, rng, sample_index):
    labels = sample_initial_labels(rng,config.n_qubits)
    if config.qubit_permutation is not None:
        permutation = config.qubit_permutation
    elif config.target_class.startswith('BISEPARABLE'):
        separated = int(config.target_class[-1])
        pair = [q for q in range(3) if q != separated]
        permutation = tuple(int(q) for q in rng.permutation(pair))+(separated,)
    else:
        permutation = tuple(int(q) for q in rng.permutation(config.n_qubits))
    parameters = {'permutation':list(permutation)}
    core = ()
    expected = np.zeros(2**config.n_qubits,complex)
    expected[0] = 1
    if config.target_class == 'W':
        amplitudes,draws = _w_amplitudes(config,rng)
        phases = rng.uniform(0,2*np.pi,size=3).tolist()
        parameters.update(amplitudes=amplitudes,phases=phases,amplitude_angles=draws)
        kwargs = {'family':config.family,'boundary_margin':config.boundary_margin}
        core = w_core_gates(amplitudes,permutation,**kwargs)+phase_gates(phases,permutation)
        expected = w_analytical_state(amplitudes,phases,permutation,**kwargs)
    elif config.family in ('schmidt_pair','generalized_ghz'):
        ghz = config.family == 'generalized_ghz'
        margin = config.boundary_margin
        if config.amplitude_distribution == 'stratified_strength_v1':
            stratum = sample_index % config.strength_strata
            u = (stratum+float(rng.random()))/config.strength_strata
            minimum = float(np.sin(2*margin)**(2 if ghz else 1))
            strength = minimum+(1-minimum)*u
            theta = .5*np.arcsin(np.sqrt(strength) if ghz else strength)
            if rng.integers(2):
                theta = np.pi/2-theta
            parameters['strength_stratum'] = stratum
        else:
            theta = float(rng.uniform(margin,np.pi/2-margin))
        phi = float(rng.uniform(0,2*np.pi))
        parameters.update(theta=float(theta),phases=[phi],amplitudes=[float(np.cos(theta)),float(np.sin(theta))])
        core = schmidt_core_gates(config.n_qubits,theta,phi,permutation,ghz=ghz)
        expected[0] = np.cos(theta)
        index = sum(1<<q for q in (permutation if ghz else permutation[:2]))
        expected[index] = np.exp(1j*phi)*np.sin(theta)
    else:
        parameters.update(amplitudes=[1.0],phases=[])
    local = tuple(Gate(name,float(rng.uniform(0,2*np.pi)),q,config.n_qubits)
                  for _ in range(config.local_rotation_layers) for q in range(config.n_qubits)
                  for name in ('RZ','RY','RZ'))
    parameters['local_euler_angles'] = [op.angle for op in local]
    return labels,permutation,parameters,core,local,expected


def _attempt(config, master_seed, sample_index, attempt_index, sample_id, observables_backend="qiskit"):
    stream_digest = sha256(f'{config.digest}:attempt:{attempt_index}'.encode()).hexdigest()
    rng = sample_rng(master_seed,sample_index,stream_digest)
    labels,permutation,parameters,core,local,expected_core = _draw_parameters(config,rng,sample_index)
    initial = preparation_gates(labels)
    adaptation = inverse_initialization(labels)
    gates = initial+adaptation+core+local
    circuit = circuit_from_gates(config.n_qubits,gates)
    state = Statevector.from_instruction(circuit)
    try:
        simulation = validate_statevector(state,config.n_qubits)
    except ValueError as exc:
        simulation = {'status':'failed','reason':str(exc)}
    if config.target_class == 'W':
        certificate = WFamilyCertificate(labels,tuple(parameters['amplitudes']),tuple(parameters['phases']),
            permutation,local,gates,config.family,config.boundary_margin,
            f'{TARGETED_VERSION}; {sample_id}; attempt {attempt_index}')
    else:
        certificate = CircuitCertificate(config.n_qubits,gates,
            origin=f'{TARGETED_VERSION}; {sample_id}; attempt {attempt_index}')
    classification = classify_pure_state(state,certificate=certificate)
    analytical = Statevector(expected_core).evolve(circuit_from_gates(config.n_qubits,local)).data
    model_residual = phase_aligned_residual(state.data,analytical)
    diagnostics = {'analytical_state_residual':model_residual,'invariant_residual':0.0}
    reason = None
    if simulation['status'] != 'passed':
        reason = 'SIMULATION_VALIDATION_FAILED'
    elif model_residual > DEFAULT_POLICY.consistency_tolerance:
        reason = 'ANALYTICAL_STATE_MISMATCH'
    elif classification.validation_status != 'ACCEPTED':
        reason = classification.rejection_reason
    elif classification.verified_slocc_class != config.target_class:
        reason = 'TARGET_CLASS_MISMATCH'
    if config.family in ('schmidt_pair','generalized_ghz') and classification.schmidt_singular_values:
        theta = parameters['theta']
        if config.family == 'generalized_ghz':
            expected_invariant = float(np.sin(2*theta)**2)
            actual_invariant = classification.three_tangle
            diagnostics['invariant_name'] = 'three_tangle'
        else:
            expected_invariant = float(abs(np.sin(2*theta)))
            actual_invariant = classification.concurrence if config.n_qubits == 2 else float(
                2*np.prod(classification.schmidt_singular_values[permutation[0]]))
            diagnostics['invariant_name'] = 'pair_concurrence'
        if actual_invariant is not None:
            residual = abs(actual_invariant-expected_invariant)
            diagnostics.update(expected_invariant=expected_invariant,actual_invariant=actual_invariant,invariant_residual=residual)
            if reason is None and residual > DEFAULT_POLICY.consistency_tolerance:
                reason = 'CLASS_PRESERVING_INVARIANT_MISMATCH'
    elif config.target_class == 'W' and classification.three_tangle is not None:
        diagnostics.update(invariant_name='three_tangle',expected_invariant=0.0,
                           actual_invariant=classification.three_tangle,invariant_residual=classification.three_tangle)
    if observables_backend == 'qiskit':
        reference = compute_pauli_expectations(state,config.n_qubits) if reason is None else None
    else:
        from .execution_backend import ExecutionBackendConfig
        reference = ExecutionBackendConfig(observables_backend=observables_backend).observable_function(state,config.n_qubits) if reason is None else None
    if reference is not None and reference.validation_status != 'VALIDATED':
        reason = 'PAULI_REFERENCE_REJECTED'
    stages = {'initial_preparation':operation_log(initial),'basis_adaptation':operation_log(adaptation),
              'targeted_preparation':operation_log(core),'local_randomization':operation_log(local)}
    circuit.metadata = {'initial_pauli_labels':list(labels),'adaptation_policy':'explicit_inverse_to_zero_v1',
                        'preparation_family':config.family,'operation_stages':stages}
    record = {'schema_version':'circuit_sample_v1','generator_version':TARGETED_VERSION,
        'sample_id':sample_id,'sample_index':int(sample_index),'master_seed':int(master_seed),
        'config_digest':config.digest,'n_qubits':config.n_qubits,'generator_engine':'targeted',
        'target_class':config.target_class,'verified_slocc_class':classification.verified_slocc_class if reason is None else None,
        'family':config.family,'initial_pauli_labels':list(labels),
        'initial_state_adaptation_policy':'explicit_inverse_to_zero_v1',
        'initial_state_influence':'none in ideal model conditional on core/local parameters; initialization explicitly inverted',
        'sampling_config':config.to_record(),'sampled_parameters':parameters,
        'sampling_distributions':{'amplitude':config.amplitude_distribution,'phase':config.phase_distribution,
                                 'local_euler':'uniform_0_2pi_each_angle_v1','initial_pauli':'uniform_six_v1'},
        'rng_scheme':'PCG64_SeedSequence_seed_index_sha256_config_attempt_v1',
        'attempt_index':attempt_index,'attempt_stream_digest':stream_digest,
        'operation_stages':stages,'ordered_gate_sequence':operation_log(gates),
        'preparation_gate_count':len(initial),'local_gate_count':sum(g.control is None for g in gates[len(initial):]),
        'controlled_gate_count':sum(g.control is not None for g in gates),
        'total_local_gate_count':sum(g.control is None for g in gates),'logical_circuit_depth':circuit.depth(),
        'interaction_edges':[list(edge) for edge in sorted({tuple(sorted((g.control,g.target))) for g in gates if g.control is not None})],
        'simulation_validation':simulation,'classification':classification.to_record(),
        'pauli_reference':None if reference is None else reference.to_record(),
        'targeted_validation':diagnostics,'acceptance_status':'ACCEPTED' if reason is None else 'REJECTED',
        'rejection_reason':reason}
    return TargetedSample(record,circuit,state,classification,reference,certificate)


def generate_targeted_sample(config: TargetedSamplingConfig, master_seed: int,
                             sample_index: int, *, observables_backend: str = "qiskit") -> TargetedSample:
    """Return accepted candidate or final rejected candidate, with all attempts.

    Invalid configuration/programming errors raise; no random search conceals
    a malformed template. Scientific validation failures consume the explicit
    attempt budget, without changing classifier policy or the requested index.
    """
    from .execution_backend import ExecutionBackendConfig
    ExecutionBackendConfig(observables_backend=observables_backend)
    # Validate integer identities even before the first draw.
    sample_rng(master_seed,sample_index,config.digest)
    identity = {'config_digest':config.digest,'master_seed':int(master_seed),'sample_index':int(sample_index)}
    sample_id = 'targeted-'+sha256(canonical_json(identity).encode()).hexdigest()
    history = []
    for attempt in range(config.max_attempts):
        sample = (_attempt(config,master_seed,sample_index,attempt,sample_id) if observables_backend=="qiskit"
                  else _attempt(config,master_seed,sample_index,attempt,sample_id,observables_backend))
        history.append({'attempt_index':attempt,'stream_digest':sample.record['attempt_stream_digest'],
                        'status':sample.record['acceptance_status'],'reason':sample.record['rejection_reason'],
                        'initial_pauli_labels':sample.record['initial_pauli_labels'],
                        'sampled_parameters':sample.record['sampled_parameters'],
                        'ordered_gate_sequence':sample.record['ordered_gate_sequence'],
                        'classification':sample.classification.to_record(),
                        'targeted_validation':sample.record['targeted_validation'],
                        'pauli_reference_status':None if sample.pauli_reference is None else sample.pauli_reference.validation_status,
                        'pauli_reference_reason':None if sample.pauli_reference is None else sample.pauli_reference.rejection_reason})
        if sample.accepted:
            break
    sample.record['attempt_history'] = history
    sample.record['attempt_counts'] = {'attempted':len(history),'accepted':int(sample.accepted),
        'rejected':sum(item['status']=='REJECTED' for item in history),
        'rejection_reasons':dict(Counter(item['reason'] for item in history if item['reason']))}
    sample.record['attempt_budget_exhausted'] = not sample.accepted
    return sample


def generate_targeted_samples(config: TargetedSamplingConfig, master_seed: int,
                              indices: Iterable[int]) -> Iterator[TargetedSample]:
    for index in indices:
        yield generate_targeted_sample(config,master_seed,index)
