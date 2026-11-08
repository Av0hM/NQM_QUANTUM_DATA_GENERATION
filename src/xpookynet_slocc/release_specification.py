"""Explicit release policy layered over unchanged scientific generation configs."""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
import math
from .classification_policy import DEFAULT_POLICY
from .dataset_pipeline import validate_run_config, environment
from .dataset_schema import CLASSES
from .observables import pauli_specification
from .random_generator import canonical_json

VERSION = 'slocc_release_v1'
QUALITY_DEFAULTS = {
    'near_duplicate_fidelity': .999, 'identity_infidelity_tolerance': 1e-12,
    'fingerprint_decimals': 10, 'block_width': .25, 'max_candidates_per_record': 128,
    'max_reported_pairs': 100, 'initial_marginal_relative_deviation_warn': .25,
    'rejection_rate_warn': .10, 'invariant_std_warn': .03,
    'minimum_group_for_distribution_warning': 100,
}

def validate_release(spec: dict) -> dict:
    result=json.loads(canonical_json(spec))
    if result['version'] != VERSION: raise ValueError('Unsupported release specification')
    result['generation']=validate_run_config(result['generation'])
    if result['classes'] != {str(n):sorted(v) for n,v in CLASSES.items()}: raise ValueError('Invalid taxonomy')
    if result['observable_specifications'] != {str(n):pauli_specification(n).to_record() for n in CLASSES}: raise ValueError('Ordering mismatch')
    if result['numerical_policy'] != asdict(DEFAULT_POLICY): raise ValueError('Numerical policy must remain unchanged')
    q=result['quality']
    if set(q)!=set(QUALITY_DEFAULTS): raise ValueError('Unknown quality policy')
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in q.values()): raise ValueError('Invalid quality threshold')
    if not 0<q['near_duplicate_fidelity']<1-q['identity_infidelity_tolerance']<1: raise ValueError('Invalid fidelity thresholds')
    for k in ('fingerprint_decimals','max_candidates_per_record','max_reported_pairs','minimum_group_for_distribution_warning'):
        if type(q[k]) is not int: raise ValueError('Integer quality bound required')
    if q['fingerprint_decimals']>14: raise ValueError('Fingerprint precision exceeds policy')
    quotas=Counter()
    for j in result['generation']['jobs']:
        if j['engine']=='targeted': quotas[j['config']['target_class']]+=j['count']
    if set(quotas)!=set.union(*CLASSES.values()) or any(v<=0 for v in quotas.values()): raise ValueError('Every targeted class requires a positive quota')
    if dict(quotas)!=result['targeted_quotas']: raise ValueError('Quota provenance mismatch')
    b=result['budget']
    required={'max_accepted','max_attempts','max_disk_bytes','reserve_bytes','max_rss_mib','max_runtime_seconds','max_shards','checkpoint_seconds'}
    if set(b)!=required or any(type(v) is not int or v<=0 for v in b.values()): raise ValueError('Positive integer budgets required')
    if result['split_policy']!={'version':'slocc_split_v1','proportions':result['generation']['split_proportions'],'group':'explicit lineage when supplied, otherwise sample_id'}: raise ValueError('Split policy mismatch')
    if result['distribution_claim']!='configured circuit ensembles; not Haar-uniform': raise ValueError('Distribution claim mismatch')
    return result


def release_digest(spec: dict) -> str:
    return sha256(canonical_json(validate_release(spec)).encode()).hexdigest()


def make_release(config: dict) -> dict:
    config=validate_run_config(config)
    quotas=Counter()
    for j in config['jobs']:
        if j['engine']=='targeted': quotas[j['config']['target_class']]+=j['count']
    return validate_release({'version':VERSION,'generation':config,
        'classes':{str(n):sorted(v) for n,v in CLASSES.items()},'targeted_quotas':dict(quotas),
        'observable_specifications':{str(n):pauli_specification(n).to_record() for n in CLASSES},
        'numerical_policy':asdict(DEFAULT_POLICY),'quality':QUALITY_DEFAULTS,
        'quality_rationale':{'identity':'Numerical equivalence tolerance, not symbolic identity proof',
            'near_duplicate':'.999 is a conservative review threshold, not invalidity',
            'coverage':'25% marginal deviation, 10% rejection and std<.03 trigger review only with >=100 samples'},
        'distribution_claim':'configured circuit ensembles; not Haar-uniform',
        'initial_policy':{'labels':['X+','X-','Y+','Y-','Z+','Z-'],'selection':'independent uniform per qubit',
            'targeted_adaptation':'explicit inverse preparation; no ideal final-state dependence conditional on core/local draws'},
        'split_policy':{'version':'slocc_split_v1','proportions':config['split_proportions'],'group':'explicit lineage when supplied, otherwise sample_id'},
        'feature_roles':{'inputs':'only an explicitly selected observed Pauli subset in a future experiment',
            'targets':'hidden entries of the complete Pauli vector; never expose them as inputs',
            'labels':'verified SLOCC class is auxiliary ground truth',
            'excluded_metadata':'engine, family, depth, gate counts, initial labels, certificates and quality diagnostics'},
        'budget':{'max_accepted':13000,'max_attempts':80000,'max_disk_bytes':2_000_000_000,
            'reserve_bytes':1_000_000_000,'max_rss_mib':2048,'max_runtime_seconds':3600,'max_shards':1000,'checkpoint_seconds':60},
        'provenance':environment()})
