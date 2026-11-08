"""Versioned scientific adapter and independent storage integrity checks.

No scientific recomputation, normalization, certificate issuance or RNG draws.
Attached results must belong to the supplied sample (not cryptographically
provable for externally assembled objects).
"""
from hashlib import sha256
from functools import lru_cache
import json
from typing import Any
import numpy as np
import pyarrow as pa
from .gates import Gate
from .initial_states import preparation_gates
from .observables import pauli_specification, squared_sum_tolerance, RANGE_TOLERANCE, IMAGINARY_TOLERANCE
from .random_generator import canonical_json, SamplingConfig
from .targeted_generator import TargetedSamplingConfig

SCHEMA_VERSION = 'slocc_dataset_v1'
SOFTWARE_VERSION = 'slocc_storage_v1'
CLASSES = {2: {'SEPARABLE','ENTANGLED'}, 3: {'FULLY_SEPARABLE','BISEPARABLE_Q0','BISEPARABLE_Q1','BISEPARABLE_Q2','W','GHZ'}}

class RecordValidationError(ValueError):
    def __init__(self, reason: str, detail: str = ''):
        self.reason = reason
        super().__init__(f'{reason}: {detail}')


def deterministic_split(group: str, proportions=(.8,.1,.1)) -> str:
    if not isinstance(group,str) or not group:
        raise ValueError('Nonempty explicit split grouping key required')
    if len(proportions)!=3 or any(not np.isfinite(p) or p<0 for p in proportions) or abs(sum(proportions)-1)>1e-12:
        raise ValueError('Split proportions must be finite nonnegative and sum to one')
    u = int.from_bytes(sha256(('slocc_split_v1:'+group).encode()).digest()[:8],'big') / 2**64
    return 'train' if u<proportions[0] else 'validation' if u<sum(proportions[:2]) else 'test'


def dataset_schema(n: int) -> pa.Schema:
    pauli_specification(n)  # preserve strict input validation before cache lookup
    return _cached_schema(int(n))


@lru_cache(maxsize=2)
def _cached_schema(n: int) -> pa.Schema:
    spec = pauli_specification(n)
    gate = pa.struct([('name',pa.string()),('angle',pa.float64()),('target',pa.int8()),('num_qubits',pa.int8()),('control',pa.int8())])
    fields = [(name,pa.string()) for name in ('sample_id','run_id','generator_engine','generator_version','configuration_hash','software_version','schema_version','observable_ordering_version')]
    fields += [('sample_index',pa.uint64()),('attempt_index',pa.int32()),('master_seed',pa.uint64()),('n_qubits',pa.int8()),('initial_pauli_labels',pa.list_(pa.string(),n))]
    fields += [(name,pa.list_(gate)) for name in ('initial_preparation','basis_adaptation','ordered_gate_sequence')]
    fields += [(name,pa.int64()) for name in ('logical_circuit_depth','local_gate_count','controlled_gate_count')]
    fields += [('interaction_edges',pa.list_(pa.list_(pa.int8(),2)))]
    fields += [(name,pa.string()) for name in ('topology_group','preparation_family','angle_distribution_id','target_slocc_class','verified_slocc_class','classifier_version','validation_status','certificate_type','certificate_version','certificate_validation_status','split','state_group_id','split_group_key')]
    fields += [('concurrence',pa.float64()),('three_tangle',pa.float64()),('schmidt_singular_values',pa.list_(pa.list_(pa.float64(),2))),('pauli_expectations',pa.list_(pa.float64(),len(spec.labels)))]
    fields += [(name,pa.string()) for name in ('sampling_json','classification_json','certificate_json','pauli_validation_json','source_record_json','split_policy_json')]
    return pa.schema(fields,metadata={b'schema_version':SCHEMA_VERSION.encode(),b'pauli_specification':canonical_json(spec.to_record()).encode()})


