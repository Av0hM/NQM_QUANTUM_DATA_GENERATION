"""Small-pilot diversity diagnostics, not a streaming production deduplicator.

Pairwise comparisons retain O(N^2) values. Use only bounded research groups.
State copies are normalized for fidelity diagnostics; stored samples are untouched.
"""
from hashlib import sha256
from typing import Sequence
import numpy as np

from .random_generator import canonical_json


def numeric_summary(values) -> dict:
    values = np.asarray(list(values),dtype=float)
    if not len(values):
        return {'count':0,'minimum':None,'mean':None,'maximum':None,'std':None}
    if not np.isfinite(values).all():
        raise ValueError('Diagnostic summaries require finite values')
    low,high = float(values.min()),float(values.max())
    # Near-constant values around one may span fewer than ten binary64 ULPs.
    # Pad only histogram edges; measured extrema/moments are never changed.
    padding = max(abs(low),abs(high),1.0)*1e-12 if high-low <= 64*np.finfo(float).eps*max(abs(low),abs(high)) else 0.0
    if low == high:
        padding = max(abs(low),1.0)*1e-12
    counts,edges = np.histogram(values,bins=10,range=(low-padding,high+padding))
    return {'count':int(len(values)),'minimum':float(values.min()),'mean':float(values.mean()),
            'maximum':float(values.max()),'std':float(values.std()),
            'quantiles_05_50_95':np.quantile(values,[.05,.5,.95]).tolist(),
            'histogram_counts':counts.tolist(),'histogram_edges':edges.tolist()}


def summarize_targeted_diversity(samples: Sequence) -> dict:
    if not samples:
        return {'samples':0}
    n = samples[0].record['n_qubits']
    if any(not sample.accepted or sample.record['n_qubits'] != n for sample in samples):
        raise ValueError('Diversity diagnostic requires accepted samples of one size')
    states = np.array([s.statevector.data for s in samples])
    states = states/np.linalg.norm(states,axis=1)[:,None]
    fingerprints = set()
    for state in states:
        pivot = int(np.argmax(np.abs(state)))
        canonical = state*np.exp(-1j*np.angle(state[pivot]))
        rounded = np.round(np.concatenate((canonical.real,canonical.imag)),10)
        rounded[rounded==0] = 0  # canonicalize signed zeros in serialized fingerprints
        fingerprints.add(sha256(rounded.tobytes()).hexdigest())
    overlaps = np.abs(states.conj()@states.T)**2
    pairs = overlaps[np.triu_indices(len(samples),1)]
    references = {'zero_product':np.eye(1,2**n,0,dtype=complex)[0]}
    ghz = np.zeros(2**n,complex)
    ghz[[0,-1]]=1/np.sqrt(2)
    references['Bell' if n==2 else 'GHZ']=ghz
    if n==3:
        w=np.zeros(8,complex)
        w[[1,2,4]]=1/np.sqrt(3)
        references['W']=w
    canonical_overlap={}
    for name,state in references.items():
        fidelities=np.abs(states.conj()@state)**2
        canonical_overlap[name]={'mean_fidelity':float(fidelities.mean()),'max_fidelity':float(fidelities.max()),
                                 'fraction_above_0_99':float(np.mean(fidelities>.99))}
    paulis=np.array([s.pauli_reference.expectations for s in samples])
    component_std=paulis.std(axis=0)
    parameters={sha256(canonical_json(s.record['sampled_parameters']).encode()).hexdigest() for s in samples}
    return {'samples':len(samples),'distinct_parameter_configurations':len(parameters),
            'distinct_global_phase_canonical_fingerprints_10dp':len(fingerprints),
            'possible_duplicate_pairs_fidelity_at_least_1_minus_1e_10':int(np.sum(pairs>=1-1e-10)),
            'maximum_pairwise_fidelity':float(pairs.max()) if len(pairs) else None,
            'pauli_component_standard_deviations':component_std.tolist(),
            'mean_pauli_component_std':float(component_std.mean()),
            'minimum_pauli_component_std':float(component_std.min()),
            'maximum_pauli_component_std':float(component_std.max()),
            'fidelity_to_canonical_references':canonical_overlap,
            'limitations':'10dp fingerprints and fidelity tolerance are diagnostics, not certified deduplication; canonical overlaps are basis dependent'}
