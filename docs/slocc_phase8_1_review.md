# Phase 8.1 scientific review

## Executive summary

**WARN: suitable for a disclosed, scoped research evaluation; million-scale production is not authorized.** The two flagged pairs are distinct close neighbors, not demonstrated duplicate-state leakage. Fresh scientific and storage validation reproduces the original audit exactly. The main remaining concerns are restricted family coverage, incomplete neighbor search, metadata shortcuts and uncalibrated million-row audit/recovery costs.

Tests: **1551 passed in 10.28s**. Baseline: 1,485 passed in 10.33 s. Candidate: `datasets/slocc/release_candidate_v2/A/pilot`. All original file hashes unchanged: **True**. The sibling checkout is excluded from all writes.

Original scientific audit file SHA-256: `42b553ce46ed19db053b8273b03b3d6d358dbda115e8ed24162125672c35880c` (raw bytes); Phase 8 canonical-JSON hash: `97d17e507753d32556c1f7c41d501a1b9991366333115067b29bef2e21dbd912`. Reverification took 50.18 s. Review scan/fixtures/synthetic catalogs took 61.53 s, process high-water RSS 347.34 MiB. These timings exclude the separate real-catalog experiment.

Notebook verification: 12 plain-Python passes; actual kernel transport is unverified because sandbox socket creation raises PermissionError. Pre-existing source modules byte-identical: True.

## Individual cross-split cases

### Pair 1

- `exploratory-0f112d7c5515af008ec9daa5eb996eac1edb2744ddc6cf4964a9a7f950efa69e`: exploratory, family None, train, initial ['X+', 'Z+'].
- `targeted-b175cb84cb101fc22942b0e344e2482f18ec7cd137da9862834d69630fb0d0d2`: targeted, family product, test, initial ['X-', 'Z+'].
- Pauli fidelity 0.9990223097708136; replay overlap² 0.9990223097708139; residual 2.22e-16.
- Interpretation C: independently sampled nearby physical states, based on distinct deterministic sample identities and no declared shared lineage. Neither pair is equal up to global phase within the frozen identity tolerance. Absence of recorded lineage is not a proof of ancestry independence.
- Full initial/adaptation/gate logs, angles, lineage keys, parameters and all Pauli values are retained in the JSON report and deterministic regression fixtures. Nothing was deleted or reassigned.

### Pair 2

- `targeted-9ce033d4b48ab7078ef6d74f3946aa7784f1a7339c18853825deb142eaef23f7`: targeted, family product, test, initial ['Z-', 'Y+'].
- `targeted-340809a4bab313cb8605e669d34ec40e0fb0f239008b2c49abb4b5ac83ac2e90`: targeted, family product, train, initial ['Z+', 'Y-'].
- Pauli fidelity 0.9993708814716076; replay overlap² 0.9993708814716077; residual 1.11e-16.
- Interpretation C: independently sampled nearby physical states, based on distinct deterministic sample identities and no declared shared lineage. Neither pair is equal up to global phase within the frozen identity tolerance. Absence of recorded lineage is not a proof of ancestry independence.
- Full initial/adaptation/gate logs, angles, lineage keys, parameters and all Pauli values are retained in the JSON report and deterministic regression fixtures. Nothing was deleted or reassigned.

## Threshold survey and duplicate-search limitations

| Fidelity threshold | Verified candidate pairs | Cross-split pairs |
|---|---:|---:|
| 0.99 | 45 | 17 |
| 0.995 | 16 | 9 |
| 0.999 | 3 | 2 |
| 0.9995 | 0 | 0 |
| 0.9999 | 0 | 0 |

Checked 124,425 pairs, including 43,095 cross-split candidates out of 13,456,067 possible same-system cross-split pairs. No cap truncations. These are lower-bound counts; they are not an exhaustive prevalence estimate.

