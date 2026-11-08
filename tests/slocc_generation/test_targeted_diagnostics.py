from dataclasses import replace
import numpy as np
import pytest
from qiskit.quantum_info import Statevector
from xpookynet_slocc.targeted_diagnostics import numeric_summary,summarize_targeted_diversity
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig,generate_targeted_sample


@pytest.mark.parametrize('values',[[0.]*10,[1.]*10,[1.,np.nextafter(1.,2.)],[1e-17,2e-17,0.]])
def test_near_constant_histogram(values):
    result=numeric_summary(values)
    assert sum(result['histogram_counts'])==len(values)
    assert result['minimum']==min(values)
    assert result['maximum']==max(values)


def test_duplicate_detection_global_phase():
    sample=generate_targeted_sample(TargetedSamplingConfig(3,'W'),3,0)
    phased=replace(sample,statevector=Statevector(sample.statevector.data*np.exp(.73j)))
    report=summarize_targeted_diversity([sample,phased])
    assert report['distinct_global_phase_canonical_fingerprints_10dp']==1
    assert report['possible_duplicate_pairs_fidelity_at_least_1_minus_1e_10']==1
    assert report['distinct_parameter_configurations']==1
    assert report['mean_pauli_component_std']==0


def test_diverse_targeted_states():
    samples=[generate_targeted_sample(TargetedSamplingConfig(2,'ENTANGLED'),3,i) for i in range(12)]
    report=summarize_targeted_diversity(samples)
    assert report['distinct_parameter_configurations']==12
    assert report['distinct_global_phase_canonical_fingerprints_10dp']==12
    assert report['possible_duplicate_pairs_fidelity_at_least_1_minus_1e_10']==0
    assert report['mean_pauli_component_std']>.1