def adapt_sample(sample, classification=None, reference=None, *, run_id: str,
                 state_group_id: str | None = None, split_proportions=(.8,.1,.1)) -> dict[str,Any]:
    """Accept a TargetedSample or ObservableEnrichment, or explicit attached results."""
    if hasattr(sample,'original_record'):
        source=sample.original_record
    else:
        source=sample.record
    classification = classification if classification is not None else getattr(sample,'classification',None)
    reference = reference if reference is not None else getattr(sample,'pauli_reference',None)
    if classification is None or reference is None:
        raise RecordValidationError('MISSING_VALIDATION')
    if source.get('acceptance_status','ACCEPTED')!='ACCEPTED':
        raise RecordValidationError('REJECTED_SOURCE')
    c,p = classification.to_record(),reference.to_record()
    n=source['n_qubits']; stages=source.get('operation_stages',{})
    initial=stages.get('initial_preparation',source['ordered_gate_sequence'][:source['preparation_gate_count']])
    cert=c['certificate']; group=state_group_id or source['sample_id']
    row={
        'sample_id':source['sample_id'],'run_id':run_id,'sample_index':source['sample_index'],
        'attempt_index':source.get('attempt_index'),'master_seed':source['master_seed'],'n_qubits':n,
        'generator_engine':source['generator_engine'],'generator_version':source['generator_version'],
        'configuration_hash':source['config_digest'],'software_version':SOFTWARE_VERSION,'schema_version':SCHEMA_VERSION,
        'observable_ordering_version':p['ordering_version'],'initial_pauli_labels':source['initial_pauli_labels'],
        'initial_preparation':initial,'basis_adaptation':stages.get('basis_adaptation'),
        'ordered_gate_sequence':source['ordered_gate_sequence'],'logical_circuit_depth':source['logical_circuit_depth'],
        'local_gate_count':source['local_gate_count'],'controlled_gate_count':source['controlled_gate_count'],
        'interaction_edges':source['interaction_edges'],'topology_group':source.get('topology_group'),
        'preparation_family':source.get('family'),'angle_distribution_id':source.get('angle_distribution_id'),
        'target_slocc_class':source.get('target_class'),'verified_slocc_class':c['verified_slocc_class'],
        'classifier_version':c['classifier_version'],'validation_status':c['validation_status'],
        'concurrence':c['concurrence'],'three_tangle':c['three_tangle'],'schmidt_singular_values':c['schmidt_singular_values'],
        'certificate_type':cert.get('type'),'certificate_version':None,
        'certificate_validation_status':cert.get('status'),'split':deterministic_split(group,split_proportions),
        'state_group_id':state_group_id,'split_group_key':group,'pauli_expectations':p['expectations'],
        'sampling_json':canonical_json({'config':source['sampling_config'],'distributions':source.get('sampling_distributions')}),
        'classification_json':canonical_json(c),'certificate_json':canonical_json(cert),
        'pauli_validation_json':canonical_json(p),'source_record_json':canonical_json(source),
        'split_policy_json':canonical_json({'version':'slocc_split_v1','proportions':list(split_proportions)}),
    }
    # Existing certificate types carry their version inside type/witness if supplied;
    # do not invent a separate version for legacy evidence.
    if cert.get('type')=='W_ROTATION_TEMPLATE_V1': row['certificate_version']='W_ROTATION_TEMPLATE_V1'
    validate_record(row,n)
    return row