Fixture study: 32 and 96 known pairs (half identical under global phase; half nearby perturbed normalized complex states), widths 0.125/0.25/0.5, fixed versus half-cell-shifted blocks, cap 128. Exact fidelity verifies candidates; orthogonal states sharing the same blocking coordinates are rejected in regression tests. Candidate false positives mean extra comparisons, not false duplicate declarations. Fixture recall does not establish recall for the whole dataset.

| Width | Shifted blocks | Known pairs | Recall | Candidate nonmatch fraction | Seconds | Python peak bytes |
|---|---|---:|---:|---:|---:|---:|
| 0.125 | False | 32 | 0.9375 | 0.1176 | 0.0087 | 31495 |
| 0.125 | False | 96 | 0.9479 | 0.0421 | 0.0263 | 54356 |
| 0.125 | True | 32 | 1.0000 | 0.1111 | 0.0101 | 25998 |
| 0.125 | True | 96 | 1.0000 | 0.0943 | 0.0318 | 54162 |
| 0.25 | False | 32 | 0.9688 | 0.2791 | 0.0088 | 24634 |
| 0.25 | False | 96 | 0.9688 | 0.3008 | 0.0276 | 53322 |
| 0.25 | True | 32 | 1.0000 | 0.3333 | 0.0104 | 25457 |
| 0.25 | True | 96 | 0.9896 | 0.4809 | 0.0354 | 54042 |
| 0.5 | False | 32 | 1.0000 | 0.6190 | 0.0105 | 25943 |
| 0.5 | False | 96 | 0.9896 | 0.8089 | 0.0434 | 56114 |
| 0.5 | True | 32 | 1.0000 | 0.7612 | 0.0142 | 27073 |
| 0.5 | True | 96 | 1.0000 | 0.8838 | 0.0622 | 58013 |

No production search policy was changed. Rounded full-vector fingerprints can miss near states; blocks miss boundaries; caps can miss crowded neighborhoods. The supplementary frozen precision study tests rounded fingerprints at 2/6/10 decimals with fixed width .25, both block strategies and the same 96 known pairs; per-setting recall, false-candidate fraction, runtime and memory are recorded in fingerprint_sensitivity. Coarse fingerprints generate candidates only, never proof of identity.

## Evaluation and feature access

Proposed manifests are in `configs/slocc_evaluation_proposals_v1.json`. They specify a versioned deterministic rule, role/class counts and assignment digest. They are overlays only, not committed split replacements. Known lineage crossing a proposed role must fail review; equality of rounded invariants does not establish lineage.

- A: retain existing 80/10/10 held-out-state assignments, disclose approximate neighbor screening and lack of complete ancestry information.
- B: hold out vacuum-W or single-excitation-W as a whole. This evaluates W-family transfer only. Holding out generalized-GHZ leaves exploratory GHZ in training; it is a family-and-engine transfer, not evidence of comprehensive GHZ coverage. In targeted-only evaluation, that holdout removes all GHZ training examples.
- C: train exploratory/test targeted and the reverse. Exploratory training contains no accepted W samples; the W test is zero-shot class-domain transfer and must be reported separately. Never fabricate balanced coverage.
- Biseparable pair configurations correspond to different separated-qubit labels. Holding out a partition removes that label from training; call it permutation/partition transfer, not same-class family holdout. Initial labels are uniformly sampled in both engines; targeted adaptation removes conditional dependence on them. Only the current uniform phase/angle policy is available, so alternative-distribution holdouts are unsupported.

| Proposal | Test classes absent from training |
|---|---|
| held_out_states | none in combined dataset |
| vacuum_w_holdout | none in combined dataset |
| single_w_holdout | none in combined dataset |
| generalized_ghz_holdout | none in combined dataset |
| exploratory_to_targeted | W |
| targeted_to_exploratory | none in combined dataset |

Metadata-only diagnostic uses train-split category majorities, evaluated on 2412 nontrain rows. Per-system class-majority baseline: 37.396%. These descriptive correlations are not a tomography network or causal analysis.

