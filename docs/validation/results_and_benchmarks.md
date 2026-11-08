# Evidence and historical benchmark results

All figures below are transcribed from existing local reports, not newly rerun large pilots. This documentation task separately runs the current source suite and bounded examples; see [current verification](documentation_verification.md). Original reports retain their full configuration, seeds, machine details and scope. Earlier conversational test counts without a local report are not independently established here.

| Evidence | Recorded result | Interpretation |
|---|---|---|
| [Phase 2](../slocc_phase2_pilot.json) | Deterministic exploratory pilot | Sampling/construction baseline; no production claim |
| [Phase 3](../slocc_phase3_pilot.json) | 2,000 requests; 1,937 accepted, 63 rejected | Conservative classifier outcomes |
| [Phase 4](../slocc_phase4_pilot.json) | 990 accepted 2Q, 947 accepted 3Q, zero Pauli failures | Complete ideal references |
| [Phase 5](../slocc_phase5_pilot.json) | 200 accepted per class, both W families | 1,600 targeted states; controlled coverage |
| [Phase 6](../slocc_phase6_pilot.json) | 2,737 accepted, 63 rejected; equivalent fresh/resumed histories | Durable bounded storage |
| [Phase 7](../slocc_phase7_benchmark.json) | Median 26.154646 s baseline vs 15.399798 s optimized, about 1.70× | Controlled reported CPU comparison; Qiskit simulation retained |
| [Phase 8](../slocc_phase8_audit.json) | 11,871 accepted, 129 rejected; zero mandatory integrity failures | Release candidate WARN |
| [Phase 8.1](../slocc_phase8_1_review.json) | 1,551 tests; two investigated distinct high-fidelity neighbors | Additive review, not split modification |
| [Standalone RC](../standalone/release_validation.json) | Source 1,569; installed 1,569; extracted-sdist 1,503 tests | Different collections; sdist excludes 66 research-evidence tests |

## Phase 8 class counts and physical consistency

Exploratory 2Q accepted: SEPARABLE 668, ENTANGLED 1,315 (1,983 total). Exploratory 3Q: FULLY_SEPARABLE 500, BISEPARABLE_Q0 150, Q1 152, Q2 167, GHZ 919, W 0 (1,888 total). The targeted component has 1,000 per class, with 500 W1 and 500 W2. A is the primary candidate; B and C are verification replicas, not extra training examples.

The report records maximum Pauli squared-sum residual ≈2.84217e−14, mean ≈3.452e−15, and maximum imaginary residual ≈1.1796e−16. No invalid reference rows were found. Targeted W acceptance includes validated certificates; exploratory W absence does not imply failure. Three-tangle alone is not a W diversity statistic.

## Performance and storage context

The measured reference machine is an Intel Core i7-1165G7 CPU under Linux, Python 3.14.8, NumPy 2.5.4, Qiskit 2.6.1 and PyArrow 26.0.1. Phase 7 retained Qiskit statevectors and selected bitmask observables after parity/benchmarking. No alternate fast statevector simulator became the recommended path.

Phase 8 A used 26 shards, 78,761,001 Parquet bytes and 86,918,861 total run bytes. Generation was about 68.69 s, audit 48.72 s and completed resume 11.28 s; peak RSS about 359.3 MiB. These are recorded workload-specific values, not universal bounds. Phase 8.1's real metadata experiment used 235 accepted rows/5 rejections with 2/24/235 shards; the separate 5,000-entry catalog experiment was synthetic.

The standalone release pilot A records 2,737 accepted/63 rejected, 16,619,857 Parquet bytes, 18,683,333 total bytes, approximately 6,072.29 payload bytes per accepted row, 16.6735 s generation wall time and 319.93 MiB child peak RSS. A/B/C logical records and audit hashes agreed. Comparisons to earlier timings are historical, not a new contemporaneous controlled benchmark.

## Coverage and approval evidence

Phase 8 targeted 2Q concurrence 5th/50th/95th percentiles were about .1071/.5304/.9523; GHZ three-tangle about .0542/.5017/.9501. These show varying entanglement strength, not complete continuous coverage. Restricted families, metadata shortcuts, approximate duplicate recall and uncalibrated million-scale recovery remain documented warnings.

The RC technical assessment is PASS, overall assessment WARN, final release/production/public publication unapproved. Historical actual-kernel transport remains unverified; 12 plain-Python notebook checks passed. Current documentation edits do not alter frozen evidence or reissue approval.
