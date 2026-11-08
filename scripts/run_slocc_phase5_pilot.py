"""Two class-balanced targeted pilot passes; aggregate statistics only."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import resource
import sys
import time

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xpookynet_slocc.targeted_generator import TargetedSamplingConfig,generate_targeted_sample
from xpookynet_slocc.targeted_templates import TARGET_CLASSES
from xpookynet_slocc.targeted_diagnostics import numeric_summary,summarize_targeted_diversity
from xpookynet_slocc.random_generator import canonical_json


def pilot_configs(n,label):
    kwargs={'local_rotation_layers':2,'max_attempts':3,'boundary_margin':.03}
    if label=='W':
        return [TargetedSamplingConfig(n,label,family,amplitude_distribution='margin_dirichlet_squared_v1',**kwargs)
                for family in ('single_excitation_w','vacuum_w')]
    distribution='uniform_amplitude_angles_v1' if label in ('SEPARABLE','FULLY_SEPARABLE') else 'stratified_strength_v1'
    return [TargetedSamplingConfig(n,label,amplitude_distribution=distribution,**kwargs)]


def one_pass(per_class=200,master_seed=20261107):
    report={'per_class_quota':per_class,'master_seed':master_seed,'classes':{},
            'baseline_peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    started=time.perf_counter()
    for n,labels in TARGET_CLASSES.items():
        for label in labels:
            configs=pilot_configs(n,label)
            accepted=[]
            attempts,reasons,families,certificate_status,pauli_status,gates,initial,depths= (Counter() for _ in range(8))
            history_hash=sha256()
            class_start=time.perf_counter()
            requested=0
            family_attempts=Counter()
            family_rejections=Counter()
            for index in range(2*per_class):  # explicit pilot request budget, no unbounded quota search
                if len(accepted)==per_class:
                    break
                config=configs[index%len(configs)]
                sample=generate_targeted_sample(config,master_seed,index)
                requested+=1
                history_hash.update(canonical_json(sample.record).encode())
                counts=sample.record['attempt_counts']
                attempts.update({key:counts[key] for key in ('attempted','accepted','rejected')})
                reasons.update(counts['rejection_reasons'])
                family_attempts[config.family]+=counts['attempted']
                family_rejections[config.family]+=counts['rejected']
                if not sample.accepted:
                    continue
                accepted.append(sample)
                families[config.family]+=1
                certificate_status[sample.classification.certificate['status']]+=1
                pauli_status[sample.pauli_reference.validation_status]+=1
                gates.update(op['name'] for op in sample.record['ordered_gate_sequence'])
                initial.update(sample.record['initial_pauli_labels'])
                depths[sample.record['logical_circuit_depth']]+=1
            generation_seconds=time.perf_counter()-class_start
            all_angles=[op['angle'] for s in accepted for op in s.record['ordered_gate_sequence']]
            random_angles=[op['angle'] for s in accepted for op in s.record['operation_stages']['local_randomization']]
            residuals={key:numeric_summary(s.record['targeted_validation'][key] for s in accepted)
                       for key in ('analytical_state_residual','invariant_residual')}
            residuals['pauli_squared_sum']=numeric_summary(s.pauli_reference.validation_diagnostics['squared_sum_residual'] for s in accepted)
            residuals['norm_squared']=numeric_summary(s.record['simulation_validation']['normalization_residual'] for s in accepted)
            invariant={key:numeric_summary(getattr(s.classification,key) for s in accepted if getattr(s.classification,key) is not None)
                       for key in ('concurrence','three_tangle')}
            invariant['pair_concurrence']=numeric_summary(s.record['targeted_validation']['actual_invariant'] for s in accepted
                                                        if s.record['targeted_validation'].get('invariant_name')=='pair_concurrence')
            spectra={f'q{q}':{'large':numeric_summary(s.classification.schmidt_singular_values[q][0] for s in accepted),
                             'small':numeric_summary(s.classification.schmidt_singular_values[q][1] for s in accepted)}
                     for q in range(1 if n==2 else 3)}
            by_family={family:{'accepted':count,'attempts':family_attempts[family],
                               'rejected_attempts':family_rejections[family],
                               'core_amplitudes':numeric_summary(x for s in accepted if s.record['family']==family
                                                                 for x in s.record['sampled_parameters']['amplitudes']),
                               'diversity':summarize_targeted_diversity([s for s in accepted if s.record['family']==family])}
                       for family,count in families.items()}
            report['classes'][label]={'n_qubits':n,'configurations':[c.to_record() for c in configs],
                'requested_sample_ids':requested,'accepted':len(accepted),'attempts':dict(attempts),
                'rejection_reasons':dict(reasons),'family_summary':by_family,
                'certificate_status':dict(certificate_status),'pauli_reference_status':dict(pauli_status),
                'invariant_distributions':invariant,'schmidt_spectra':spectra,'numerical_residuals':residuals,
                'depth_histogram':dict(sorted(depths.items())),'depth_summary':numeric_summary(s.record['logical_circuit_depth'] for s in accepted),
                'gate_family_frequencies':dict(gates),'all_gate_angle_distribution':numeric_summary(all_angles),
                'sampled_local_euler_angle_distribution':numeric_summary(random_angles),'initial_pauli_frequencies':dict(initial),
                'distinct_initial_configurations':len({tuple(s.record['initial_pauli_labels']) for s in accepted}),
                'record_sequence_sha256':history_hash.hexdigest(),'diversity':summarize_targeted_diversity(accepted),
                'generation_validation_seconds':generation_seconds,'class_seconds_including_diversity':time.perf_counter()-class_start}
            print(label,len(accepted),'accepted;',attempts['rejected'],'rejected attempts',flush=True)
    report['wall_seconds']=time.perf_counter()-started
    report['peak_process_rss_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--per-class',type=int,default=200)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/slocc_phase5_pilot.json')
    args=parser.parse_args()
    if args.per_class<1 or args.output.exists():
        parser.error('Positive quota and a new output path required')
    runs=[one_pass(args.per_class),one_pass(args.per_class)]
    identical=all(runs[0]['classes'][label]['record_sequence_sha256']==runs[1]['classes'][label]['record_sequence_sha256']
                  for label in runs[0]['classes'])
    quotas=all(data['accepted']==args.per_class for run in runs for data in run['classes'].values())
    report={'generator_version':'targeted_v1','environment':{'python':platform.python_version(),**{p:version(p) for p in ('numpy','qiskit')}},
            'measurement_notes':'Linux ru_maxrss process high-water including dependencies; second run memory is cumulative. Diversity uses bounded pilot groups, not production streaming.',
            'runs':runs,'exact_record_reproducibility':identical,'all_quotas_met':quotas}
    with args.output.open('x') as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print('Reproducible:',identical,'Quotas met:',quotas)
    if not identical or not quotas:
        raise SystemExit('Pilot checks failed')


if __name__=='__main__':
    main()
