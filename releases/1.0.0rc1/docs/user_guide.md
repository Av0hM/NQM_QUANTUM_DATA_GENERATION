# Standalone user guide — 1.0.0rc1

## Purpose and installation

Generate ideal pure 2Q/3Q quantum states, independently verified SLOCC classes and complete Pauli expectation references on a Linux CPU. Use exploratory circuits to study an explicitly configured ensemble; use targeted families to control class representation. Do not conflate their distributions.

Install the supplied wheel into a new environment; keep existing working environments intact:

```bash
python3 --version
python3 -m venv .venv-generator
source .venv-generator/bin/activate
python -m pip install /path/to/xpookynet_slocc-1.0.0rc1-py3-none-any.whl
xpookynet-slocc version
xpookynet-slocc --help
```

Runtime requirements: NumPy, Qiskit and PyArrow; no Aer, TensorFlow, CUDA or ML stack. Optional extras from a source checkout: `pip install '.[dev]'`, `pip install '.[notebooks]'`, `pip install '.[visualization]'`. Declared lower bounds are compatibility targets, not a tested minimum-version matrix. The validated reference versions are recorded in `reference_environment.json` and `reference_requirements.txt`. Only Linux/Python 3.14 was executed for this candidate; Python 3.11–3.13 remains unverified.

Licensing approval is pending. Artifacts are for authorized local research review; no license grant, PyPI publication or public redistribution approval is implied.

## Copy packaged examples

```bash
python - <<'PY'
from importlib.resources import files
from pathlib import Path
examples = files('xpookynet_slocc').joinpath('examples')
Path('example.json').write_text(examples.joinpath('mixed_source.json').read_text())
PY
xpookynet-slocc generate --config example.json --output-dir ./runs --run-id demo --dry-run
xpookynet-slocc generate --config example.json --output-dir ./runs --run-id demo
```

Examples: `exploratory_2q.json`, `exploratory_3q.json` (G0–G3), `eight_class_targeted.json` (all eight categories, both W families), `mixed_source.json` (separate engines, not mixed quantum states). All are small, with explicit seeds, generator versions, backend, sampling, storage, split proportions and budgets.

A CLI config wraps the unchanged scientific run configuration under `generation`, alongside `version`, `generator_versions`, and positive integer `budget` fields. Exploratory `count` means requests; targeted `count` means accepted quota, bounded by `max_requests` and internal per-request attempts. `start_index` and `index_step` preserve stable sample streams. Do not edit sampling or numerical policies to force quota acceptance.

Recommended backend: Qiskit statevector plus bitmask observables. The default scientific APIs remain Qiskit reference behavior. Batch/shard sizes control bounded buffering and durability checkpoints. Budget estimates are conservative planning assumptions; disk, RSS and runtime checks occur at publication hooks and are soft limits, not OS quotas. Dry-run validates configuration and available space without generation. No implicit generation occurs without arguments.

## Inspect, verify, audit

```bash
xpookynet-slocc inspect --run-dir ./runs/demo
xpookynet-slocc verify --run-dir ./runs/demo --report ./verification.json
```

Inspect reads a manifest summary and explicitly reports verification not performed. Verify checks manifest/configuration digests, commit/work coverage, checksums, schemas, sample-ID uniqueness, accepted scientific records, canonical Pauli ordering, certificates, split provenance and rejection evidence without modifying the dataset. An incomplete run must be resumed before final verification. Report files are created exclusively; existing paths are never overwritten.

A scientific audit requires the existing complete release specification, which intentionally includes positive targeted quotas for all eight classes. It is not a generic single-class audit policy. For the packaged mixed-source/eight-class example:

```bash
python - <<'PY'
import json
from xpookynet_slocc.release_specification import make_release
config = json.load(open('example.json'))
with open('scientific-spec.json', 'x') as f:
    json.dump(make_release(config['generation']), f, indent=2)
PY
xpookynet-slocc audit --run-dir ./runs/demo --spec scientific-spec.json --report audit.json
```

Use `verify` for smaller partial-class examples. Freeze the audit specification with the generation environment; do not create a new provenance claim for an old run under changed source. WARN is usable evidence with limitations, not an approval or proof of broad manifold coverage.

## Resume and diagnostic export

```bash
xpookynet-slocc resume --config example.json --output-dir ./runs --run-id demo
xpookynet-slocc export-csv --shard ./runs/demo/exploratory/2q/SHARD.parquet --output small.csv --max-rows 100
```

Use the actual shard name from the manifest. Repeat `--shard` for same-schema files, with total rows at most the explicit limit (maximum 10,000). CSV is for small diagnostics, not production. Existing CSV paths are refused.

To demonstrate a safe checkpoint, generate a fresh run with `--stop-after-commits 1`, then resume it. Existing run IDs cannot be overwritten. Resume preserves committed IDs and rejection accounting; a changed source digest, environment or scientific configuration is rejected. Resource ceilings may be reviewed separately; increasing a budget does not change random choices. Keep original command/config files with the release evidence.

## Interpreting data

2Q classes: SEPARABLE, ENTANGLED. 3Q: FULLY_SEPARABLE, BISEPARABLE_Q0/Q1/Q2, W, GHZ. Biseparable index identifies the separated physical qubit. Initial labels are q0-first; Pauli strings are rightmost-q0. Full references contain 15/63 ideal float64 values; these are not shot estimates.

Rejections are numerical/validation outcomes, not extra physical classes. Certificates are auditable ideal-model evidence, not merely requested labels and not interval proofs. W is never accepted just because a computed tangle is small. Complete vectors obey sum(m²)=3/7; that scalar test alone cannot validate arbitrary putative state data.

Exploratory initial labels physically influence preparation. Targeted basis adaptation explicitly inverts initialization; label variation is not independent state diversity. Local Euler rotations preserve entanglement invariants. Generalized-GHZ and W families have disclosed coverage restrictions; sampling is not Haar-uniform.

## Evaluation and limitations

Provenance, certificates and class labels are audit/evaluation metadata, not reconstruction inputs. Export only observed Pauli values plus masks and legitimate measurement context; hidden ideal entries are separate targets. Original state splits are not perfect physical deduplication. Approximate search misses some neighbors; the two documented high-fidelity cross-split pairs are distinct states, retained unchanged pending policy approval.

Measured pilot and source/software details are in `reproducibility.md`. Throughput is environment/workload dependent. Million-scale catalog/recovery and audit scratch are uncalibrated. Do not extrapolate the small-run memory high-water mark into a universal bound. Local POSIX assumptions do not establish network filesystem/cloud guarantees.

Research notebooks remain optional and use the public package APIs. Plain-Python cell checks do not prove Jupyter kernel transport. No mixed states, noise, finite shots, hardware acquisition, neural network or density-matrix reconstruction are implemented.
