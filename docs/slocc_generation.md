# Pure-state SLOCC research foundation

## Scope and status

The research objective is reproducible, independently verified 2Q/3Q pure-state
SLOCC datasets for missing-tomography-measurement research. Phases 0–8 implement
Pauli-product initialization, strict logical rotations, operation logging,
reproducible exploratory circuits, conservative independent pure-state SLOCC
classification, complete ideal Pauli references, independently verified targeted
generation, streaming Parquet storage with restart-safe manifests, and eleven
numbered notebooks, with an optional CPU Pauli engine, measured storage
improvements in Phase 7, and a bounded scientific release audit in Phase 8. No density reconstruction, noise, training, alternative
statevector simulator or full-scale production run is implemented.

## Repository inspection and coexistence

The writable `NQM_QUANTUM_DATA_GENERATION` directory is **not a Git checkout**.
The actual local XpookyNet checkout is its sibling `../xpookynet`, inspected at
revision `44ae59a14e3c2b60aa9016b22b84a57bb6a51cdc`. Its working tree was clean.
The sibling was read only and remains unchanged. The public repository is
<https://github.com/Av0hM/xpookynet>.

Existing modules inspected:

- `src/quantum/state_generation.py`: Ginibre density matrices, canonical state
  density matrices, mixed-state datasets, and global `np.random.seed` calls.
- `src/quantum/entanglement.py`: density-matrix concurrence, PPT, partial trace,
  EoF. Not reused for pure-state boundary classification.
- `src/quantum/circuits.py`: Qiskit circuits using H/X/CX/CZ; simulation returns
  both Statevector and DensityMatrix. Its W family has not been certified here.
- `src/quantum/tomography.py`: density-matrix expectations including identity,
  incomplete tomography and reconstruction. Its Pauli ordering is useful as a
  comparison reference, but its execution path does not match this project.
- `src/data`, `src/models`, `src/training`, `src/evaluation`, and
  `src/visualization` implement the existing CNN workflow.

The checkout has no test directory or notebooks. `setup.py` uses `find_packages`
and imports use `src.quantum.*`; `src/quantum/__init__.py` eagerly imports broad
quantum/data functionality. Dependencies include TensorFlow, Qiskit, NumPy,
SciPy, scikit-learn, Matplotlib and tqdm; requirements additionally declare
QuTiP, pandas, h5py, seaborn. PyArrow, pytest, and Jupyter are not declared there.

No existing production module can be directly reused without bringing in
unwanted density-matrix behavior, gate choices, or package import side effects.
Qiskit's QuantumCircuit/Statevector interfaces are reused directly. The new
`src/xpookynet_slocc` namespace deliberately avoids the generic `src` and
`quantum` import names. Its distribution is `xpookynet-slocc`, independently
installable alongside `xpookynet`. It may later be integrated into that
checkout by adding this package without changing existing public APIs.

## Mathematical conventions

- Only RX, RY, RZ, CRX, CRY, CRZ are accepted, with exact uppercase logical
  names. Qiskit circuit instruction names are their lowercase equivalents.
- Angles are finite real numbers in radians, stored as Python float (float64).
  Statevectors are complex128: two float64 components per amplitude.
- `R_P(theta) = cos(theta/2) I - i sin(theta/2) P`, in the column-vector basis
  `|0>, |1>`. The Y matrix is `[[0,-i],[i,0]]`.
- Statevector index `i = sum(b_q * 2**q)`. q0 is least significant;
  displayed basis states and Pauli strings use q(n-1)...q0. Thus IZ acts on q0.
- Initial labels are q0...q(n-1), with product vector
  `v[n-1] tensor ... tensor v[0]`.
- Controlled calls pass control first, target second, activating only on 1.
  The matrix test constructs entries from physical bit indices; it does not
  assume the control is the most significant bit.
- Logs are chronological. G1 followed by G2 means G2 @ G1 @ psi.
- Global phases are physically equivalent, but controlled relative phases are
  not. In chronological order, CRX(pi) followed by control RZ(pi/2) equals
  exp(-i*pi/4) CX. CRX(pi) alone does not equal CX up to global phase.
  Angles are never silently reduced modulo 2*pi.
- Preparations: Z+ empty sequence, Z− RY(pi), X± RY(±pi/2),
  Y± RX(∓pi/2). These match the declared eigenvectors without phase correction.
  No preparation gates are canceled. Metadata records the individual labels,
  preparation method, and actual ordered operations.
- `numerics.py`: absolute tolerance 1e-12, relative tolerance zero, for short
  circuit float64 validation residuals only. These are **not classification
  thresholds** or proof of exact zero. SLOCC guard bands are future work.

The Qiskit reference conventions are documented at
<https://quantum.cloud.ibm.com/docs/en/api/qiskit/circuit>.

## Environment setup and current limitation

Detected Linux interpreter: `/usr/bin/python3`, Python **3.14.8**. An existing
`.venv` already contains Qiskit 2.6.1, NumPy 2.5.4, Matplotlib 3.11.2,
pandas 3.1.1, pytest 9.2.0, JupyterLab 4.6.5, IPykernel 7.4.0,
nbclient 0.11.0, and nbformat 5.11.1. It lacks PyArrow. It was not changed.
`environment-slocc-tested.txt` captures installed distribution versions in that
validation environment; it is an inventory, not a production lockfile.

A separate `.venv-slocc` was created using the detected interpreter. Installation
could not complete: PyPI DNS resolution is unavailable in this execution
sandbox. An offline attempt also could not lock the read-only shared cache;
no cached PyArrow/Qiskit distribution was found. **The dedicated environment
is not ready, and PyArrow capability has not been verified.** This does not
block the phase-1 circuit experiments. No TensorFlow/CUDA stack was installed.

Once package network access is available, from this workspace root:

```bash
# .venv-slocc already exists. For a fresh checkout, create it only if absent:
test -d .venv-slocc || python3 -m venv .venv-slocc
UV_CACHE_DIR=/tmp/xpookynet-uv-cache uv pip install \
  --python .venv-slocc/bin/python -r requirements-slocc.txt -e .
source .venv-slocc/bin/activate
python -m ipykernel install --prefix "$VIRTUAL_ENV" \
  --name xpookynet-slocc --display-name 'XpookyNet SLOCC'
python -m jupyterlab notebooks/slocc_generation
python -m pytest -q
python scripts/check_slocc_notebooks.py
```

Alternatively use `python -m pip install -r requirements-slocc.txt -e .` in a
new pip-enabled venv. The dependency ranges are compatibility intent; only the
recorded Python 3.14.8 environment has been tested.

For the **currently working, unchanged** environment:

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl JUPYTER_RUNTIME_DIR=/tmp/xpookynet-jupyter \
  .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
.venv/bin/python -m jupyterlab notebooks/slocc_generation
```

In VS Code install/enable Python and Jupyter extensions, open this workspace,
and select `.venv/bin/python` in **Select Kernel → Python Environments** now,
or `.venv-slocc/bin/python` after successful dependency installation. Notebook
00 prints `sys.executable` and package readiness. Notebooks locate the local
source from the workspace/notebook directory without hardcoded absolute paths;
no prior notebook execution is required. The default smoke runner starts a fresh kernel per notebook using its own
Python and leaves source outputs empty. This sandbox prohibits both TCP and
IPC sockets, so full kernel execution could not be completed here. Use
`--plain-python` to execute all code cells in a fresh Python process per
notebook without testing the Jupyter transport.

## Notebook guide

| Notebook | Experiment and assertions |
| --- | --- |
| 00 | Active kernel, dependency inventory (explicit missing-package report), local import, normalized state and bit order |
| 01 | Six Pauli eigenvalue equations, all 36 2Q product vectors, complex 3Q example, actual preparation metadata |
| 02 | Analytic RX/RY/RZ matrices, gate order and rejection, RY scan against ideal cos(theta) expectation |
| 03 | CRX/CRY/CRZ input comparisons, active/inactive controls in both directions, concurrence cross-check via Schmidt singular values, CRY entanglement scan |

The two-qubit concurrence in 03 is a demonstration, not a reusable production
classifier. No near-boundary labels are assigned. There are no fake stubs for
future generators, schemas, or storage.

## Validation

Run `PYTHONPATH=src .venv/bin/python -m pytest -q`. Tests cover all six eigenstates,
all 36 2Q and 216 3Q products, all allowed rotations and physical control/target
placements, zero/special/negative/generic angles, finite-angle and index
validation, JSON log round-trip, chronological application, fixed-seed complex
sequences, and the phase-correct CNOT reference identity. Gate checks compare
Qiskit with independent analytic, basis-bit matrices. No density matrices are
constructed. The nbclient runner is supplied for execution outside the socket-restricted
sandbox. Actual validation on 2026-11-06:

- **483 pytest tests passed in 0.86 s**, zero failures.
- **4/4 notebook code-cell smoke checks passed**, each in a separate Python
  process; notebook JSON was also validated with nbformat.
- **Full Jupyter kernel smoke execution blocked**, not passed: socket creation
  raises `PermissionError: [Errno 1] Operation not permitted`. The initial
  attempt was interrupted; the runner now checks sockets before kernel startup.
- Agg produced expected non-interactive-display warnings for two plots. Plot
  calculations and assertions ran; interactive rendering was not verified.
- **PyArrow and editable installation unverified** because dependency download
  failed. No production data or performance claims are made.

These results cover only the new foundation. Existing XpookyNet training and
mixed-state pipelines were not executed or changed.

## Original roadmap (Phases 2 and 3 implemented below; later phases planned)

2. Implemented below: exploratory circuits with exact gate counts, G0–G3,
   deterministic sample streams and uniform angles. Discrete, stratified,
   boundary and mixture angle distributions remain future extensions.
3. Independent pure-state classifier: concurrence; three bipartition Schmidt
   spectra; Cayley hyperdeterminant/tangle; separate zero/nonzero guard bands,
   ambiguous rejection reasons and counts; independent canonical and boundary
   tests. Categories: SEPARABLE/ENTANGLED and FULLY_SEPARABLE,
   BISEPARABLE_Q0/Q1/Q2 (separated qubit), W, GHZ.
4. Qiskit Pauli reference: all 15/63 nonidentity expectations in fixed manifest
   order, real/range checks and analytic reference states.
5. Independently verified targeted families, including constructive W,
   configurable quotas, preserved initial preparation, family provenance,
   and explicit separation from exploratory distributions.
6. Bounded streaming PyArrow batches, separate 2Q/3Q schemas, atomic Parquet
   shards, deterministic IDs, checksummed manifests/config/code revision,
   resumable accepted IDs and rejection accounting, small diagnostic CSV only.
   Track state families for group-aware splits, duplicate/near-duplicate
   detection, coverage/angle/depth/entanglement summaries and bias audits.
   Persist neither statevectors nor density matrices in production records.
7. Only after reference parity: NumPy execution and observables, all gates,
   directions, inputs, complex sequences and expectations compared to Qiskit;
   measured CPU/memory benchmarks before performance claims.

Phase 2 uses the working `.venv`; PyArrow is unnecessary for it. Phase 3 is now implemented below. Next is Phase 4, only when requested. Keep future pilots
small and deterministic; streaming architecture must impose no total row limit.

## Phase 2 — exploratory generation

Workspace boundary was rechecked on 2026-11-07: this active workspace is not a
Git repository; the sibling XpookyNet checkout is a separate, clean Git root.
All implementation is here. Nothing was synchronized into the sibling, and no
existing Phase 0–1 API or dependency was changed. Edits here are not tracked in
the sibling's history. The functioning `.venv` was used throughout.

### API

```python
import json
from xpookynet_slocc.random_generator import (
    SamplingConfig, generate_sample, generate_samples, circuit_from_record,
)

config = SamplingConfig(
    n_qubits=3, topology_group="G2",
    local_gate_count=6, controlled_gate_count=4,
    angle_distribution_id="uniform_0_2pi_v1",
    local_axes=("X", "Y", "Z"), controlled_axes=("X", "Y", "Z"),
)
sample = generate_sample(config, master_seed=20261107, sample_index=500)
print(sample.record["initial_pauli_labels"])  # q0, q1, q2
print(sample.circuit.draw(output="text"))
print(sample.statevector.data)               # transient complex128 inspection
encoded = json.dumps(sample.record, allow_nan=False)  # no statevector included
reloaded_circuit = circuit_from_record(json.loads(encoded))

# Iterator keeps only the current sample; sample 500 is identical either way.
for sample in generate_samples(config, 20261107, [502, 500, 499]):
    print(sample.record["sample_id"])