| Metadata | Accuracy | Unseen-category fraction |
|---|---:|---:|
| generator_engine | 35.697% | 0.000% |
| logical_circuit_depth | 64.055% | 0.000% |
| controlled_gate_count | 75.663% | 0.000% |
| topology_group | 47.015% | 0.000% |
| preparation_family | 69.196% | 0.000% |
| initial_pauli_labels | 35.697% | 0.000% |
| basis_adaptation | 35.614% | 0.000% |
| certificate_type | 45.605% | 0.000% |
| angle_distribution_id | 35.697% | 0.000% |
| sampling_policy | 37.396% | 0.000% |

Feature contract: `configs/slocc_feature_access_v1.json`. Only observed ideal expectations, explicit masks, qubit count and ordering/mask versions enter `MaskedReference.features()`. Missing positions contain literal zero plus a false mask. `hidden_targets()` is a separate access path. Never serialize the full dataclass or join provenance into inputs. This is an API boundary, not a security boundary against malicious callers.
Individual masking is an artificial ideal-data experiment. Local XYZ settings expose every compatible lower-order I-or-setting correlator; e.g. XZ exposes XI, IZ, XZ. This better reflects joint local measurement acquisition, but no finite-shot correlations, shot counts or hardware noise are simulated. Tests vary hidden GHZ-phase targets and verify that observed features do not expose them.

## Scientific coverage and prioritized recommendations

1. Prioritize additional independently certified GHZ-class families before claiming broad GHZ generalization. Generalized-GHZ plus local unitaries has zero pairwise concurrence and equal single-qubit Schmidt spectra; generic GHZ-class states need not. Increasing sample count within these orbits does not fix this restriction.
2. Keep both W families and review their core-amplitude/phase and pair-concurrence distributions separately. Three-tangle is identically zero and cannot quantify W diversity. Local Euler rotations preserve all entanglement invariants; local phases of the vacuum/single-excitation form can be absorbed into local Z rotations. Phase diversity is basis diversity, not automatically new LU entanglement structure.
3. Two-qubit Schmidt pairs plus arbitrary local unitaries structurally cover pure entangled states away from the excluded boundaries, but the sampled Euler/strength measure is not Haar-uniform. The safety margin omits very weak entanglement. Biseparable pair strength varies; the isolated qubit varies locally. Alternative gate recipes would improve recipe-transfer evaluation without introducing a new SLOCC class.
4. Record explicit parent/core lineage before deriving multiple variants in future releases. Do not retroactively group unrelated samples by rounded concurrence or tangle. No new families were implemented.

| Family/class metric | 5th / median / 95th percentile |
|---|---|
| targeted/2q/ENTANGLED/schmidt_pair: concurrence | 0.107076, 0.530378, 0.952256 |
| targeted/2q/ENTANGLED/schmidt_pair: schmidt_min_q0 | 0.053615, 0.275898, 0.589365 |
| targeted/3q/GHZ/generalized_ghz: three_tangle | 0.054226, 0.501727, 0.950070 |
| targeted/3q/GHZ/generalized_ghz: schmidt_min_q0 | 0.117241, 0.383481, 0.623117 |
| targeted/3q/W/single_excitation_w: pair_concurrence_q0q1 | 0.126055, 0.545476, 0.899800 |
| targeted/3q/W/single_excitation_w: schmidt_min_q0 | 0.188599, 0.510743, 0.686559 |
| targeted/3q/W/single_excitation_w: core_amplitude_0 | 0.000000, 0.000000, 0.000000 |
| targeted/3q/W/single_excitation_w: entropy_q0 | 0.221598, 0.828039, 0.997632 |
| targeted/3q/W/vacuum_w: pair_concurrence_q0q1 | 0.076742, 0.357462, 0.774947 |
| targeted/3q/W/vacuum_w: schmidt_min_q0 | 0.080513, 0.306709, 0.562247 |
| targeted/3q/W/vacuum_w: core_amplitude_0 | 0.133215, 0.459096, 0.786034 |
| targeted/3q/W/vacuum_w: entropy_q0 | 0.056443, 0.449912, 0.900114 |
| targeted/3q/BISEPARABLE_Q0/schmidt_pair: pair_concurrence_q1q2 | 0.108927, 0.529916, 0.952610 |
| targeted/3q/BISEPARABLE_Q0/schmidt_pair: bloch_Z_q0 | -0.942194, -0.029108, 0.924748 |

