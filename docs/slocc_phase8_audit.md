# XpookyNet Phase 8 scientific audit

Assessment: **WARN**. Million-scale production is not authorized.

Accepted: **11871**; rejected attempts: **129**; total attempts: **12000**.
Generation: 68.692 seconds; audit: 48.721 seconds; process peak RSS: 359.3 MiB.
Parquet bytes: 78,761,001; shards: 26.
Logical and scientific-audit equality across A/B/C: **True**.

| Engine/system/class | Accepted |
| --- | ---: |
| exploratory/2q/ENTANGLED | 1315 |
| exploratory/2q/SEPARABLE | 668 |
| exploratory/3q/BISEPARABLE_Q0 | 150 |
| exploratory/3q/BISEPARABLE_Q1 | 152 |
| exploratory/3q/BISEPARABLE_Q2 | 167 |
| exploratory/3q/FULLY_SEPARABLE | 500 |
| exploratory/3q/GHZ | 919 |
| targeted/2q/ENTANGLED | 1000 |
| targeted/2q/SEPARABLE | 1000 |
| targeted/3q/BISEPARABLE_Q0 | 1000 |
| targeted/3q/BISEPARABLE_Q1 | 1000 |
| targeted/3q/BISEPARABLE_Q2 | 1000 |
| targeted/3q/FULLY_SEPARABLE | 1000 |
| targeted/3q/GHZ | 1000 |
| targeted/3q/W | 1000 |

## Numerical and leakage checks

Maximum Pauli squared-sum residual: 2.84e-14.
Candidate pairs checked: 124425; numerical identity pairs: 0; additional high-fidelity pairs: 3.
Cross-split numerical identity / near pairs: 0 / 2.
Approximate: full-vector rounded fingerprint OR first-three-component fixed-width block, capped prior candidates per record. Boundary and cap misses are possible. Numerical identity is not symbolic proof; no global duplicate-freedom claim.

## Quality gates

- No mandatory audit failures.
- WARN: APPROXIMATE_DUPLICATE_SEARCH
- WARN: HIGH_FIDELITY_CROSS_SPLIT_PAIRS
- WARN: PROVENANCE_IS_NOT_MODEL_INPUT
- WARN: SAMPLE_ID_SPLITS_DO_NOT_PROVE_STATE_INDEPENDENCE
- WARN: TARGETED_INITIALIZATION_INVERTED

## Interpretation

All reports use frozen, pre-pilot thresholds. W diversity is measured through Schmidt spectra, local entropies, CKW pair concurrences and core amplitudes; three-tangle alone is not a W diversity measure.
Initial-product counts describe accepted samples. Targeted basis adaptation removes ideal dependence on initial labels conditional on core/local parameters. Metadata associations are descriptive, not ML validation.
The family holdout proposal retains vacuum-W as a test family while single-excitation W remains available for training. It is not applied to committed splits.
Resume and source checks remain strict. Recovery costs grow with history; resource estimates are environment-specific. See the JSON for complete histograms, quantiles, family distributions, measured shard scaling and budgets.
No empirical audit proves full continuous-state coverage or global duplicate freedom. This is a reviewable release candidate, not an unconditional production approval.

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