```

Use `PYTHONPATH=src .venv/bin/python` for terminal imports until editable
installation is available. Notebook 04 handles source discovery itself.

### Sampling policy and topology

Each qubit independently samples uniformly from the fixed order
`X+, X-, Y+, Y-, Z+, Z-`. The established preparation circuit is preserved.
The random suffix samples axes uniformly from configured lists, local targets
uniformly from all physical qubits, angles uniformly in [0, 2*pi), and each
chosen pair's control direction with probability 1/2. Local and controlled
counts are exact, rather than Bernoulli draws. The completed random operations
are uniformly permuted; the preparation prefix is never shuffled.

| Group | 2Q | 3Q |
| --- | --- | --- |
| G0 | Local only; controlled count must be zero | Same |
| G1 | Pair {0,1}, at least one controlled gate | One uniformly selected pair, or explicit `interaction_pair=(0,2)`; local gates may act on spectator |
| G2 | Rejected explicitly | At least two controlled gates: two uniformly selected distinct triangle edges ensure connectivity; remaining edges uniformly sampled |
| G3 | Uniform pair/direction selection with configurable counts | Same across all three pairs |

G3 is a family for deeper experiments, not an imposed minimum depth; zero
controlled gates (or even both counts zero) are valid. The pilot uses larger
G3 counts. G1 with zero controlled gates is rejected; use G0 or G3 instead.
`interaction_pair` applies only to G1 and validates physical indices.
G2's forced spanning tree is a recorded construction policy, not independent
edge sampling conditioned after the fact. There is no postselection on output
entanglement. Uniform angles do not imply Haar-uniform quantum states.

This implementation supports **exact gate-count configuration**, not requested
min/max depth bounds. It records actual Qiskit logical depth, including
preparation. With L local and C controlled random gates, depth is at most
L+C+1 (preparation is at most one parallel layer). No routing, transpilation,
or gate cancellation occurs. Very long circuits may fail the existing 1e-12
normalization tolerance; no silently renormalized samples are accepted.

### Randomness and identity contract

- Inputs: unsigned 64-bit integer master seed and sample index, plus immutable
  normalized SamplingConfig. Boolean, fractional, negative and out-of-range
  identities are rejected.
- Canonical JSON (sorted keys, compact separators) of configuration and
  `exploratory_v1` is SHA256-hashed. This digest is recorded.
- SeedSequence entropy is seed low/high uint32, index low/high uint32, followed
  by eight uint32 values parsed from successive eight-hex-digit digest chunks.
  The bit generator is explicitly PCG64, not an unspecified default.
- Sample ID is `exploratory-` plus SHA256 of canonical JSON containing the seed,
  sample index, and config digest. Same index under a different configuration
  gets a different identity. IDs identify sampling requests, not unique states.
- Generating alone, reordered, chunked, or on different workers uses the same
  per-sample stream. No global random state or Python randomized hash is used.
- Exact reproducibility is scoped to this generator policy/version and the
  recorded NumPy/Qiskit environment. Future changes to random consumption must
  bump the generator version. Cross-version float bit identity is not promised.

### Record semantics and validation

`CircuitSample` contains a JSON-compatible `record`, Qiskit circuit, and
transient Statevector. Records include schema/generator versions, full config,
seed/index and RNG scheme, initial labels, engine, topology, distribution,
actual edges (sorted undirected physical pairs), selected G1 pair, the full
ordered gate log, and simulation validation metrics. Directed control/target
assignments and radians are retained in each operation.

`local_gate_count` and `controlled_gate_count` describe only the sampled
suffix. `preparation_gate_count` identifies the full-log prefix, and
`total_local_gate_count` also includes preparation. Sampled angle range checks
apply only to the suffix: initial preparation legitimately uses negative
angles. `logical_circuit_depth` describes the full circuit. Validation verifies
2^n dimension, finite complex amplitudes and norm squared within 1e-12.

`circuit_from_record` checks schema and every gate while reconstructing the
physical circuit; it does not certify arbitrary metadata in an external JSON
record. There is no SLOCC field, entanglement filtering, Pauli expectation
vector, retry mechanism, or production Parquet schema. Generation errors raise
exceptions; the pilot catches and counts them without replacing failed indices.

### Notebook and verification commands

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl \
  .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
# On a host permitting local Jupyter sockets:
.venv/bin/python scripts/check_slocc_notebooks.py
.venv/bin/python -m jupyterlab notebooks/slocc_generation
# Writes a new summary only; refuses to overwrite an existing file:
.venv/bin/python scripts/run_slocc_pilot.py --output /tmp/slocc-pilot-new.json
```

Notebook 04 displays random 2Q inputs, circuit diagrams, ordered logs and final
vectors; compares seeds, demonstrates batch-independent reproduction and JSON
reload; shows every applicable topology; and plots gate/depth/initial-label
statistics over 120 samples. The runner now selects numbered research notebooks
and prints progress before each notebook, leaving unnumbered scratch notebooks
out of the suite.

Baseline: **483 passed in 0.83 s**. Phase 2 suite: **605 passed in 1.32 s**,
including 122 new parameterized cases. Tests cover all groups and sizes,
configuration errors, six-label coverage, gate ranges, directed assignments,
operation order, preparation preservation, fixed pairs/axes, connected graphs,
normalization, JSON round-trip, batch ordering and three concurrent workers.

All five numbered notebooks' code cells passed in fresh Python processes.
Full Jupyter execution was attempted but remains blocked by sandbox socket
permissions (`PermissionError: Operation not permitted`). Plain-Python checks
validate computation and assertions, not interactive widget/figure rendering.
Agg warnings are expected for display calls. No new dependencies were installed.

### Pilot results

The retained `slocc_phase2_pilot.json` is a small aggregate report, not a dataset.
It records full configs, environment versions, complete depth histograms,
per-qubit label counts, validation residuals, and measurement methodology.
Seed: **20261107**. All angles use `uniform_0_2pi_v1`.

| Metric | 2Q | 3Q |
| --- | --- | --- |
| Generated / attempted | 1000 / 1000 | 1000 / 1000 |
| Rejections or failures | 0 | 0 |
| G0 / G1 / G2 / G3 counts | 334 / 333 / — / 333 | 250 / 250 / 250 / 250 |
| Depth min / mean / max | 3 / 13.275 / 29 | 3 / 10.226 / 25 |
| Distinct initial products | 36 of 36 | 215 of 216 |
| Wall seconds | 1.265 | 1.290 |
| Largest norm-squared residual | 1.33e-15 | 8.88e-16 |

| Sampled gate | 2Q count | 3Q count |
| --- | --- | --- |
| RX | 3140 | 2818 |
| RY | 3110 | 2909 |
| RZ | 3080 | 2773 |
| CRX | 1748 | 1685 |
| CRY | 1828 | 1665 |
| CRZ | 1752 | 1650 |

| Initial label | 2Q frequency (2000 choices) | 3Q frequency (3000 choices) |
| --- | --- | --- |
| X+ | 332 | 506 |
| X- | 320 | 481 |
| Y+ | 337 | 521 |
| Y- | 319 | 487 |
| Z+ | 335 | 501 |
| Z- | 357 | 504 |

Total measured generation/statistics time: **2.555 s**, after imports. Linux
process high-water RSS: **95.49 MiB**, including Python, Qiskit and NumPy;
pre-generation high-water RSS was 91.41 MiB. This is one small pilot measurement,
not an optimization claim or a production scaling benchmark. A second full
pilot run reproduced every non-timing/non-memory statistic exactly; histogram,
label-frequency and topology totals were also checked independently.

Phase 2 computation criteria are met; full Jupyter transport remains unverified
in this sandbox. The subsequent Phase 3 implementation and its results are documented below.

## Phase 3 — independent pure-state classification

### Workspace and safe future integration

Re-inspection confirmed the active workspace remains a non-Git directory,
while `../xpookynet` is a separate clean checkout. The 605 existing tests passed
before changes. Phase 3 adds modules without changing initialization, gate,
sampling, generator, or existing sample-record interfaces. The sibling was not
modified. For future integration, review these isolated package additions on a
new branch of the intended Git repository, retain the `xpookynet_slocc`
namespace and optional research requirements, then run both projects' checks.
Do not overwrite `src.quantum`, copy datasets, or synchronize entire directories.
No integration was performed in this phase.

### Equations and indexing

For 2Q, the vector is `(a00,a01,a10,a11)` in `|q1 q0>` order:
`C = 2 |a00*a11 - a01*a10|`. Independently, `C = 2*s0*s1` for the Schmidt
singular values. The implementation checks their numerical agreement.

For 3Q, reshape amplitudes into axes `(q2,q1,q0)`. For cut q, move axis `2-q`
to the front and reshape to 2x4; the remaining column axes retain descending
qubit order. Report singular values and ranks in **q0, q1, q2** order.
Patterns `(1,1,1)`, `(1,2,2)`, `(2,1,2)`, `(2,2,1)` identify fully separable and
BISEPARABLE_Q0/Q1/Q2 respectively. A biseparable suffix names the separated
physical qubit. Other resolved patterns except `(2,2,2)` are inconsistencies,
not new physical classes.

For amplitudes a0,...,a7 in `|q2 q1 q0>` order:

```text
d1 = a0²a7² + a1²a6² + a2²a5² + a3²a4²
d2 = a0a7(a3a4+a5a2+a6a1) + a3a4(a5a2+a6a1) + a5a2a6a1
d3 = a0a6a5a3 + a7a1a2a4
Det(a) = d1 - 2*d2 + 4*d3
tau3 = 4*abs(Det(a))
```

All polynomial arithmetic is complex until the final absolute value. Resolved
rank `(2,2,2)` plus resolved nonzero tangle identifies GHZ. Rank `(2,2,2)` plus
certified zero hyperdeterminant identifies W. Exact boundary certification
cannot in general be inferred from arbitrary floating-point observations.