def validate_record(row: dict, n: int | None = None) -> None:
    def require(ok, reason):
        if not ok: raise RecordValidationError(reason)
    try:
        n=row['n_qubits'] if n is None else n
        require(n in CLASSES and row['n_qubits']==n,'INVALID_QUBIT_COUNT')
        require(set(row)==set(dataset_schema(n).names),'INVALID_COLUMNS')
        require(row['schema_version']==SCHEMA_VERSION and row['software_version']==SOFTWARE_VERSION,'SCHEMA_VERSION_MISMATCH')
        require(row['validation_status']=='ACCEPTED' and row['verified_slocc_class'] in CLASSES[n],'CLASSIFICATION_NOT_ACCEPTED')
        c=json.loads(row['classification_json']); p=json.loads(row['pauli_validation_json']); s=json.loads(row['source_record_json']); cert=json.loads(row['certificate_json'])
        require(c['validation_status']=='ACCEPTED' and c['verified_slocc_class']==row['verified_slocc_class'] and c['n_qubits']==n,'CLASSIFICATION_MISMATCH')
        require(c['certificate']==cert and cert.get('status')==row['certificate_validation_status'] and cert.get('type')==row['certificate_type'],'CERTIFICATE_MISMATCH')
        if row['verified_slocc_class'] not in ('ENTANGLED','GHZ'):
            require(cert.get('status')=='VALIDATED' and cert.get('type') is not None,'BOUNDARY_CERTIFICATE_REQUIRED')
        if cert.get('status')=='VALIDATED':
            audit={k:v for k,v in cert.items() if k!='witness_sha256'}
            require(cert.get('witness_sha256')==sha256(json.dumps(audit,sort_keys=True).encode()).hexdigest(),'CERTIFICATE_DIGEST_MISMATCH')
            require(bool(cert.get('origin')) and cert.get('replay_match')=='EXACT' and isinstance(cert.get('witness'),dict),'INVALID_CERTIFICATE_PROVENANCE')
            if cert['type'] in ('DISCONNECTED_CIRCUIT','W_ROTATION_TEMPLATE_V1'):
                require(cert['witness']['operations']==row['ordered_gate_sequence'],'CERTIFICATE_LOG_MISMATCH')
        require(p['validation_status']=='VALIDATED' and p['n_qubits']==n,'REFERENCE_NOT_VALIDATED')
        spec=pauli_specification(n)
        require(row['observable_ordering_version']==spec.ordering_version==p['ordering_version'] and p['ordered_pauli_labels']==list(spec.labels),'ORDERING_MISMATCH')
        a=np.asarray(row['pauli_expectations'],dtype=np.float64)
        require(a.shape==(len(spec.labels),) and np.isfinite(a).all(),'INVALID_PAULI_VECTOR')
        require(np.array_equal(a,np.asarray(p['expectations'])),'REFERENCE_MISMATCH')
        require(np.isfinite(p['maximum_imaginary_residual']) and 0<=p['maximum_imaginary_residual']<=IMAGINARY_TOLERANCE,'NONREAL_REFERENCE')
        require(p['squared_expectation_sum']==float(a@a) and p['minimum_expectation']==float(a.min()) and p['maximum_expectation']==float(a.max()),'REFERENCE_DIAGNOSTICS_MISMATCH')
        require(np.max(np.abs(a))<=1+RANGE_TOLERANCE,'EXPECTATION_OUT_OF_RANGE')
        require(abs(float(a@a)-(2**n-1))<=squared_sum_tolerance(n),'PURE_STATE_SUM_MISMATCH')
        engine=row['generator_engine']; require(engine in ('exploratory','targeted'),'INVALID_ENGINE')
        config=(SamplingConfig if engine=='exploratory' else TargetedSamplingConfig)(**s['sampling_config'])
        require(config.digest==row['configuration_hash']==s['config_digest'],'CONFIGURATION_MISMATCH')
        for key in ('sample_id','sample_index','master_seed','n_qubits','generator_engine','generator_version','initial_pauli_labels','ordered_gate_sequence','logical_circuit_depth','local_gate_count','controlled_gate_count','interaction_edges'):
            require(row[key]==s[key],'SOURCE_MISMATCH_'+key.upper())
        identity={'master_seed':row['master_seed'],'sample_index':row['sample_index'],'config_digest':config.digest}
        require(row['sample_id']==engine+'-'+sha256(canonical_json(identity).encode()).hexdigest() and bool(row['run_id']),'INVALID_IDENTITY')
        require(row['generator_version']==('exploratory_v1' if engine=='exploratory' else 'targeted_v1'),'GENERATOR_VERSION_MISMATCH')
        for key in ('concurrence','three_tangle','schmidt_singular_values','classifier_version'):
            require(row[key]==c[key],'INVARIANT_MISMATCH')
        require(row['sampling_json']==canonical_json({'config':s['sampling_config'],'distributions':s.get('sampling_distributions')}),'SAMPLING_MISMATCH')
        require(row['topology_group']==s.get('topology_group') and row['preparation_family']==s.get('family') and row['angle_distribution_id']==s.get('angle_distribution_id'),'PROVENANCE_MISMATCH')
        require(row['attempt_index']==s.get('attempt_index'),'ATTEMPT_MISMATCH')
        for key in ('sample_index','master_seed'):
            require(type(row[key]) is int and 0<=row[key]<2**64,'INVALID_IDENTITY_RANGE')
        for op in row['ordered_gate_sequence']:
            require(Gate(**op).num_qubits==n,'INVALID_OPERATION')
        require(row['initial_preparation']==[g.to_record() for g in preparation_gates(row['initial_pauli_labels'])],'INITIAL_PREPARATION_MISMATCH')
        require(row['split'] in ('train','validation','test') and bool(row['split_group_key']),'INVALID_SPLIT')
        split_policy=json.loads(row['split_policy_json'])
        require(split_policy['version']=='slocc_split_v1' and row['split']==deterministic_split(row['split_group_key'],split_policy['proportions']),'SPLIT_ASSIGNMENT_MISMATCH')
        group=row['state_group_id']
        require(group is None or (isinstance(group,str) and bool(group)),'INVALID_STATE_GROUP')
        require(row['split_group_key']==(group if group is not None else row['sample_id']),'SPLIT_GROUP_MISMATCH')
        if engine=='targeted':
            require(row['target_slocc_class']==s['target_class']==row['verified_slocc_class'] and s['acceptance_status']=='ACCEPTED','TARGET_MISMATCH')
            require(row['basis_adaptation']==s['operation_stages']['basis_adaptation'],'ADAPTATION_MISMATCH')
            require(s['classification']==c and s['pauli_reference']==p,'ATTACHED_RESULT_MISMATCH')
        # Arrow enforces field widths, nested structure and float64 representation.
        pa.Table.from_pylist([row],schema=dataset_schema(n))
    except RecordValidationError: raise
    except (KeyError,TypeError,ValueError,OverflowError,pa.ArrowException) as exc:
        raise RecordValidationError('MALFORMED_RECORD',str(exc)) from exc