Complete spectra, all pair concurrences, local Bloch coverage, core amplitudes and phase histograms are in the JSON. Amplitudes refer to pre-permutation template roles, not final basis populations. Tiny positive CKW square-root values around 1e-8 can be roundoff; these are diversity diagnostics, not verified entanglement decisions.

## Real and synthetic catalog measurements

| Rows/shard | Accepted | Shards | Generation s | Completed resume s | Interrupted resume + remaining generation s | Manifest bytes | Total disk bytes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 235 | 235 | 4.069 | 0.609 | 4.033 | 87951 | 13283166 |
| 10 | 235 | 24 | 1.062 | 0.219 | 1.009 | 11582 | 3090834 |
| 120 | 235 | 2 | 0.925 | 0.173 | 0.564 | 3647 | 2140663 |

235 real accepted rows/5 rejections, 2/24/235 real shards, three repetitions. Synthetic 100/1000/5000 catalogs measure JSON and SQLite only, not actual shard reconciliation. Interrupted recovery includes remaining generation. Timings are diagnostic, not controlled performance claims; test activity overlapped part of execution. RSS is one process high-water mark. Full scientific audit remains reverified at 11871 records, not millions.

Real-catalog process high-water RSS: 272.02 MiB. All nine interrupted/resumed runs preserve complete logical rows excluding run_id, and accepted/rejected/class accounting. Existing full-record crash regressions provide stronger logical-equality checks. Thousands-entry synthetic catalogs do not establish thousands-real-shard recovery. Full-history scanning and row/certificate revalidation remain production risks. No durability optimization or protocol change was made.

## Production budget — proposal only

Measured payload 6634.74 bytes/accepted; total run 7321.95 bytes/accepted. Proposed 800,000 targeted plus 206,665 exploratory requests yield approximately 1,000,000 accepted and 6,665 exploratory rejections if the observed rate persists. W allocation: 50,000 per family; other classes 100,000 each.

Payload estimate 6.63 GB. Conservative scenario: twice payload, 53.1 MB temporary shards, 12.29 GB metadata allowance at the 3-million-attempt cap, and 10 GB audit scratch: **35.61 GB**. Thus 40 GB working + 5 GB free reserve is reasonable under these assumptions, not a proven upper bound. Check 45 GB free before starting and periodically during production; current free space is recorded in JSON.

Generation-only estimate 1.61–4.82 hours on this environment; audit and recovery are additional and uncalibrated. About 1,001 shards plus partial partition/job shards at 1,000 rows/shard; cap 1,500. Outer target slots capped at 110,000/class, existing three attempts/slot, global cap 3 million, proposed runtime cap 12 h. These limits require a separately reviewed production configuration; this package does not enforce or launch that future workload.

## Approval gates and remaining decisions

Assessment: **WARN**, failures: []. Frozen policy: `configs/slocc_review_policy_v1.json`. Missing/failed required evidence fails closed in `assess_evidence`; production authorization is always false in this review API.

Professor approval is required for: disclosed use of close independently sampled neighbors; exact evaluation question and role overlay; feature-access contract; restricted family claims; W allocation and other quotas; disk/runtime caps; and acceptance of bounded rather than million-scale recovery evidence. Recommend scoped evaluation now, with explicit limitations. Defer million-scale launch until the versioned production configuration and operational stop conditions are approved.

No existing dataset, numerical policy, certificate, sampling distribution or committed split was modified. B/C remain verification replicas. No new production records, model, noise, hardware workflow or density-matrix reconstruction was introduced.