Literature: [Dür, Vidal and Cirac, Phys. Rev. A 62, 062314 (2000)](https://arxiv.org/abs/quant-ph/0005115)
establishes the inequivalent genuine three-qubit GHZ/W classes;
[Coffman, Kundu and Wootters, Phys. Rev. A 61, 052306 (2000)](https://arxiv.org/abs/quant-ph/9907047)
introduces the residual three-tangle and its relation to pairwise entanglement.
These provide the mathematical basis, not the software's numerical thresholds.

### API and result interpretation

```python
import numpy as np
from xpookynet_slocc.slocc_classifier import (
    classify_pure_state, classify_generated_sample,
)
from xpookynet_slocc.classification_certificates import ReferenceCertificate

bell = np.array([1, 0, 0, 1], dtype=complex) / np.sqrt(2)
r = classify_pure_state(bell)  # ACCEPTED, ENTANGLED; no certificate needed

w = np.zeros(8, dtype=complex)
w[[1, 2, 4]] = 1 / np.sqrt(3)
uncertified = classify_pure_state(w)  # REJECTED_AMBIGUOUS
certificate = ReferenceCertificate(tuple(w), origin="analytical one-excitation reference")
certified = classify_pure_state(w, certificate=certificate)  # ACCEPTED W
record = certified.to_record()  # JSON-compatible; includes reference-certificate witness

# sample is an unchanged Phase 2 CircuitSample:
# result, diagnostic_record = classify_generated_sample(sample, enrich=True)
```

Inputs are NumPy vectors or Qiskit Statevectors; real amplitudes are allowed as
a subset of complex amplitudes. Computation uses complex128/float64. Shapes
must be exactly `(4,)` or `(8,)`; density matrices, column arrays, nonfinite,
zero, and incorrectly normalized vectors are rejected. Input norm squared is
recorded; no input, even a slightly drifting one, is silently renormalized.

The three validation statuses are `ACCEPTED`, `REJECTED_AMBIGUOUS`, and
`REJECTED_INVALID`. A rejected result always has `verified_slocc_class=None`.
A `provisional_class` is only a numerical candidate, not an accepted label;
for example near-zero GHZ can have provisional W. Structured reason codes
explain invalid inputs, invalid certificates, unresolved concurrence/rank/tangle,
or inconsistent invariants. Invariant values, Schmidt spectra, numerical rank
decisions (including unresolved `None`), decision margins, full policy,
certificate audit, and classifier version are serialized separately.

### Numerical policy and its limits

`classification_policy.py` owns the immutable default policy. Let
`eps = 2.220446049250313e-16` for float64:

| Quantity | Roundoff/consistency allowance | Deliberate quality margin |
| --- | --- | --- |
| Norm squared drift | 1e-12 | Not a class threshold |
| Small Schmidt singular value | 64 eps = 1.42e-14 | Rank two above 1e-8 |
| Concurrence | 128 eps = 2.84e-14 | Entangled above 1e-8 |
| Three-tangle | 512 eps = 1.14e-13 | GHZ tangle above 1e-10 |
| Cross-checks and invariant bounds | 4096 eps = 9.09e-13 | Not a class threshold |

The roundoff allowances increase from small SVD problems through determinant
products and the larger quartic polynomial. They are conservative engineering
budgets for normalized 4/8-component float64 vectors, validated by independent
checks; they are **not formal interval-arithmetic bounds** for every numerical
platform. The larger quality margins intentionally exclude poorly resolved
nonzero invariants; they do not redefine exact physical classes. Changing them
changes dataset acceptance, and the complete policy is recorded with results.

Concurrence has its own direct rank/nonzero criterion for 2Q. For 3Q every
Schmidt cut must resolve. A value below a zero allowance still needs a valid
certificate before assigning rank one or zero tangle. Values between zero and
nonzero margins are rejected. Even a valid W zero-tangle certificate cannot
rescue unresolved nonzero Schmidt coefficients. No rounding, clipping, or
postselection converts tiny nonzero invariants into exact zeros.

### Auditable certificate mechanisms

1. **Exact reference and local-unitary orbit** (`ReferenceCertificate`): stores
   explicit base amplitudes, origin, optional strict local rotation log, and
   explicit global phase. IEEE binary64 real/imaginary components are converted
   to exact fractions. Exact 2x2 minors prove zero Schmidt minors; exact
   Gaussian-rational evaluation proves zero hyperdeterminant. Only RX/RY/RZ
   may follow the base, preserving those zeros. Independent numerical ranks
   still decide whether a zero-tangle state is genuinely tripartite.
2. **Disconnected circuit** (`CircuitCertificate`): a full strict-gate log
   acting on product `|0...0>` proves a cut separable when no controlled gate
   crosses it. It proves only that structural property, never an arbitrary
   claimed class. The adapter derives it from the actual circuit instructions,
   not from topology names or target-family strings.

Both replay their complete model using Qiskit and require **exact array
agreement** with the supplied representation. No approximate state comparison
is used. The audit contains origin, conditions, witness, phase, exact-match
status and SHA256 digest. Reference witnesses encode amplitudes as hexadecimal
binary64 components; circuit witnesses encode the full gate sequence.
A target string such as `"W"`, mismatched vector, or nonlocal operation in a
reference orbit is rejected as `INVALID_CERTIFICATE`.

Certificates certify the stated ideal model and its replayed representation,
not every nearby physical state or an uncertain experimental reconstruction.
Normalization of a reference's exact amplitudes does not change its zero
polynomial/minor identities. Independently computed mathematically equivalent
vectors may differ in last bits and require their own explicit reference/replay;
this conservative restriction is intentional. An arbitrary float tensor product
may not retain exact minor zeros after rounding; use its audited local circuit
or a reference orbit instead of claiming exactness from a small residual.

The fraction evaluation uses the same polynomial expression in exact arithmetic;
it is not presented as an independent numerical cross-check. Tests instead
use reduced-state eigenvalues and the CKW relation for independent checks.
Reference audit records include the small base-amplitude witness encoded as
hexadecimal components; these diagnostic records are not a production dataset
schema. The Phase 2 adapter uses circuit witnesses without storing statevectors.
Static reference/circuit replay is evidence validation, not a class-targeted
random generation engine or quota sampler.

### Phase 2 enrichment and known conservative rejections

`classify_generated_sample` leaves sampling, gates, angles, identity, state and
metadata unchanged. It returns a result; `enrich=True` also returns a deep copy
with one added `classification` field. Connected controlled interactions can
still act without entangling an eigenstate input. The current structural
certificate does not symbolically simplify those cases, so it may reject a
numerically product/biseparable output despite its likely class. This is a
limitation in evidence coverage, not permission to label it by a threshold.

### Tests and notebook execution

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl \
  .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
# When local kernel sockets are permitted:
.venv/bin/python scripts/check_slocc_notebooks.py
.venv/bin/python -m jupyterlab notebooks/slocc_generation
.venv/bin/python scripts/classify_slocc_pilot.py --output /tmp/new-phase3-report.json
```

Final suite: **741 passed in 1.74 seconds** (605 preserved tests plus 136 new
cases). Coverage includes all classes, generalized complex Bell/GHZ/W states,
all separated-qubit indices and permutations, random local rotations/global
phases, norm/bounds/invalid inputs, serialization, replay binding, tiny GHZ and
perturbed W counterexamples, unresolved Schmidt ranks, and immutable enrichment.
Selected three-tangles are independently tested with
`4 det(rho_q0) - C(q0,q1)^2 - C(q0,q2)^2` using Qiskit partial traces and mixed
concurrence only inside tests. CKW comparison uses 2e-7 tolerance because the
independent mixed-concurrence square-root calculation is less stable at zero;
that is not a production classification threshold.

All **six numbered notebooks** passed code-cell execution in fresh Python
processes. Notebook 05 covers analytical classes, invariance, margins, boundary
rejections, certificate counterexamples and 56 unchanged exploratory samples.
Full Jupyter execution was attempted and is still blocked by sandbox socket
permissions; interactive rendering is unverified. Existing `.venv` was used;
no dependency installation or environment changes were needed.

### Phase 3 pilot results

The classifier replayed all 2,000 saved Phase 2 configurations with master seed
20261107 and original indices/group scheduling. No regeneration to force class
labels, balancing, or Haar-uniformity claim was made. The small aggregate file
`slocc_phase3_pilot.json` contains source SHA256, environment, policy, identity
sequence hashes, all distributions, rejection diagnostics and timings.

| Verified class | 2Q count | 3Q count |
| --- | --- | --- |
| SEPARABLE | 334 | — |
| ENTANGLED | 656 | — |
| FULLY_SEPARABLE | — | 250 |
| BISEPARABLE_Q0 | — | 75 |
| BISEPARABLE_Q1 | — | 82 |
| BISEPARABLE_Q2 | — | 74 |
| W | — | 0 |
| GHZ | — | 466 |
| Accepted total | 990 | 947 |
| REJECTED_AMBIGUOUS | 10 | 53 |
| REJECTED_INVALID | 0 | 0 |

| System/group | Accepted classes | Rejected ambiguous |
| --- | --- | --- |
| 2Q G0 | 334 separable | 0 |
| 2Q G1 | 323 entangled | 10 |
| 2Q G3 | 333 entangled | 0 |
| 3Q G0 | 250 fully separable | 0 |
| 3Q G1 | 75 Q0 / 82 Q1 / 74 Q2 biseparable | 19 |
| 3Q G2 | 216 GHZ | 34 |
| 3Q G3 | 250 GHZ | 0 |

Rejections: 10 `CONCURRENCE_UNRESOLVED` and 53 `SCHMIDT_RANK_UNRESOLVED`.
The former have C at most 8.75e-17; the latter have minimum Schmidt coefficient
at most 1.32e-16. They are consistent with boundary states but lack sufficient
structural proof. No unexpected invariant inconsistencies occurred. An absence
of accepted W in this continuous exploratory sample is not a failure.

Across all attempted samples, 2Q concurrence min/mean/max is
0 / 0.371521 / 0.992624; 3Q tangle is 0 / 0.109343 / 0.899586. Minimum Schmidt
coefficient means are 0.204089 (2Q) and 0.137077 (3Q). Full disjoint histograms,
per-cut diagnostics and rejected-only statistics are retained in the report.

The final run classified at approximately **932 states/s (2Q)** and
**889 states/s (3Q)**, including certificate construction/replay and excluding
original sample generation. This is a local reference-path pilot, not an
optimization benchmark. A second run reproduced all identities, decisions and
class/rejection counts; timing varies naturally.

Phase 3 computation and scientific validation are complete within the stated
float64/model-certificate limits. Formal interval certification, symbolic
simplification of arbitrary circuits, and full local Jupyter execution remain
unverified or future work. The subsequent Phase 4 implementation and reference validation are documented below.

## Phase 4 — complete ideal Pauli reference vectors

Workspace and sibling boundaries were rechecked before editing. The baseline
was **741 passed in 1.73 s**. No previous public interface, random choices,
classifier thresholds, dependency, or sibling-checkout file was changed.

### Definition, ordering and immutable specification

For the existing normalized pure statevector psi, calculate
`m_P = <psi|P|psi>` for every nonidentity tensor product of I, X, Y, Z.
These are ideal expectations evaluated numerically in float64; they are not
finite-shot estimates or hardware measurements. No density matrix, new circuit,
noise process or reconstruction is used to obtain an observable.

The ordering version is **`pauli_IXYZ_lexicographic_no_identity_v1`**:
Cartesian product over `IXYZ`, repeated n times, excluding only `I` repeated n
times. The rightmost character acts on physical q0. `ZI` measures Z on q1;
`IZ` measures Z on q0. The exact 2Q ordering is:

```text
IX IY IZ XI XX XY XZ YI YX YY YZ ZI ZX ZY ZZ
```

3Q uses the same rule, starting `IIX, IIY, IIZ, IXI, ...` and ending `ZZZ`.
There are exactly 15/63 unique labels. `pauli_specification(n)` returns a cached,
frozen `PauliSpecification` with immutable tuple labels and ordering version.
`pauli_labels(n)` exposes the same ordered tuple. The pilot report stores both
complete specifications, preserving the index-to-observable mapping.

### Calculation and validation API

```python
from xpookynet_slocc.observables import (
    pauli_specification, compute_pauli_expectations,
)

# sample is a Phase 2 CircuitSample; its existing Statevector is reused.
reference = compute_pauli_expectations(sample.statevector)
assert reference.validation_status == "VALIDATED"
print(reference.ordered_pauli_labels)
print(reference.expectations)  # read-only float64 array, length 15 or 63
print(reference.validation_diagnostics)
serializable = reference.to_record()
```

The reference implementation calls Qiskit
`Statevector.expectation_value(Pauli(label))`. Identical Pauli objects are
cached privately for n=2 and n=3. An existing standard-qubit Statevector is
reused; NumPy input is converted once. No per-observable circuit is built.
The API was checked against the installed Qiskit 2.6.1 implementation.

Results include qubit count, labels/order version, float64 references, largest
imaginary residual, real minimum/maximum, squared sum, validation status,
reason code and diagnostics. Serialization converts arrays/tuples into JSON
lists. Failure results have no expectation array, avoiding accidental use as
clean targets.

Mandatory input checks require a NumPy vector or Statevector with 4/8 finite
numeric amplitudes and norm squared within the Phase 3 default tolerance of
1e-12. A supplied qubit count must agree with the vector dimension. Density
matrices and column-shaped arrays are rejected. Inputs are never normalized.

Per-observable checks are also mandatory:

- Imaginary residual must be at most `128*eps = 2.84e-14`.
- Real values must be within `[-1-range_tolerance, 1+range_tolerance]`, where
  `range_tolerance = 1e-12 + 128*eps`. The norm-drift term accounts for permitted
  input drift; the extra term is the float64 expectation-operation allowance.
- Nonfinite, significantly complex, or out-of-range results are rejected.
  No significant imaginary part is silently discarded and no real value is
  clipped. Tiny excursions beyond ±1 within the documented allowance remain
  visible in the stored references and min/max diagnostics.

Statuses are `VALIDATED`, `REJECTED_INVALID`, or `NOT_VALIDATED`. Structured
reasons distinguish invalid input/dimension/norm, nonfinite amplitudes or
expectations, nonreal expectations, out-of-range values, and squared-sum
mismatch. `validate=False` skips **only** enforcement of the whole-vector
identity and produces `NOT_VALIDATED`; it does not bypass input/individual
observable checks. The clean enrichment API always requests full validation.

### Whole-vector identity and tolerance

For normalized pure vectors and a complete orthogonal Pauli basis,
`sum(P != I, m_P**2) = 2**n - 1`: exactly 3 for 2Q or 7 for 3Q.
This validates the entire reference vector, but does not prove that an arbitrary
list of real numbers corresponds to a physical state. It is not a tomography
reconstruction or a mixed-state generator.

The squared-sum allowance is computed centrally by
`squared_sum_tolerance(n)`:

```text
t = Phase 3 default normalization_tolerance = 1e-12
d = 2**n; M = 4**n - 1
allowance = (d-1)*(2*t + t*t) + 256*M*eps
```

For input norm squared r, the unnormalized pure-vector identity would be
`(d-1)*r**2`, so accepted norm drift contributes at most the first term. The
second is a conservative accumulated float64 budget per observable (not a
formal interval-arithmetic proof). Actual residuals are measured relative to
3/7 without renormalization, and their remaining tolerance margin is recorded.

### Acceptance-aware enrichment

```python
from xpookynet_slocc.slocc_classifier import classify_generated_sample
from xpookynet_slocc.observable_enrichment import enrich_sample_with_observables

classification = classify_generated_sample(sample)
enriched = enrich_sample_with_observables(sample, classification)
if enriched.clean_dataset_eligible:
    print(enriched.pauli_reference.expectations)

# Optional diagnostics, never a promotion of rejected classification:
diagnostic = enrich_sample_with_observables(
    sample, classification, diagnostic_rejected=True,
)
```

`ObservableEnrichment` carries a deep copy of the original record, classification,
optional reference, processing status, and clean-dataset eligibility. Sample IDs,
circuit metadata, vectors and original objects remain unchanged. The default
path skips expectations for rejected classifications and preserves their reason
and null verified class. Diagnostic expectations can pass validation while the
sample remains excluded. Accepted classifications whose reference validation
fails are also excluded.

The caller must provide the existing classification for **this unchanged
sample**. The adapter checks dimensions and status/label consistency, but does
not reclassify or authenticate an externally supplied result: Phase 3 results
have no general state fingerprint. This is an in-process diagnostic pipeline,
not an importer for untrusted or independently modified records. It does not
silently change classifier tolerances. Reference normalization uses the
established default tolerance even if a caller chose a different classifier
policy; a looser classifier cannot bypass reference validation.

### Tests and notebook 06

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl \
  .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
.venv/bin/python -m jupyterlab notebooks/slocc_generation
# For a host permitting Jupyter's local sockets:
.venv/bin/python scripts/check_slocc_notebooks.py
# Output is aggregate JSON only; refuses an existing output path:
.venv/bin/python scripts/run_slocc_phase4_pilot.py --output /tmp/new-phase4-pilot.json
```

The suite passed **821 tests in 1.88 seconds**, preserving all 741 prior tests
and adding 80 cases. New coverage includes ordering/counts/immutability,
identity exclusion, all analytical |00>/Bell/generalized-Bell/|000>/GHZ
expectations, selected W expectations, RX/RZ complex Bloch-vector signs,
independent explicit tensor-product NumPy references for every observable on
32 random complex states, global phase, deterministic repetition, validation
failures, accepted/rejected enrichment and JSON serialization.

Fault-injection tests confirm that significant imaginary residuals, nonfinite
values, range violations and failed whole-vector identities are rejected.
Permitted norm drift is tested explicitly without clipping or normalization.

All **seven numbered notebooks** passed their code cells in fresh Python
processes. Notebook 06 enumerates both bases, demonstrates q0 ordering,
compares analytical references, plots full Bell/GHZ vectors, checks complex
phases and squared sums, exercises clean/rejected enrichment, and times small
2Q/3Q reference batches. Full Jupyter-kernel execution was attempted but remains
blocked by sandbox socket permissions. Interactive rendering is unverified;
headless Agg display warnings do not indicate failed numerical assertions.

### Phase 4 pilot and numerical results

`docs/slocc_phase4_pilot.json` retains two passes through the unchanged Phase 2
configurations and master seed 20261107. Classifier decisions and sample-ID
sequence hashes match the saved Phase 3 regression report. Counts are computed
from classifications, not forced or hardcoded into generation.

| Result | 2Q | 3Q |
| --- | --- | --- |
| Circuits processed per pass | 1000 | 1000 |
| Accepted classifications | 990 | 947 |
| Classifier rejections retained | 10 | 53 |
| Validated reference vectors | 990 | 947 |
| Reference validation failures | 0 | 0 |
| Scalar expectation values | 14850 | 59661 |
| Mean squared-sum residual | 1.41e-15 | 3.05e-15 |
| Maximum squared-sum residual | 7.99e-15 | 1.42e-14 |
| Maximum imaginary residual | 0 | 0 |

Each pass therefore produced **1937 validated vectors / 74511 scalar
expectations**, leaving all 63 classifier rejections outside the clean set.
Exact hashes of ordered float64 references, IDs and classifications match
between passes; residual summaries also match exactly. A second independent
Python invocation repeated both passes, and its identity/reference hashes and
residual summaries matched the retained report exactly. These are local
same-environment reproducibility checks, not promises of cross-platform or
cross-version bit identity.

First-pass timings (seconds, after imports):

| Stage | 2Q | 3Q |
| --- | --- | --- |
| Circuit generation and its validation | 1.277 | 1.302 |
| Classification, including certificate replay | 1.017 | 1.067 |
| Pauli calculation and its validation | 0.263 | 0.856 |
| End-to-end, including summary/hash overhead | 2.570 | 3.239 |

Total first-pass processing time: **5.809 s**; second pass: **5.805 s**.
Mean reference-vector time was **0.265 ms (2Q)** and **0.904 ms (3Q)**, or
approximately **3770** and **1107 vectors/s**. Second-pass throughputs were
3789 and 1124 vectors/s. Cache construction is included where it occurs;
there is no warmup subtraction in pilot timings. First-pass process peak RSS
was **93.99 MiB**, including Python and dependencies. The second-pass RSS
measurement is cumulative process high-water, not an independent memory peak.

A separate 80-vector cProfile run, excluded from the pilot timings, attributed
about 0.061 of 0.067 seconds to Qiskit's `expectation_value` calls. Pauli phase/Y
count handling is a visible overhead; cached operator construction is not the
main cost. A later parity-tested NumPy bit-mask path could precompute index
permutations and phases for each Pauli string and evaluate short vector inner
products. No such optimized engine was implemented or benchmarked here.

### Completion and next phase

Phase 4 computation, scientific checks, integration and pilot criteria are met.
The full interactive Jupyter path remains unverified in this sandbox. PyArrow,
production storage, shots, mixed states, reconstruction, hardware and learning
remain outside this phase. Recommended Phase 5 is independently verified
class-targeted construction, especially constructive W families, with preserved
initial preparation and auditable class certificates. Phase 5 is implemented below.

## Phase 5: verified targeted generation

Engine B is implemented in `targeted_generator.py`, using reusable analytical
recipes in `targeted_templates.py`, an audited `WFamilyCertificate`, and the
existing Phase 3 classifier and Phase 4 reference calculator. The exploratory
engine and existing record schema remain unchanged. `TargetedSample` extends
`CircuitSample`; its record can be replayed by existing `circuit_from_record`.
The only change to the previous certificate validator is dispatch for the new
certificate type. Previous certificate checks and numerical policies are intact.

```python
from xpookynet_slocc.targeted_generator import (
    TargetedSamplingConfig, generate_targeted_sample, generate_targeted_samples,
)
config = TargetedSamplingConfig(
    n_qubits=3, target_class="W", family="vacuum_w",
    amplitude_distribution="margin_dirichlet_squared_v1",
    dirichlet_alpha=1.0, local_rotation_layers=2, boundary_margin=0.03,
    max_attempts=3,
)
sample = generate_targeted_sample(config, master_seed=20261107, sample_index=500)
assert sample.accepted
assert sample.classification.verified_slocc_class == "W"
print(sample.record)
# generate_targeted_samples(config, master_seed=..., indices=...) is lazy.
```

### Preparation families and conventions

All stages use only RX, RY, RZ, CRX, CRY and CRZ; angles are radians and gate
lists are chronological. Qiskit index `sum(bit[q] * 2**q)` is retained. The
permutation maps template roles to physical qubits, with role 2 fixed to the
separated qubit in biseparable families. Local Euler layers append RZ(alpha),
RY(beta), RZ(gamma); the matrix product acts in reverse written gate order.

| Targets | Family | Core and invariant |
| --- | --- | --- |
| SEPARABLE, FULLY_SEPARABLE | `product` | Computational product followed by independent local rotations |
| ENTANGLED, BISEPARABLE_Q0/Q1/Q2 | `schmidt_pair` | cos(theta)\|00> + exp(i phi)sin(theta)\|11>; pair concurrence abs(sin(2theta)) |
| GHZ | `generalized_ghz` | cos(theta)\|000> + exp(i phi)sin(theta)\|111>; tau3 = sin²(2theta) |
| W | `single_excitation_w` | b\|001> + c\|010> + d\|100> before phases/local rotations |
| W | `vacuum_w` | a\|000> + b\|001> + c\|010> + d\|100> before phases/local rotations |

Pair preparation uses RY(2theta) on role 0, CRY(pi) to role 1, then
RZ(phi) on role 0. GHZ adds CRY(pi) to role 2. The separated qubit is never
coupled in a biseparable template or its local randomization stage.

For W, take nonnegative normalized a,b,c,d, define t=sqrt(b²+c²+d²),
r=sqrt(c²+d²), theta=2 atan2(t,a), alpha=2 atan2(r,b), beta=2 atan2(d,c).
The five preparation stages produce, up to explicitly accounted global phases:

1. RY(theta) on role 0: a|000> + t|001>.
2. CRY(alpha), 0→1: a|000> + b|001> + r|011>.
3. CNOT-equivalent, 1→0: a|000> + b|001> + r|010>.
4. CRY(beta), 1→2: a|000> + b|001> + c|010> + d|110>.
5. CNOT-equivalent, 2→1: a|000> + b|001> + c|010> + d|100>.

Each CNOT-equivalent appends CRX(pi) then control RZ(pi/2), giving
exp(-i*pi/4) CX. Together they contribute global phase -i. Three local RZ
operations supply independently sampled relative excitation phases; arbitrary
local Euler layers preserve the class. Tests compare every intermediate stage
and every physical permutation against independently written amplitudes, and
compare the decomposition against Qiskit's native CX in tests only.

### Initialization, distributions and reproducibility

Every qubit initially samples uniformly from all six Pauli eigenstates. The
record contains separate initial preparation, explicit inverse basis adaptation,
targeted preparation and local randomization logs, plus their concatenation.
**Conditional on core and local parameters, the ideal output has no dependence
on the original initial labels.** These labels describe actual logged operations,
not independent output-state diversity. The exploratory engine never performs
this adaptation. No logged stages are cancelled or transpiled away.

Supported amplitude distributions:

- `uniform_amplitude_angles_v1`: theta uniform in [m, pi/2-m] for pair/GHZ;
  constrained sequential hyperspherical angles for W, keeping all required
  amplitudes at least m. Product families have no core amplitude draw.
- `stratified_strength_v1`: pair concurrence or GHZ three-tangle stratified
  by sample_index modulo strength_strata, with a random within-bin value and
  random choice of complementary Schmidt angle.
- `margin_dirichlet_squared_v1`: for W, p_i=m²+(1-k*m²)*Dirichlet(alpha)_i,
  amplitudes sqrt(p_i), k=3 or 4. W1 prepends zero vacuum amplitude.

Phases and Euler angles use `uniform_0_2pi_v1`. Domains, alpha, strata and all
sampled parameters are serialized. Margin m is supported in [0.001, 0.2]; it
is an angle for pair/GHZ and an amplitude lower bound for W. W2 requires a>=m,
W1 a=0, and both require b,c,d>=m. These are deliberate sampling margins, not
changes to classifier tolerances. Zero local layers are supported for inspecting
cores. Extreme Dirichlet concentrations have not been benchmarked.

The generator version and canonical configuration determine a SHA256 digest;
master seed and stable sample index determine sample identity. An attempt-index
SHA256 domain separator feeds the existing PCG64/SeedSequence architecture.
Changing batch order or worker scheduling leaves each sample unchanged. Changing
configuration, version or master seed changes its stream/identity. Exact record
reproduction is tested in the same dependency environment, not promised across
NumPy/Qiskit versions or platforms. No Python hash() or global NumPy RNG is used.

### Certificates, acceptance and failures

Existing disconnected-circuit certificates establish product/biseparable exact
boundaries. W certificates contain the family, domain, amplitudes, phases,
physical permutation, original labels, post-local operations and complete log.
Validation checks the approved recipe exactly, restricts post-operations to local
rotations, requires exact replay equality to the supplied statevector, and checks
an independently assembled sparse amplitude model up to global phase. The
certificate establishes ideal zero hyperdeterminant from sparse support and
local-unitary preservation. Phase 3 still independently requires all three cuts
to have resolved rank 2 and the numerical three-tangle to be consistent with zero.
Small tau3 alone never certifies W. Tampered logs, parameters, permutations,
nonlocal post-operations and even tiny mismatched statevectors are tested.

Fixed canonical pi/pi/2 slots denote exact ideal constants, represented as
float64 for Qiskit execution. Structural evidence concerns that ideal recipe;
floating replay and residual bounds are **not formal interval-arithmetic proof**
for literal rounded gate constants. Exact replay binding is deliberately strict.

Acceptance additionally requires verified class equal to target, valid simulation,
analytical-state consistency, applicable analytical invariant consistency, and
validated complete Pauli data. Rejected outputs have no top-level verified class.
Each bounded attempt has an explicit index, parameters, full circuit, classifier
result and rejection reason in `attempt_history`; exhaustion returns the last
rejected candidate and counts rather than silently searching indefinitely.
Invalid configurations and malformed API inputs raise errors before sampling.
Fault-injection tests exercise class mismatch, retry success, exhaustion and
Pauli failures. No numerical tolerance is relaxed to fill a quota.

`local_gate_count` counts noncontrolled operations after initial preparation
(including basis adaptation); `total_local_gate_count` includes initialization.
All stage logs, actual interaction edges, logical depth, distributions, certificate
and validation records are retained. Statevectors remain immediate in-memory
scientific results, not serialized production state data.

### Verification and pilot

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
.venv/bin/python -m jupyterlab notebooks/slocc_generation
# Output must not already exist; runner refuses to overwrite reports.
PYTHONPATH=src .venv/bin/python scripts/run_slocc_phase5_pilot.py --output /tmp/slocc-phase5-new.json
```

Actual final suite: **1006 passed in 3.60 s**, including the original 821 tests.
A separate rerun of the unchanged exploratory pilot reproduced 990 accepted 2Q
and 947 accepted 3Q references, with matching sample identities/classifications
and exact two-run reference reproducibility. Existing pilot reports were not
overwritten; the regression report is temporary.

All eight notebooks passed fresh-process Python-cell execution. Notebook 07
covers eight classes, core strength variation, three analytical W examples,
local invariance, certificate forgery rejection, Pauli plots and 48 balanced
samples. Full Jupyter execution was attempted but socket creation failed with
`PermissionError: Operation not permitted`; interactive kernel transport remains
unverified in this sandbox.

The aggregate `slocc_phase5_pilot.json` records two complete runs with seed
20261107, two local layers, margin .03 and 200 accepted per category. Each run:

| Category | Accepted / attempts | Core invariant range |
| --- | --- | --- |
| SEPARABLE | 200 / 200 | C <= 2.95e-16 |
| ENTANGLED | 200 / 200 | C 0.06175–0.99953 |
| FULLY_SEPARABLE | 200 / 200 | tau3 <= 1.25e-16 |
| BISEPARABLE_Q0 | 200 / 200 | pair C 0.06141–0.99937 |
| BISEPARABLE_Q1 | 200 / 200 | pair C 0.07022–0.99052 |
| BISEPARABLE_Q2 | 200 / 200 | pair C 0.06202–0.98634 |
| W | 200 / 200 | tau3 <= 5.51e-16; 100 each W family |
| GHZ | 200 / 200 | tau3 0.01223–0.98978 |

All 1,600 certificates and Pauli vectors validated; zero rejection reasons or
unexpected invariant inconsistencies. Both runs' full serialized-record hashes
matched exactly. Runtime including bounded diversity summaries was 7.782 s and
7.786 s (about 206 accepted samples/s); process peak RSS was 113.70 and 114.77 MiB.
The second RSS is cumulative high-water, not an independent peak. Timings exclude
imports and final report serialization; no optimization speedup is claimed.

First-run aggregate residual mean / maximum:

| Check | Mean | Maximum |
| --- | --- | --- |
| Phase-aligned analytical state | 3.01e-16 | 9.27e-16 |
| Applicable analytical invariant | 1.56e-16 | 2.44e-15 |
| Pauli squared-sum identity | 4.00e-15 | 1.87e-14 |
| State norm squared minus one | 3.13e-16 | 1.34e-15 |

Each class had 200 distinct parameter configurations and 200 phase-canonical
10-decimal fingerprints. No within-class pairs reached fidelity 1-1e-10.
Pauli-component standard deviations across classes ranged 0.154–0.635; depths
ranged 6–16. No sampled state had fidelity >.99 to the tested canonical product,
Bell/GHZ/W references. The report includes family-specific diversity, amplitude
and angle histograms, initial labels, Schmidt spectra and gate frequencies.
Fingerprint/fidelity checks are approximate diagnostics, not certified deduplication;
canonical overlap is basis dependent and does not measure local-equivalence distance.
The helper retains at most one pilot class group and uses O(N²) pairwise fidelity,
so it is explicitly a small-pilot diagnostic, not a production storage algorithm.

An initial pilot reporting failure arose from histogram edges for almost-constant
Schmidt values separated by only a few floating-point units. Histogram padding
was fixed and regression-tested; raw numerical statistics are unchanged. The
successful two-run report above was generated after that fix.

### Coverage limits and next phase

Uniform Euler/amplitude angles are not Haar sampling. Changing local rotations
alone does not diversify invariant strength; sampled core amplitudes and
stratification address this within each chosen family. Generalized GHZ plus local
unitaries covers a restricted portion of the GHZ class. The two W families,
permutations and local rotations provide varied certified W examples, with margin
exclusions; this pilot does not establish full class coverage or unbiased measures.
Product states, separated partitions and pair Schmidt families also inherit their
explicit angle-distribution biases. Structural certificates are ideal-model
arguments with numerical checks, not formal symbolic/interval certificates.

The theory follows [Dür, Vidal and Cirac, Three qubits can be entangled in two
inequivalent ways](https://arxiv.org/abs/quant-ph/0005115). Phase 5's mathematical,
API, pilot and Python-cell criteria are complete, with Jupyter transport caveat
above. Recommended next work is Phase 6: explicit Parquet schemas, bounded atomic
shards, manifests and restart-safe IDs, keeping exploratory and targeted datasets
distinguishable and grouping related variants in the same split. No Phase 6
storage was implemented in Phase 5; Phase 6 follows below. Noise, mixed-state
generation, hardware and reconstruction remain excluded.

## Phase 6: durable local datasets

### Inspection, environment and scope

The active project remains `NQM_QUANTUM_DATA_GENERATION`, not a Git checkout.
The sibling `../xpookynet` remains clean and untouched. The pre-change suite
actually passed **1006 tests in 4.03 s**. No existing datasets or prior pilot
reports were overwritten. PyArrow **26.0.1** was already installed in the working
`.venv` (Python 3.14.8, NumPy 2.5.4, Qiskit 2.6.1); no installation, replacement
environment or scientific dependency changes were necessary. `requirements-slocc.txt`
already declares PyArrow. Future installation into an existing compatible venv:

```bash
.venv/bin/python -m pip install -r requirements-slocc.txt
.venv/bin/python -c 'import pyarrow; print(pyarrow.__version__)'
```

The three layers are independently usable:

1. `dataset_schema.adapt_sample` accepts an existing `TargetedSample`, an
   `ObservableEnrichment`, or a generated sample plus attached classification
   and reference results. It never calls a generator, classifier or simulator.
2. `parquet_writer.StreamingParquetWriter` validates records and incrementally
   writes typed, independently readable Snappy Parquet shards.
3. `dataset_pipeline.run_dataset` coordinates existing scientific APIs, explicit
   work units, accepted quotas, manifests and recovery under a local run lock.

The existing scientific modules, tolerance policies, exploratory/targeted sample
IDs and public APIs were not modified. Source records and certificates are
preserved verbatim as canonical JSON alongside queryable typed fields.

### Schemas and scientific integrity

`dataset_schema(2)` and `dataset_schema(3)` expose `slocc_dataset_v1`. There are
separate fixed-size **15/63 float64** Pauli-vector fields. Schema metadata embeds
the existing `PauliSpecification` including exact labels and ordering version:
Cartesian `IXYZ`, identity omitted, rightmost character acting on q0.

| Typed fields | Contents |
| --- | --- |
| Identity | Original sample ID/index, nullable attempt index, uint64 master seed, run ID, configuration hash, engine and versions |
| Initialization | Fixed 2/3 initial labels, initial operations, nullable basis-adaptation log |
| Circuit | Ordered list of gate structs (name, float64 angle, target, nullable control, qubit count), depth, gate counts, edges |
| Construction | Nullable topology, preparation family, angle distribution and target class |
| Classification | Accepted status, verified class, classifier version, nullable concurrence/tangle, nested Schmidt singular values |
| Certificates | Type, nullable explicit version, validation status and complete audit JSON |
| References | Fixed-size float64 expectation list; complete original validation diagnostics in JSON |
| Organization | Split, nullable scientifically supplied state-group ID, actual split grouping key and versioned split policy |

Complex versioned sampling parameters, local-layer settings, amplitude/phase
policies, decision margins and original records use canonical JSON columns.
Legacy certificates do not receive invented version numbers; their existing type,
audit and witness digest remain available. Exploratory attempt indices and
basis-adaptation fields are null because that engine did not produce them.
Density matrices and transient simulated statevectors are not written as dataset
columns. Full witness evidence is retained; it is not replaced by a target label.

Storage independently checks versions, original identity/configuration hashes,
generator provenance, allowed serialized gates, preparation logs, accepted class,
target equality, exact agreement with attached numerical data, certificate digest
and log consistency, Pauli length/finiteness/range/ordering and the original
whole-vector squared-sum tolerance. It checks split assignment against the stored
policy. It never rounds, clips, normalizes, reclassifies or reissues a certificate.
Failures raise `RecordValidationError` with a structured `reason`; they do not
become training rows. External callers must attach results from the actual sample:
these integrity checks are not cryptographic authentication of scientific truth.

Nested Arrow list child names are preserved with
`use_compliant_nested_type=False`, allowing exact schema-metadata comparison
on readback. This retains the standard three-level list representation with
Arrow's `item` child naming; see the [PyArrow ParquetWriter documentation](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetWriter.html).

### Configuration and commands

A runnable small mixed-engine configuration is
`configs/slocc_dataset_small.json`. All CLI configuration is JSON; no YAML
parser dependency was added.

```bash
# Validate configuration without creating output directories.
.venv/bin/python scripts/generate_slocc_dataset.py \
  --config configs/slocc_dataset_small.json \
  --output-dir datasets/slocc/runs --run-id small-example --dry-run

# First creation refuses to overwrite an existing run.
.venv/bin/python scripts/generate_slocc_dataset.py \
  --config configs/slocc_dataset_small.json \
  --output-dir datasets/slocc/runs --run-id small-example

# Resume with identical configuration, source and dependency versions.
.venv/bin/python scripts/generate_slocc_dataset.py \
  --config configs/slocc_dataset_small.json \
  --output-dir datasets/slocc/runs --run-id small-example --resume
```

Top-level fields are `master_seed`, `jobs`, `rows_per_batch`, `rows_per_shard`,
`row_group_size`, and train/validation/test `split_proportions`. Each job contains
`job_id`, `engine`, its existing scientific `config`, `count`, `start_index`,
`max_requests`, and optional positive `index_step` (default 1). Exploratory count
is the number of attempted indices and equals max_requests. Targeted count is
an accepted quota; max_requests bounds outer sample requests independently of
Phase 5's per-request max_attempts. Overlapping identity domains are rejected
conservatively. Counts are configurable Python integers, with no fixed production
row limit; generator indices and seeds must fit their existing uint64 domain.

Example API:

```python
from xpookynet_slocc.dataset_schema import adapt_sample, dataset_schema
from xpookynet_slocc.parquet_writer import StreamingParquetWriter

# sample already has independent classification and complete reference results.
row = adapt_sample(sample, run_id="my-run", state_group_id="known-lineage-17")
with StreamingParquetWriter(
    "scratch-shards", dataset_schema(row["n_qubits"]),
    rows_per_batch=32, rows_per_shard=128, row_group_size=32,
) as writer:
    writer.write_record(row)
```

A standalone writer has integrity journals and uniqueness protection, but the run
manager supplies recoverable generator-work coverage and quota accounting. Do not
mix direct standalone writes into a managed run directory.

### Files, manifests and authoritative work records

```text
<output-dir>/<run-id>/
  .run.lock
  manifest.json
  .work.sqlite                 # disposable on-disk work index
  exploratory/2q/              # analogous exploratory/3q, targeted/2q, targeted/3q
    .writer.lock
    .ids.sqlite                # disposable uniqueness index
    shard-000000000000-<checksum-prefix>.parquet
    shard-000000000000.commit.json
  diagnostics/rejected_attempts.jsonl
```

Temporary shards are `.shard-*.tmp`; prepared transaction evidence is
`shard-*.intent.json`. Neither is a committed dataset entry. Per-shard commit
records hold row count, checksum, byte size and work-unit outcomes, including
rejected attempts. A rejection-only transaction has a commit JSON and no Parquet
file. Diagnostics JSONL is a derived projection of those immutable work records,
rebuilt on normal completion or controlled interruption; after a crash, resume
rebuilds it. Rejected statevectors are never needed. Keep journals when moving or
backing up a dataset: they contain authoritative rejection/work coverage.

`slocc_manifest_v1` records run/configuration digests, expected exploratory
requests and targeted quotas, dependency versions, source-file SHA256, nullable
Git revision, classifier/generator/certificate provenance, Pauli specifications,
splits, job coverage counts, class/engine/family counts, accepted/rejected attempts,
reasons, shard paths/checksums, commit digests and completion status. Example
summary (abbreviated from the pilot):

```json
{
  "manifest_version": "slocc_manifest_v1",
  "run_id": "pilot",
  "status": "COMPLETE",
  "committed_samples": 2737,
  "accepted_attempts": 2737,
  "rejected_attempts": 63,
  "attempts": 2800,
  "rejection_reasons": {
    "CONCURRENCE_UNRESOLVED": 10,
    "SCHMIDT_RANK_UNRESOLVED": 53
  }
}
```

Manifest JSON is protected by a content digest and updated by fsynced temporary
file plus atomic replacement and directory fsync. A corrupt manifest fails closed;
it is not silently reconstructed over user data. Counts are derived from commit
records, not from total row count. Status is RUNNING, INTERRUPTED (controlled
stop), COMPLETE, or BUDGET_EXHAUSTED. An actual abrupt exit may leave RUNNING until
resume. Completion requires all exploratory requests or all targeted quotas.

### Commit protocol and recovery model

Under nonblocking advisory `flock`, each shard transaction:

1. Streams batches into a temporary file on the destination filesystem.
2. Closes Parquet, verifies schema/footer/row count, fsyncs data and computes SHA256.
3. Durably publishes an intent containing the file checksum and all transaction
   work outcomes. The intent has its own digest.
4. Renames the shard atomically to its sequence/checksum-derived name, without
   overwriting an existing committed shard, and fsyncs the directory.
5. Renames the intent to immutable commit JSON and fsyncs the directory.
6. Updates the disposable disk indices and atomically publishes the manifest.

A crash before shard rename leaves uncommitted temporary work: resume removes
recognized temporary files and regenerates only those work units. A durable intent
plus final shard is validated and promoted to a commit before generation resumes.
A crash after commit but before manifest update is reconciled from that commit.
For rejection-only transactions the durable intent itself is sufficient to recover
all work outcomes; no shard rename is necessary. Previously manifested commits
must still exist unchanged. Missing committed files, bad footers, checksum failures,
unknown unjournaled shards, duplicate IDs and corrupt journals stop recovery.
Corruption is detected, not silently repaired or regenerated over committed data.

The work ID is `(job_id, original sample_index)`. A targeted work record also
tracks the requested accepted slot, the original accepted/failed sample identity,
and Phase 5's individual attempt history/counts. A failed outer request can retry
the same quota slot at a new explicitly recorded sample index. A completed unit
is skipped by exact work-ID lookup; rejected units are never forgotten or counted
twice. Checkpoints never advance beyond committed work. SQLite indices are rebuilt
from journal and Parquet batches, so their loss does not lose scientific history.

Run configuration, Python/library versions and package-source digest must match
on resume. This deliberately rejects silent environment changes. Sample choices
remain independent of writer batch boundaries; bitwise reproducibility across
library versions is not claimed. Readers should use manifest-listed committed
shards from a snapshot, not glob active run directories. Resume reconciles renamed
shards absent from an older manifest before exposing them there.

These are **local POSIX** guarantees assuming cooperating writers, reliable
same-filesystem atomic rename and honored file/directory fsync. Parent directories
are also synchronized when created. Locks release on process exit; the lock file
remaining on disk is not an active lock. Unsupported fsync/lock operations fail
rather than being ignored. Power-loss hardware behavior, NFS, cloud/object storage
and hostile concurrent mutation are not certified by exception-injection tests.
SHA256 digests detect changes but are not signatures or a malicious-writer defense.

### Memory, splits and CSV

The record buffer is bounded by rows_per_batch. Row groups are bounded by both
that batch and row_group_size; row_group_size is a maximum, not an instruction to
accumulate larger batches. Transaction work/diagnostic metadata is bounded by
rows_per_shard requests; rejected work therefore cannot accumulate indefinitely.
The manager may publish fewer accepted rows than rows_per_shard when rejection
or job boundaries occur. Uniqueness and completed work use disk-backed SQLite,
not a run-sized Python set of sample IDs. Manifest/catalog memory grows with shard
count, not full sample records; very large catalogs and repeated full journal
scans are known future scaling costs. Phase 6 does not claim constant memory for
arbitrarily many shard descriptors.

Split policy `slocc_split_v1` hashes an explicit group key with SHA256 into
train/validation/test intervals (default 80/10/10). Adapter callers can supply a
scientifically established state_group_id; all members then share a split. Without
known lineage, the original sample ID is the explicit fallback key and
state_group_id remains null. The per-row policy and grouping key are retained and
validated. These are deterministic proportions, not exact stratified class quotas.
Unrelated recipes for equivalent states are not automatically recognized; no
perfect leakage prevention is claimed. Family/provenance columns support later
held-out-template policies without implementing ML evaluation here.

```python
from xpookynet_slocc.dataset_csv import export_small_csv
export_small_csv(two_qubit_committed_paths, "small.csv", max_rows=100)
```

CSV export requires an explicit limit in 1..10000, refuses larger input and refuses
to overwrite a destination. One qubit schema per CSV gives stable columns, with
canonical Pauli labels at the end and nested gate lists serialized as JSON. It
streams input batches and is for diagnostics only.

### Tests and notebook

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl \
  .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
.venv/bin/python -m jupyterlab notebooks/slocc_generation
PYTHONPATH=src .venv/bin/python scripts/run_slocc_phase6_pilot.py \
  --output /tmp/slocc-phase6-new-report.json
```

The final suite passed **1059 tests in 8.46 s**, preserving all 1006 previous
cases. Storage tests cover all eight classes, schemas, float64 equality, strict
ordering, certificates, nested logs, multiple batches/shards, invalid records,
empty writers, duplicate IDs, splits and CSV bounds. Fault tests cover pre-rename,
post-rename, post-commit and pre-manifest interruptions, plus a subprocess calling
`os._exit(91)` after rename (no Python cleanup). Tests also cover rejection-only
transactions, quota exhaustion, rejection accounting, strided exploratory indices,
repeated resume without generation, incompatible resumes, corruption and locks.

Notebook 08 demonstrates both qubit schemas, both engines, complete logical
record comparison after resume, nested logs, manifests, bounded CSV and Python
allocation measurements using temporary directories. Its record buffer stays at
four rows for both 12- and 48-row experiments. `tracemalloc` excludes some Arrow
native allocation; it is not total RSS. All nine notebooks passed fresh-process
Python-cell smoke execution. Full Jupyter transport was attempted separately and
failed at socket creation with `PermissionError: Operation not permitted`; the
interactive kernel path remains unverified inside this sandbox.

### Pilot measurements

The final measured results below are generated from `slocc_phase6_pilot.json`.
The runner uses the original exploratory seed and strided topology configurations,
so its 2,000 exploratory inputs reproduce the previous 990/947 accepted counts.
Targeted jobs add 100 accepted per category, splitting W into 50 W1 and 50 W2.
Three temporary runs compare full logical-record, ID, Pauli and split SHA256
streams sorted through a disk index, as well as class and rejection distributions.
The temporary data are removed afterward; only aggregate results are retained.

| Experiment | Accepted | Rejected attempts | Wall time (s) | Peak process RSS (MiB) |
| --- | ---: | ---: | ---: | ---: |
| A_uninterrupted | 2737 | 63 | 25.087 | 334.81 |
| B_interrupted_resume | 2737 | 63 | 24.881 | 366.22 |
| C_fresh | 2737 | 63 | 21.536 | 387.56 |

All three paths had identical full logical-record, sample-ID, Pauli-vector and
split hashes, class distributions and rejection counts. The final source digest
matches the code used for this report. Class counts in each experiment:

| Class | Exploratory | Targeted |
| --- | ---: | ---: |
| SEPARABLE | 334 | 100 |
| ENTANGLED | 656 | 100 |
| FULLY_SEPARABLE | 250 | 100 |
| BISEPARABLE_Q0 | 75 | 100 |
| BISEPARABLE_Q1 | 82 | 100 |
| BISEPARABLE_Q2 | 74 | 100 |
| W | 0 | 100 |
| GHZ | 466 | 100 |

The 63 rejections were 10 CONCURRENCE_UNRESOLVED and 53 SCHMIDT_RANK_UNRESOLVED;
all were exploratory. All 800 targeted requests succeeded, including 50 samples
from each W family. The interruption occurred after the fourth shard rename,
before its commit publication. Resume completed in **22.871 s**
(including validation/recovery and all remaining generation). The corruption
probe then truncated a committed footer; resume refused it with `INVALID_PARQUET_FOOTER`.
No repair or silent regeneration of committed corrupt data was attempted.

| First uninterrupted run stage | Time (s) | Rate |
| --- | ---: | --- |
| Exploratory generation | 3.296 | 606.8 circuits/s |
| Exploratory classification | 2.595 | 770.8 classifications/s |
| Exploratory Pauli calculation | 1.397 | 1386.3 vectors/s |
| Targeted generation + classification + references | 3.873 | 206.5 complete samples/s |
| Adapter/record conversion and integrity validation | 4.640 | — |
| Writer validation/conversion/Parquet/publication | 3.348 | 817.5 rows/s |
| Full end-to-end, including recovery scans and manifests | 25.087 | 109.1 accepted rows/s |

The public targeted API is timed as a combined stage without changing its
scientific implementation. A separate instrumented profile of 24 W samples
measured 0.2824 s total, 0.1030 s cumulative classification
and 0.0377 s cumulative Pauli calculation. These profile times include
instrumentation overhead and are excluded from the primary pilot timings.

Each run wrote **26 shards**, **16,524,657 Parquet bytes**
(**6037.5 bytes/accepted row**). Parquet column uncompressed/compressed
size ratio was **3.116:1**. Total first-run disk use was
19,485,158 bytes, including manifests, journals, SQLite caches and the
pilot comparison index. Full provenance is intentionally retained redundantly
in typed columns and JSON, so this is not a minimal storage footprint.

Peak RSS includes Python, Qiskit, Arrow and comparison work; later-run values
are cumulative process high-water marks, not isolated experiment peaks. The
record buffers remain bounded, but allocator caching and shard metadata make
this pilot insufficient to prove a universal RSS ceiling. Repeated journal
scans and conversion checks are measurable overhead, left for later profiling.


### Limits and next work

An early round-trip check found Parquet's default nested-list child renaming;
writer configuration was corrected while keeping exact schema checks. A rejection
fixture initially assumed no natural numerical rejections; it was corrected to
account for those alongside injected failures. Final tests and reports include
these fixes. No scientific threshold or generator behavior was altered.

Phase 6's local storage, integrity, recovery and small-pilot criteria are met,
subject to the stated POSIX assumptions and Jupyter transport limitation. No
millions-row run, physical power-cut test, distributed writer, cloud storage,
optimized statevector engine or downstream learning pipeline was performed.

Phase 7 should profile and reduce redundant Python/Arrow conversion and journal
scanning before optimizing simulation, retain all crash tests, and benchmark any
NumPy execution path against the Qiskit reference. Large-scale production remains
a separate later phase at the Phase 6 checkpoint. Phase 7 follows below; Phase 8 remains unimplemented.

## Phase 7: measured CPU improvements and reference parity

### Baseline and profiling method

The workspace remains separate from the untouched sibling Git repository. The
actual pre-change suite passed **1059 tests in 9.07 s**. Before optimization, the
Phase 6 package was copied to an isolated ignored baseline snapshot under
`data/slocc_generation/phase7-baseline/src`; no dataset or sibling files changed.
The benchmark runner can load this snapshot using `--package-root` and records
its source digest, exact configuration and dependency/system metadata.

`scripts/benchmark_slocc_phase7.py` uses isolated **sequential** worker processes,
perf_counter_ns and separate cProfile runs. Three unprofiled repetitions compare
identical Phase 6 workloads: 2,000 exploratory requests and 800 targeted accepted
samples. Profiling overhead is excluded from their wall-time comparison. All
workers start fresh; imports are outside timing, and initial pipeline caches are
not artificially prewarmed. Pauli microbenchmarks separately warm each strategy
once and exclude warm-up. Min/max and population standard deviation are reported.
Do not compare these contemporary runs directly with the historical 25.09 s
Phase 6 observation as if machine load and caches were identical.

The original full profile found 9,943 storage record validations and 19,906 schema
constructions. Cumulative costs included about 15.54 s in validation, 7.16 s in
partition recovery, 1.77 s rebuilding schemas, 3.35 s computing Pauli references,
and 9.71 s in Qiskit `from_instruction` including certificate replay. These are
**nested instrumented cumulative times, not disjoint fractions of wall time**.
Preparation, circuit construction, sampling, replay, conversion, file validation,
checksums, fsync, publication and manifest/recovery functions are retained in
profiles; bounded conversion/codec microbenchmarks isolate Arrow and filesystem
operations that are difficult to separate inside extension calls.

### Implemented optimizations

- Cache the two immutable Arrow schemas after preserving existing public input
  validation. No schema fields, metadata, ordering or float precision changed.
- Retain one locked, recovered writer per engine/qubit partition during a run.
  Earlier code reopened and revalidated all prior records for each job. Restart
  still validates every committed shard, checksum, scientific record and ID.
- Add an optional NumPy bitmask Pauli evaluator. The public Qiskit function and
  fast evaluator share the existing input, imaginary-residual, range and
  squared-sum checks; only arithmetic and the reference algorithm version differ.

No validation is removed to gain speed. All record conversions at independent
storage trust boundaries are retained. Full journal scans still occur during
ordinary manifest aggregation; their measured cost was smaller than repeated
partition recovery, so a new incremental journal-cache protocol was not introduced.
Fsync, durable intents, locks, atomic renames and commit/manifest checks are intact.

### Pauli engine and numerical contract

`fast_observables.compute_fast_pauli_expectations` returns the same structured
result type and canonical 15/63 ordering, with version `numpy_bitmask_pauli_v1`.
For each label it caches a basis permutation and complex phase vector:

P|j> = i^(number of Y) (-1)^popcount(j AND z_mask) |j XOR x_mask>.

The expectation is the sum of conjugate(psi[j XOR x_mask]) times that phase times
psi[j]. RX/RY/RZ signs and physical gate semantics remain the original Qiskit
implementation; there is no density-matrix or shot computation. Caches are bounded
to n=2 and n=3; returned float64 reference arrays remain read-only. Raw bitmask,
batched bitmask and independent cached dense-kron kernels are available in the
benchmark module. Raw kernels are explicitly not the validated production API.

Parity uses an absolute budget of 256*float64 epsilon (about 5.68e-14), a
conservative allowance for the short complex reductions and independent reference
arithmetic. Existing normalization, imaginary, range, purity and classifier
thresholds are unchanged. No clipping or rounding is applied. Tests cover every
36/216 initial product configuration, all six gates and physical directions,
canonical and generalized Bell/GHZ, W and vacuum W, complex states, global phases,
near-boundary states and random exploratory/targeted states. Every observable is
compared against both Qiskit and independent tensor-product matrices.

### Explicit backend policy

```python
from xpookynet_slocc.execution_backend import ExecutionBackendConfig
from xpookynet_slocc.fast_observables import compute_fast_pauli_expectations

backend = ExecutionBackendConfig(
    statevector_backend="qiskit", observables_backend="bitmask"
)
reference = compute_fast_pauli_expectations(existing_statevector)
config["execution_backend"] = backend.to_record()
```

The old API/configuration default is still Qiskit/Qiskit. New runs opt in through
`execution_backend`, whose algorithm versions are written to the manifest and
whose configuration participates in resume compatibility, **not sample identity**.
Direct targeted generation additionally accepts keyword
`observables_backend="bitmask"`. It computes references once using that backend;
it does not compute and discard a Qiskit reference first. Sampling configuration,
RNG streams, circuit parameters and original sample IDs do not change.

`statevector_backend="numpy"` is explicitly rejected: no direct NumPy simulator
was implemented. Simulation is a meaningful cost, but exact certificate replay
binding remains authoritative; changing state arithmetic would require a separate
validated replay/fallback design. This phase obtains benefits elsewhere without
claiming a statevector speedup. Classification and certificates receive identical
Qiskit statevectors on both paths, so no approximate classifier fallback is needed.
The optimized engine never issues W certificates.

A run cannot silently switch backend, source code or library versions on resume.
Existing Phase 6 data remain readable and unchanged. Their original strict source
compatibility rule means an older run needs its original source/environment for
resume; no silent migration or bypass was added.

### Benchmark commands

```bash
# Existing Phase 6 source snapshot; retain or supply an equivalent old checkout.
.venv/bin/python scripts/benchmark_slocc_phase7.py --stage baseline \
  --package-root data/slocc_generation/phase7-baseline/src \
  --result data/slocc_generation/my-baseline.json --no-profile

# Current code, default Qiskit; then explicit bitmask.
.venv/bin/python scripts/benchmark_slocc_phase7.py --stage reference
.venv/bin/python scripts/benchmark_slocc_phase7.py --stage optimized
.venv/bin/python scripts/benchmark_slocc_phase7.py --stage sweep
.venv/bin/python scripts/benchmark_slocc_phase7.py --stage scaling
.venv/bin/python scripts/verify_slocc_phase7_durability.py
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl \
  .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
```

Runners refuse to overwrite existing reports. Use `--result` for a new benchmark
report path. Scientific code contains no mandatory profiling dependency. Benchmark
workers isolate RSS measurements; no parallel production generation is introduced.

### Measured results and verification

The retained machine-readable report is [slocc_phase7_benchmark.json](slocc_phase7_benchmark.json).
Measurements used Python 3.14.8, NumPy 2.5.4, Qiskit 2.6.1 and PyArrow 26.0.1,
on an Intel i7-1165G7 (8 logical CPUs), Linux 7.2.11. The active research directory
is not a Git checkout; source digests identify the frozen baseline and optimized
package. The sibling Git checkout remains clean and untouched.

Three isolated, sequential repetitions of the identical Phase 6 workload produced:

| Path | Median seconds | Population SD seconds | Accepted rows/s | Median peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| Frozen Phase 6 reference | 26.155 | 0.689 | 104.6 | 379.9 |
| Storage changes, Qiskit observables | 16.610 | 0.367 | 164.8 | 390.9 |
| Storage changes, bitmask observables | 15.400 | 0.307 | 177.7 | 388.7 |

This is a 1.70x end-to-end speedup (1.57x from storage changes alone), with no
measured RSS improvement. Every run accepted 2,737 records and rejected 63
(10 unresolved concurrence, 53 unresolved Schmidt rank). The reference-only
storage optimization preserved exact logical record hashes from the frozen baseline.

Five warmed microbenchmark repetitions over 64 states per system measured validated
2Q vectors at 274.4 microseconds with Qiskit versus 39.5 with bitmask (6.95x), and
3Q vectors at 1,194.1 versus 41.7 microseconds (28.61x). Raw dense, raw bitmask and
batched bitmask results are recorded separately; their omitted validation prevents
direct comparison with complete public API latency. Maximum microbenchmark
component error was 2.22e-16, squared-sum residual 7.11e-15 and imaginary residual
1.11e-16. These are observations, not changed acceptance thresholds.

Complete Phase 6 backend comparison covered 2,737 accepted and 63 rejected samples:
zero scientific decision/certificate/metadata differences, maximum Pauli error
3.33e-16 and RMS error 3.59e-17 over 115,311 components. A separate comparison of
the largest scaling workload covered 9,910 accepted and 90 rejected samples, with
zero differences and maximum/RMS Pauli errors 3.33e-16/3.71e-17 over 388,650
components. Statevectors were identical because simulation remains Qiskit.

| Scaling requests | Accepted / rejected | Seconds | Peak RSS MiB | Completed resume seconds |
| --- | ---: | ---: | ---: | ---: |
| 1,000 | 983 / 17 | 6.642 | 371.2 | 1.035 |
| 5,000 | 4,953 / 47 | 31.452 | 419.9 | 5.026 |
| 10,000 | 9,910 / 90 | 65.133 | 422.0 | 10.801 |

Scaling runs use equal exploratory/targeted request counts and a consistent separate
configuration; they are not substitutes for the original Phase 6 benchmark. Two
repetitions of the 2,000-request storage sweep gave medians 13.303/12.857/12.260
seconds for 100/500/1,000-row shards, yielding 20/4/2 shards. Larger shard settings
increased observed RSS. Consider 500–1,000 rows for this measured workload, subject
to recovery and memory budgets; no universal optimum is established.

Normal, interrupted-after-rename/resumed and independent fresh bitmask runs had
identical complete logical records, IDs, Pauli values, splits and rejection counts.
Each produced 26 shards; the normal run used 16,618,781 Parquet bytes (6,071.9 bytes
per accepted record), with 3.10x Parquet column compression. A deliberately truncated
committed footer was rejected as INVALID_PARQUET_FOOTER. Existing checksum,
duplicate, locking, quota and subprocess crash tests also remain passing. The
publication protocol and fsync behavior were not changed.

The final suite ran **1,428 tests: all passed in 9.01 seconds**, including all 1,059
baseline tests. All ten notebooks passed fresh-process Python-cell smoke tests.
Actual Jupyter kernel transport could not run: the sandbox rejected socket creation
with PermissionError [Errno 1]. This is explicitly unverified, not a notebook-kernel
success claim. Source digests were rechecked against the benchmark artifact.

Phase 7 scientific, storage and measured-performance acceptance criteria are met.
Use explicit Qiskit statevector / bitmask observables for new performance-oriented
runs; old APIs still default to Qiskit. Local VS Code kernel execution remains a
follow-up environment check. Phase 8 had not started at that checkpoint; its bounded audit follows below.

### Interpretation and remaining limits

Production compression remains Snappy. Raw NONE/Snappy/Zstd measurements use
small temporary batches and are not a justification for changing dataset codecs.
Larger shards reduce publication/catalog overhead but can increase uncommitted
work and recovery costs; job boundaries can also limit actual shard size. The
sweep uses 100/500/1000 records per shard with 2,000 requests, rather than pretending
a 5,000-row target shard can fill from a 1,000-request job.

Independent 1,000/5,000/10,000-request workers measure both engines. Peak RSS is a
process high-water mark including native Arrow allocation, comparison and restart
work. It is not retained Python heap size, and these measurements do not establish
a universal flat-memory guarantee. Record buffering stays bounded; shard catalogs,
manifest rewrites and full recovery scans still scale with committed history.

Notebook 09 reads the measured report, performs short warmed microbenchmarks,
plots 2Q/3Q strategy costs and RSS, and runs a small scientific parity comparison.
It never automatically launches large workloads. Raw dense 2Q arithmetic may be
slightly faster than raw bitmask arithmetic; validation/dispatch dominate complete
small-vector calls. Batch-kernel throughput must not be confused with single-state
latency. The recommendation is based on validated and end-to-end measurements,
not a claim that one arithmetic kernel is universally fastest.

Phase 8 should define and review production quotas, family coverage, lineage/split
policies, disk budgets and periodic validation before any large run. Keep the
Qiskit reference and crash tests as ongoing audits. No full-scale dataset,
distributed execution, GPU, noise, mixed state or ML work is started here.

## Phase 8 — Scientific release candidate and audit

Phase 8 adds a release/audit layer over the unchanged Phase 0–7 scientific and
storage APIs. All pre-existing package files retain their Phase 7 source bytes.
The active workspace is still separate from the clean sibling XpookyNet checkout.
No million-scale generation is authorized by this phase.

### Frozen scientific specification

`configs/slocc_release_candidate.json` records `slocc_release_v1`, full validated
per-job generator configurations, eight targeted quotas, numerical policy values,
canonical Pauli specifications, backend selection, split policy, quality thresholds,
resource ceilings and source/environment provenance. `release_specification.py`
validates consistency rather than changing generator policies. Its cryptographic
digest binds the audit to the exact specification. The source digest covers all
package modules; changing source requires an explicitly reviewed new specification,
and existing resume compatibility rules remain strict.

The pilot uses 2,000 exploratory requests for each qubit system and 1,000 accepted
targeted samples per class. W is divided equally between single-excitation and
vacuum-plus-excitation families. G0/G1/G3 are used for 2Q and G0/G1/G2/G3 for 3Q.
Sample seeds, axes, counts, margins and amplitude policies are explicit in the JSON.
The engines remain separate partitions and distributions. There is no Haar claim
and no implicit mixture weight between exploratory and targeted records.

### Coverage and physical diversity

`scientific_audit.audit_dataset(path, spec)` streams Parquet batches, validates
existing records and checksum/manifest/commit accounting, and builds disposable
SQLite indices. Exact quantiles are calculated through disk-backed ordering;
Welford moments and deterministic histogram bins use bounded in-memory aggregates.
Counts are conditioned on engine, system, class and family. Initial product coverage
includes all 36/216 possible keys, with per-qubit frequencies and between-engine
total variation. These counts refer to accepted rows, not unseen rejected
initializations. Circuit histograms include preparation, adaptation and local
randomization gates; angle display uses modulo 2π without modifying stored angles.

Diversity metrics include concurrence, three-tangle, Schmidt singular values,
single-qubit entropy, local Bloch components, core amplitudes and pair concurrences.
For pure 3Q states, let `t_i = 4*s_i0²*s_i1²`. CKW gives
`C_ij² = (t_i+t_j-t_k-tau3)/2`. The audit rejects values below -1e-10; negative
roundoff within that diagnostic allowance is recorded and treated as zero before
taking a square root. This does not change classifier acceptance thresholds.
No density matrix is reconstructed. W diversity uses its Schmidt spectra, pair
concurrences, entropy and amplitudes; three-tangle is not a W diversity measure.

Targeted inverse basis adaptation is explicit: initial labels do not independently
control ideal final states conditional on sampled core/local parameters. Counts of
initial labels must not be mistaken for independent final-state coverage. Restricted
GHZ and other parameterized families do not cover every local-unitary orbit of their
SLOCC classes. In-sample metadata majority-class associations diagnose shortcuts;
they are not predictive evaluation and can overfit high-cardinality categories.

### Duplicate and leakage policy

`duplicate_audit.pauli_fidelity(m, n, q, ordering_version)` uses
`F=(1+dot(m,n))/2**q`, the squared pure-state overlap. It validates ordering,
dimension, finite values, component bounds and the pure-state squared sum, and
rejects materially out-of-range fidelities. Small roundoff excursions are returned
unchanged. Scalar checks alone do not establish physicality of arbitrary vectors;
release rows must first pass the existing scientific/storage validation.

Candidate generation uses a full-vector 10-decimal fingerprint or a fixed-width
block on the first three canonical components, followed by fidelity verification.
SQLite keeps candidate evidence on disk; at most 128 candidates are examined per
record, with truncations counted. Policy thresholds are fixed before the pilot:
identity infidelity <=1e-12, near-duplicate fidelity >=.999, block width .25 and at
most 100 example pairs. Numerical identity is not symbolic equality. Hash collisions
are not accepted as duplicates without the fidelity check. Block boundaries, caps
and unsearched pairs prevent any claim of global duplicate freedom.

The existing `slocc_split_v1` 80/10/10 assignments are unchanged. Explicit supplied
lineage is checked for crossing splits; otherwise sample IDs remain the grouping
key. IDs do not identify all equivalent states. Cross-split high-fidelity matches
are review warnings, while duplicated IDs and known broken lineage are failures.
A held-out-family proposal reserves vacuum-W from training and retains
single-excitation W. Applying it requires a new explicit split-policy version;
this audit never redistributes committed records.

### Quality gates and resource enforcement

Mandatory FAIL checks include bad labels/certificates/Pauli vectors, ordering,
identity/accounting, missing targeted quotas, checksum/manifest corruption,
known lineage leakage and unexplained replay differences. WARN includes incomplete
duplicate search, cross-split high fidelity, provenance confounding and narrow or
uneven coverage. Initial marginal deviation >25%, rejection >10%, and relevant
invariant std<.03 are review triggers; distribution warnings require >=100 samples.
They are not physical classification rules and were frozen before measurement.

`resource_planner.plan_resources` estimates storage, temporary shards, journals,
manifest growth, runtime and resume costs from documented Phase 6–7 measurements.
It checks worst-case configured request/attempt/shard bounds and disk preflight.
`ResourceGuard` checks free-space reserve, total run disk usage, process RSS and
elapsed time at existing durable writer hooks. It does not change the commit
protocol. Limits are checkpoint soft limits, not OS hard quotas: an individual
shard/sample can exceed a limit before the next check. The default checkpoint
interval is a target, not a hard interruption timer. Per-record buffers remain
bounded; manifest/catalog structures and disk-backed indices grow with history.

The planner assumes 6,072 compressed bytes/accepted record, 177.7 accepted/s,
exploratory acceptance .9685 and targeted acceptance 1.0 for estimation only.
It uses a conservative journal allowance and a 3x runtime planning range, not a
statistical confidence interval. Estimates must be recalibrated after changing
family mixture, hardware, dependencies or shard sizes.

### Commands and artifacts

```bash
# The frozen candidate configuration already exists. Do not overwrite it.
# New output path required for a new independently measured pilot:
.venv/bin/python scripts/audit_slocc_phase8.py \
  --spec configs/slocc_release_candidate.json \
  --output datasets/slocc/release_candidate_v2

PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl \
  .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
.venv/bin/python -m jupyterlab notebooks/slocc_generation
```

The runner refuses to overwrite datasets/reports. Its `--worker A|B|C` modes run
isolated subprocess experiments; `--scaling` measures comparable row workloads
with different shard counts; `--assemble` builds reports from completed evidence.
`--prepare` is only for creating a new absent specification, never silently replacing
the frozen one. The CLI is a bounded pilot harness, not unrestricted production
orchestration. Audit readers can inspect existing runs without mutating them.

Datasets are under `datasets/slocc/release_candidate_v2/{A,B,C}/pilot/` (ignored by
Git). Separate rejected JSONL projections and immutable work-unit evidence are
preserved. Per-experiment audit and performance JSON are outside the run directory.
Aggregate findings are in `docs/slocc_phase8_audit.json` and `.md`; the professor-
readable card is `docs/slocc_dataset_release_candidate.md`.

Notebook 10 loads manifest/schema information, bounded batches and aggregate plots
for class/initial/gate/family coverage, entanglement invariants, W diversity,
fidelity, leakage and resources. If the pilot is absent it uses a clearly labelled
tiny temporary demonstration, not fabricated release results. No million-scale
computation runs from the notebook.

### Final Phase 8 measurements

Revision 2 is the final candidate; the preliminary revision-1 outputs are retained
as evidence. All A/B/C logical, rejected-work, source/configuration and full audit
hashes match. There are no mandatory audit failures. The assessment is **WARN**:
two cross-split high-fidelity neighbors and approximate search/coverage limitations
require review. Use A alone; never concatenate reproducibility replicas.

| Class | Exploratory | Targeted |
| --- | ---: | ---: |
| 2Q ENTANGLED | 1315 | 1000 |
| 2Q SEPARABLE | 668 | 1000 |
| 3Q BISEPARABLE_Q0 | 150 | 1000 |
| 3Q BISEPARABLE_Q1 | 152 | 1000 |
| 3Q BISEPARABLE_Q2 | 167 | 1000 |
| 3Q FULLY_SEPARABLE | 500 | 1000 |
| 3Q GHZ | 919 | 1000 |
| 3Q W | 0 | 1000 |

| Experiment | Generation s | Audit s | Completed resume s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| A | 68.692 | 48.721 | 11.282 | 359.3 |
| B | 73.980 | 49.652 | 11.418 | 442.6 |
| C | 72.738 | 49.885 | 11.356 | 445.6 |

Targeted quotas are 1,000 per class; W contains 500 single-excitation and 500
vacuum-W samples. Exploratory 2Q accepted 1,983/2,000 and 3Q accepted 1,888/2,000.
Rejections: 17 unresolved concurrence, 112 unresolved Schmidt rank. There are no
exploratory W labels; this is expected for these continuous circuit ensembles,
not a target to force. All 36/216 initial products were observed in both engines.

Concurrence in targeted ENTANGLED spans 0.061746–0.999533; GHZ three-tangle spans
0.003814–0.999765. W q0–q1 concurrence 5/50/95 percentiles are
0.1261/0.5455/0.8998 (single excitation) and 0.0767/0.3575/0.7749 (vacuum).
All other partitions, entropies, Bloch components, amplitudes and exact quantiles
are in the JSON. Core amplitudes describe templates, not final locally rotated
basis populations. Positive CKW sqrt-roundoff near 1e-8 for analytically zero pairs
is diagnostic noise, not independently verified entanglement.

The candidate search checked 124,425 pairs: zero numerical identity pairs,
three additional fidelity>=.999 pairs, two crossing train/test and one crossing
engines. The cross-split fidelities are .9990223098 and .9993708815, both for 2Q
separable states. No candidate caps were reached, but block-boundary misses remain
possible. Known lineage was not supplied, so zero lineage violations has limited
scope. Train/validation/test counts are 9,459/1,287/1,125; assignments are unchanged.

Pauli checks: zero invalid records; max/mean squared-sum residuals
2.8422e-14/3.4520e-15; max imaginary residual 1.1796e-16. A has 26 shards,
78,761,001 Parquet bytes, 86,918,861 total run bytes and 3.690x column compression.
At 6,634.7 bytes/accepted row it is about 9.3% larger per row than the earlier
6,072-byte estimate. Workload mixtures differ; this is not an identical-config
storage or speed comparison. A generated about 172.8 accepted rows/s. RSS is a
process high-water mark including resume/audit work, not a flat-memory guarantee.

Comparable 600-row metadata experiments, three repetitions per shard size:

| Rows per shard | Actual shards | Generation median s | Completed resume median s |
| --- | ---: | ---: | ---: |
| 50 | 12 | 4.440 | 0.691 |
| 150 | 4 | 4.360 | 0.667 |
| 300 | 2 | 4.201 | 0.669 |

Full-history scans still grow with committed history. The observed small-resume
improvement does not establish million-scale behavior; no durability protocol was
weakened. File parsing, journal reading, identity lookups and profiled reconciliation
measurements are retained in the JSON (profile cumulative times overlap).

**Verification:** 1,485 pytest tests passed in 9.95 s, including all 1,428 baseline
tests and existing crash/corruption regressions. All eleven notebooks passed fresh-
process Python-cell smoke tests. Actual Jupyter kernel transport remains unverified
because sandbox socket creation raised PermissionError [Errno 1].

**Proposal only:** 100,000 targeted accepted samples per class (50,000 per W family)
plus 206,665 exploratory requests estimates about one million accepted records at
the observed acceptance rate. Estimate ~6.64 GB compressed, but budget **40 GB
working space plus 5 GB free reserve**, including 20 GB generation storage ceiling,
10 GB audit scratch allowance and 10 GB additional headroom. Suggested review caps:
1.01 million accepted, 3 million attempts, 1,500 shards, 2 GiB checkpoint RSS and
12 hours runtime. Estimated generation alone is 1.65–4.96 hours on this environment;
audit scratch/runtime and changed mixture costs remain uncalibrated. This is not a
production configuration or authorization.


### Release interpretation and next authorization

The complete Pauli vector is a reference target. A future missing-measurement
experiment must explicitly mask inputs and never expose hidden target values.
Class labels are auxiliary ground truth; initial labels, gate logs, depth, family,
engine, certificates and quality diagnostics remain provenance, not default ML
features. Ideal simulated float64 references do not imply finite-shot, hardware,
noise robustness or experimental validation. Mathematical structural evidence is
not formal interval certification. Empirical coverage is not continuous-manifold
coverage. A WARN candidate requires scientific review; it is not permission to
start production. A separate release specification, quotas, disk budget and explicit
user authorization are required before million-scale work.

For future derived-state generation, preserve an explicit parent/core lineage ID
when creating variants. A versioned digest of the original family, core amplitudes,
relative phases and role-to-qubit permutation can identify an *explicitly shared*
core; record the parent relationship before applying local variants. Do not infer
lineage merely from equal class, rounded invariant values, sample index or a coarse
fingerprint. This pilot did not supply parent/core IDs, so the known-lineage check
cannot establish independence of all local-unitary relatives. A future lineage
policy must be introduced explicitly rather than retroactively changing these splits.

The preliminary `release_candidate_v1` datasets/configuration are retained separately.
Revision 2 is the final candidate: its source snapshot includes structured corrupt-commit
FAIL handling and additional manifest distribution/completion checks. No prior shards
were rewritten. The preliminary third run completed generation but did not finish its
audit when the worker session ended; it is not counted as a verified final experiment.

Use **A/pilot** as the release-candidate dataset. B and C are deliberate logical
replicas for recovery/reproducibility verification, not additional independent
training samples. Never concatenate A, B and C to inflate dataset size. The
preliminary revision-1 output is likewise evidence, not a separate training pool.

Core-amplitude histograms refer to template roles before qubit permutation and
post-preparation local rotations, not final computational-basis populations.
The targeted boundary margin intentionally omits some extremely weakly entangled
states. The proposed vacuum-W holdout evaluates **W-family transfer only**: its
held-out subset does not contain all eight classes. Reserving the sole GHZ family
would remove targeted GHZ training coverage, so an all-class held-out-family study
needs additional independently validated families or a narrower stated question.

The current planner budgets generation storage and temporary shards. The audit's
disk-backed exact-quantile and duplicate indices require additional scratch space;
that cost is not yet calibrated at one million records. Full-history `_scan`
rebuilds still run after commits, so cumulative catalog work can grow faster than
linearly at fixed shard size. The shard-count experiment characterizes small runs;
it does not establish million-scale recovery or audit runtime. These are production
planning limitations, not reasons to remove durable validation.

## Phase 8.1 — additive scientific closure and proposed evaluation protocols

The original Phase 8 candidate remains `datasets/slocc/release_candidate_v2/A/pilot`.
B/C are verification replicas. All original package modules, candidate records and
committed splits are preserved. This workspace is not itself a Git repository;
the sibling checkout is excluded from modifications.

New review APIs:

- `release_readiness.review_pair` replays stored six-gate logs and independently
  compares statevector overlap against complete-Pauli fidelity. Numerical identity,
  declared lineage and nearby independent sample identities are distinct outcomes.
- `review_benchmarks.CandidateReview` performs bounded disk-backed fingerprint/block
  screening with exact fidelity verification; shifted blocks are diagnostic options,
  not a replacement of the release's original duplicate policy.
- `release_readiness.evaluation_assignment` returns proposed held-out-state,
  held-out-family or engine-transfer roles without changing a row. Validate known
  lineage with `evaluation_lineage_violations` on bounded proposals; use a disk-backed
  grouping implementation for production-sized overlays.
- `measurement_masks.observable_mask` selects artificial individual ideal observables.
  `setting_mask` exposes all compatible lower-order correlators from physical local
  XYZ settings. Rightmost character acts on q0, in unchanged canonical 15/63 order.
- `mask_reference(...).features()` emits only zero-filled observed values, mask,
  qubit count and ordering/mask versions. `hidden_targets()` is separate. Never export
  private dataclass contents or join provenance/class/certificate fields into features.
  Inputs must come from validated physical reference records; scalar Pauli consistency
  checks alone do not prove arbitrary vectors physical.
- `production_budget` is a planning estimate, not a production runner.
  `assess_evidence` fails closed if required verification evidence is absent or false;
  it never authorizes production.

Versioned proposals: `configs/slocc_review_policy_v1.json`,
`configs/slocc_evaluation_proposals_v1.json`, and `configs/slocc_feature_access_v1.json`.
Frozen fidelity levels are .99/.995/.999/.9995/.9999; identity infidelity remains
1e-12. No original scientific decision thresholds changed.

```bash
mkdir -p data/slocc_generation/phase8_1
PYTHONPATH=src .venv/bin/python -m pytest -q > data/slocc_generation/phase8_1/full_tests.log 2>&1
PYTHONPATH=src .venv/bin/python scripts/review_slocc_phase8_1.py
PYTHONPATH=src .venv/bin/python scripts/benchmark_slocc_review_catalog.py
MPLCONFIGDIR=/tmp/xpookynet-mpl .venv/bin/python scripts/check_slocc_notebooks.py --plain-python > data/slocc_generation/phase8_1/notebooks.log 2>&1
PYTHONPATH=src .venv/bin/python scripts/finalize_slocc_review.py
.venv/bin/python -m jupyterlab notebooks/slocc_generation/11_release_readiness.ipynb
```

The review script refreshes only Phase 8.1 reports/proposed manifests/fixtures;
real-catalog experiments use disposable temporary directories. The notebook reads
compact evidence and never reruns the pilot. Actual kernel transport could not be
verified inside this sandbox because socket creation is prohibited; Python-cell
smoke execution is reported separately.

The two flagged cross-split pairs replay as distinct nearby states, not demonstrated
identity leakage. Metadata such as controlled-gate count predicts labels well, so
provenance must remain audit-only. Generalized-GHZ has restricted LU structure;
W diversity must use pair concurrences, spectra and core parameters rather than
three-tangle. Held-out W family evaluation is not proof of full-class generalization.
Exploratory-to-targeted transfer has no W training examples in this candidate.

Reports: `docs/slocc_phase8_1_review.json`, `docs/slocc_phase8_1_review.md`, and
`docs/slocc_production_approval_package.md`. Real catalog tests separate fixed rows
from 2/24/235 shards; synthetic catalogs reach 5,000 entries but do not validate
million-row or thousands-real-shard filesystem recovery. The proposed 40 GB working
budget plus 5 GB free reserve fits the documented conservative scenario, but audit
scratch and recovery runtime remain assumptions. No million-scale data was generated.

New additive package files change the package-wide source digest used for strict
resume compatibility. Do not resume the old candidate using changed source. Read-only
verification uses its frozen release provenance; the original Phase 8 source snapshot
is retained for any future explicitly required compatible resume experiment.
Production needs a separate approved specification, operational stop conditions and
explicit authorization. The current recommendation is scoped evaluation with disclosed
WARN limitations, not an unconditional production launch.

## Phase 8.2 — standalone release candidate

`xpookynet-slocc` is the canonical installed CLI; see `docs/standalone/user_guide.md`
and the versioned scientific contract for an introduction independent of the
phase history. Existing scripts and scientific APIs remain compatible. Package
version `1.0.0rc1` does not replace algorithm/schema version identifiers. New package
files change the strict source digest, so frozen runs require their original source
for resume. Read-only verification does not mutate them. Notebooks prefer installed
imports and fall back to local `src` only if no package is discoverable.

Release artifacts and SHA256SUMS are isolated in `releases/1.0.0rc1/`; no dataset is
included. Scientific-policy and licensing approvals remain pending; neither final
1.0.0 promotion nor external publication nor million-scale generation is authorized.
