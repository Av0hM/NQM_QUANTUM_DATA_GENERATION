"""Small deterministic Phase 2 pilot; retain aggregate statistics only."""
import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import platform
import resource
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from xpookynet_slocc.random_generator import SamplingConfig, generate_sample


def run_pilot(master_seed: int = 20261107, per_system: int = 1000) -> dict:
    """Round-robin topologies, exact counts, no retries or sample retention."""
    result = {"master_seed": master_seed, "requested_per_system": per_system,
              "environment": {"python": platform.python_version(),
                              **{p: version(p) for p in ("numpy", "qiskit")}},
              "memory_method": "Linux ru_maxrss process high-water RSS; includes interpreter/imports",
              "baseline_peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
              "timing_scope": "Generation and statistics after imports; no warmup subtraction",
              "systems": {}}
    started = time.perf_counter()
    for n in (2, 3):
        groups = ("G0", "G1", "G3") if n == 2 else ("G0", "G1", "G2", "G3")
        configs = {g: SamplingConfig(n, g, 16 if g == "G3" else 6,
                                    0 if g == "G0" else (12 if g == "G3" else 4)) for g in groups}
        gates, depths, labels, topologies, failures, combinations = (Counter() for _ in range(6))
        by_qubit = [Counter() for _ in range(n)]
        max_residual = 0.0
        system_start = time.perf_counter()
        for index in range(per_system):
            config = configs[groups[index % len(groups)]]
            try:
                sample = generate_sample(config, master_seed, index)
            except Exception as exc:
                failures[f"{type(exc).__name__}: {exc}"] += 1
                continue
            record = sample.record
            gates.update(op["name"] for op in record["ordered_gate_sequence"][record["preparation_gate_count"]:])
            depths[record["logical_circuit_depth"]] += 1
            labels.update(record["initial_pauli_labels"])
            for q, label in enumerate(record["initial_pauli_labels"]):
                by_qubit[q][label] += 1
            combinations["/".join(record["initial_pauli_labels"])] += 1
            topologies[config.topology_group] += 1
            max_residual = max(max_residual, record["simulation_validation"]["normalization_residual"])
        generated = sum(topologies.values())
        result["systems"][str(n)] = {
            "attempted": per_system, "generated": generated, "failure_count": sum(failures.values()),
            "rejection_count": sum(failures.values()), "failure_reasons": dict(failures),
            "configs": {g: c.to_record() for g, c in configs.items()},
            "gate_distribution_excluding_preparation": dict(sorted(gates.items())),
            "logical_depth_histogram_including_preparation": dict(sorted(depths.items())),
            "depth_min": min(depths) if depths else None, "depth_max": max(depths) if depths else None,
            "depth_mean": sum(k*v for k, v in depths.items()) / generated if generated else None,
            "initial_pauli_frequencies": dict(sorted(labels.items())),
            "initial_pauli_frequencies_by_qubit": [dict(sorted(c.items())) for c in by_qubit],
            "distinct_initial_products": len(combinations), "topology_coverage": dict(topologies),
            "max_normalization_residual": max_residual,
            "wall_seconds": time.perf_counter() - system_start}
    result["wall_seconds"] = time.perf_counter() - started
    result["peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New JSON summary path; refuses overwrite")
    args = parser.parse_args()
    if args.output and args.output.exists():
        parser.error("Output already exists; choose a new path")
    result = run_pilot()
    encoded = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x") as stream:
            stream.write(encoded + "\n")
    else:
        print(encoded)
    for n, stats in result["systems"].items():
        print(f"{n}Q: {stats['generated']} generated, {stats['failure_count']} failures, "
              f"depth mean={stats['depth_mean']:.3f}, time={stats['wall_seconds']:.3f}s")
    print(f"Peak process RSS: {result['peak_rss_mib']:.2f} MiB")
    if any(stats["failure_count"] for stats in result["systems"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
