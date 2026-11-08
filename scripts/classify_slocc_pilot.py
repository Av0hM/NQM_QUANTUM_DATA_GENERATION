"""Replay the saved Phase 2 configuration; classify once, never rebalance."""
import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from xpookynet_slocc.classification_policy import DEFAULT_POLICY
from xpookynet_slocc.random_generator import SamplingConfig, generate_sample
from xpookynet_slocc.slocc_classifier import classify_generated_sample


class Distribution:
    """Bounded-memory summary including explicitly labeled upper-bound bins."""
    bounds = (1e-14, 1e-12, 1e-10, 1e-8, 1e-6, 1e-4, .001, .01, .1, .25, .5, 1.000000000001)

    def __init__(self):
        self.count = 0
        self.total = 0.0
        self.minimum = None
        self.maximum = None
        self.histogram = Counter()

    def add(self, x):
        self.count += 1
        self.total += x
        self.minimum = x if self.minimum is None else min(self.minimum, x)
        self.maximum = x if self.maximum is None else max(self.maximum, x)
        self.histogram[next((f"<= {b:g}" for b in self.bounds if x <= b), "overflow")] += 1

    def record(self):
        return {"count": self.count, "min": self.minimum, "max": self.maximum,
                "mean": self.total/self.count if self.count else None,
                "histogram_disjoint_upper_bound_bins": dict(self.histogram)}


def run(source: Path):
    original = json.loads(source.read_text())
    report = {"phase2_source_sha256": sha256(source.read_bytes()).hexdigest(),
              "master_seed": original['master_seed'], "policy": asdict(DEFAULT_POLICY),
              "environment": {"python": platform.python_version(), **{p: version(p) for p in ('numpy','qiskit')}},
              "classifier_version": "pure_slocc_v1", "systems": {}}
    started = time.perf_counter()
    for n in (2, 3):
        configs = {g: SamplingConfig(**c) for g, c in original['systems'][str(n)]['configs'].items()}
        groups = list(configs)
        statuses, reasons = Counter(), Counter()
        labels = {label: 0 for label in (('SEPARABLE','ENTANGLED') if n == 2 else
                  ('FULLY_SEPARABLE','BISEPARABLE_Q0','BISEPARABLE_Q1','BISEPARABLE_Q2','W','GHZ'))}
        by_group = {g: Counter() for g in groups}
        c_values, t_values, min_s = Distribution(), Distribution(), Distribution()
        per_cut = [Distribution() for _ in range(1 if n == 2 else 3)]
        rejected_diagnostics = {}
        seconds = 0.0
        ids = sha256()
        for index in range(original['requested_per_system']):
            group = groups[index % len(groups)]
            sample = generate_sample(configs[group], original['master_seed'], index)
            ids.update(sample.record['sample_id'].encode())
            before = time.perf_counter()
            result = classify_generated_sample(sample)
            seconds += time.perf_counter()-before
            statuses[result.validation_status] += 1
            if result.verified_slocc_class:
                labels[result.verified_slocc_class] += 1
            if result.rejection_reason:
                reasons[result.rejection_reason] += 1
                diagnostics = rejected_diagnostics.setdefault(result.rejection_reason,
                    {key: Distribution() for key in ('concurrence', 'three_tangle', 'minimum_schmidt')})
                for key in ('concurrence', 'three_tangle'):
                    value = getattr(result, key)
                    if value is not None:
                        diagnostics[key].add(value)
                if result.schmidt_singular_values:
                    diagnostics['minimum_schmidt'].add(min(s[1] for s in result.schmidt_singular_values))
            by_group[group][result.verified_slocc_class or result.validation_status] += 1
            if result.concurrence is not None:
                c_values.add(result.concurrence)
            if result.three_tangle is not None:
                t_values.add(result.three_tangle)
            if result.schmidt_singular_values:
                min_s.add(min(s[1] for s in result.schmidt_singular_values))
                for summary, singular in zip(per_cut, result.schmidt_singular_values, strict=True):
                    summary.add(singular[1])
        report['systems'][str(n)] = {
            'attempted': original['requested_per_system'], 'statuses': dict(statuses),
            'accepted_classes': labels, 'rejection_reasons': dict(reasons),
            'by_topology': {g: dict(c) for g, c in by_group.items()},
            'rejected_diagnostics': {reason: {k: v.record() for k, v in values.items()}
                                     for reason, values in rejected_diagnostics.items()},
            'concurrence': c_values.record(), 'three_tangle': t_values.record(),
            'minimum_schmidt_coefficient': min_s.record(),
            'schmidt_small_coefficient_by_cut': [s.record() for s in per_cut],
            'classification_seconds_including_certificate_replay': seconds,
            'classifications_per_second': original['requested_per_system']/seconds,
            'sample_identity_sequence_sha256': ids.hexdigest(),
            'unexpected_inconsistencies': reasons['INCONSISTENT_INVARIANTS']}
    report['total_seconds_including_generation'] = time.perf_counter()-started
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Refusing to overwrite existing output')
    report = run(ROOT/'docs/slocc_phase2_pilot.json')
    with args.output.open('x') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write('\n')
    for n, data in report['systems'].items():
        print(n, data['accepted_classes'], data['statuses'], data['rejection_reasons'])
    if any(data['unexpected_inconsistencies'] for data in report['systems'].values()):
        raise SystemExit('Unexpected invariant inconsistencies')


if __name__ == '__main__':
    main()
