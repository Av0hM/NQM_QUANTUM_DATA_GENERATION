"""Two reproducible Phase 4 passes, aggregate-only output and separate profiling."""
import argparse
from collections import Counter
import cProfile
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import pstats
import resource
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xpookynet_slocc.observables import compute_pauli_expectations, pauli_specification
from xpookynet_slocc.random_generator import SamplingConfig, generate_sample
from xpookynet_slocc.slocc_classifier import classify_generated_sample


def run_once(source: dict) -> dict:
    report = {'systems': {}, 'baseline_peak_process_rss_mib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    start = time.perf_counter()
    for n in (2,3):
        configs = {g: SamplingConfig(**c) for g,c in source['systems'][str(n)]['configs'].items()}
        groups = list(configs)
        statuses, classes, rejections, reference_failures = (Counter() for _ in range(4))
        times = {key: 0.0 for key in ('generation_seconds','classification_seconds','pauli_reference_seconds')}
        residuals = {key: {'sum':0.0,'maximum':0.0} for key in ('squared_sum_residual','imaginary_residual')}
        ids, content = sha256(), sha256()
        content.update(json.dumps(pauli_specification(n).to_record(),sort_keys=True).encode())
        validated = 0
        system_start = time.perf_counter()
        for index in range(source['requested_per_system']):
            config = configs[groups[index % len(groups)]]
            tick = time.perf_counter()
            sample = generate_sample(config,source['master_seed'],index)
            times['generation_seconds'] += time.perf_counter()-tick
            ids.update(sample.record['sample_id'].encode())
            content.update(sample.record['sample_id'].encode())
            tick = time.perf_counter()
            classification = classify_generated_sample(sample)
            times['classification_seconds'] += time.perf_counter()-tick
            statuses[classification.validation_status] += 1
            content.update(json.dumps([classification.validation_status,classification.verified_slocc_class,
                                       classification.rejection_reason]).encode())
            if classification.validation_status != 'ACCEPTED':
                rejections[classification.rejection_reason] += 1
                continue
            classes[classification.verified_slocc_class] += 1
            tick = time.perf_counter()
            reference = compute_pauli_expectations(sample.statevector,n)
            times['pauli_reference_seconds'] += time.perf_counter()-tick
            content.update(reference.validation_status.encode())
            if reference.validation_status != 'VALIDATED':
                reference_failures[reference.rejection_reason] += 1
                continue
            validated += 1
            content.update(reference.expectations.astype('<f8',copy=False).tobytes())
            for key,value in (('squared_sum_residual',reference.validation_diagnostics['squared_sum_residual']),
                              ('imaginary_residual',reference.maximum_imaginary_residual)):
                residuals[key]['sum'] += value
                residuals[key]['maximum'] = max(residuals[key]['maximum'],value)
        for values in residuals.values():
            values['mean'] = values.pop('sum') / validated if validated else None
        end_to_end = time.perf_counter()-system_start
        report['systems'][str(n)] = {
            'attempted': source['requested_per_system'], 'classification_statuses':dict(statuses),
            'accepted_class_counts':dict(classes), 'classification_rejections':dict(rejections),
            'validated_reference_vectors':validated, 'reference_failures':dict(reference_failures),
            'reference_values':validated*(4**n-1), 'numerical_residuals':residuals,
            **times, 'end_to_end_seconds':end_to_end,
            'reference_vectors_per_second':validated/times['pauli_reference_seconds'] if validated else None,
            'mean_seconds_per_reference_vector':times['pauli_reference_seconds']/validated if validated else None,
            'sample_identity_sequence_sha256':ids.hexdigest(), 'classification_and_reference_sha256':content.hexdigest()}
    report['end_to_end_seconds'] = time.perf_counter()-start
    report['peak_process_rss_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    return report


def profile_reference() -> dict:
    # Profile separately: do not include profiler overhead in pilot timings.
    states = [generate_sample(SamplingConfig(n,'G3',8,4),123,i).statevector for n in (2,3) for i in range(40)]
    profiler = cProfile.Profile()
    profiler.enable()
    for state in states:
        compute_pauli_expectations(state)
    profiler.disable()
    stats = pstats.Stats(profiler)
    ranked = sorted(stats.stats.items(),key=lambda item:item[1][3],reverse=True)[:12]
    return {'vectors':len(states), 'profiling_excluded_from_pilot_timings':True,
            'top_cumulative_functions':[{'function':f'{Path(key[0]).name}:{key[1]}:{key[2]}',
                'calls':value[1],'self_seconds':value[2],'cumulative_seconds':value[3]} for key,value in ranked]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/slocc_phase4_pilot.json')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Refusing to overwrite an existing report')
    source_path = ROOT/'docs/slocc_phase2_pilot.json'
    source = json.loads(source_path.read_text())
    previous = json.loads((ROOT/'docs/slocc_phase3_pilot.json').read_text())
    runs = [run_once(source),run_once(source)]
    matching = True
    regression = True
    for n in ('2','3'):
        a,b = (run['systems'][n] for run in runs)
        matching &= all(a[key] == b[key] for key in ('classification_and_reference_sha256','classification_statuses',
            'accepted_class_counts','classification_rejections','reference_failures','numerical_residuals'))
        regression &= a['sample_identity_sequence_sha256'] == previous['systems'][n]['sample_identity_sequence_sha256']
        regression &= a['classification_statuses'] == previous['systems'][n]['statuses']
        regression &= all(a['accepted_class_counts'].get(label,0) == count
                          for label,count in previous['systems'][n]['accepted_classes'].items())
    result = {'source_phase2_sha256':sha256(source_path.read_bytes()).hexdigest(),
              'master_seed':source['master_seed'],
              'environment':{'python':platform.python_version(),**{p:version(p) for p in ('numpy','qiskit')}},
              'specifications':{str(n):pauli_specification(n).to_record() for n in (2,3)},
              'measurement_notes':'perf_counter stages; end-to-end includes counters/hashing, excludes imports/report serialization. '
                                  'Linux ru_maxrss includes interpreter and dependencies; second pass peak is cumulative process high-water.',
              'runs':runs,'exact_reference_reproducibility':bool(matching),
              'phase3_regression_matches':bool(regression),'reference_profile':profile_reference()}
    with args.output.open('x') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
    for index,run in enumerate(runs):
        print('Run',index+1)
        for n,data in run['systems'].items():
            print(n,'Q:',data['validated_reference_vectors'],'references;',data['reference_failures'],
                  f"{data['reference_vectors_per_second']:.1f} vectors/s")
    print('Exact reproducibility:',matching,'Phase 3 regression:',regression)
    if not matching or not regression or any(data['reference_failures'] for run in runs for data in run['systems'].values()):
        raise SystemExit('Pilot validation failed; see aggregate report')


if __name__ == '__main__':
    main()
