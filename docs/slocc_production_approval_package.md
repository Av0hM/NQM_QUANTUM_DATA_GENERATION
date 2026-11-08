# XpookyNet production approval package

**Decision requested: approve a scoped research evaluation and review a future production specification. Production is not authorized by this package.**

The release candidate contains 11,871 validated ideal pure states (3,871 exploratory, 8,000 targeted), with 129 recorded exploratory rejections. Fresh verification matches the original audit and all candidate file hashes remain unchanged. The two high-fidelity cross-split cases are distinct neighboring states, not demonstrated duplicate leakage.

Verification: 1551 passed in 10.28s. Assessment: **WARN**; zero mandatory failures in executed checks. Detailed evidence: [Phase 8.1 review](slocc_phase8_1_review.md), [machine-readable report](slocc_phase8_1_review.json), [candidate dataset card](slocc_dataset_release_candidate.md).

## Approval checklist

- [ ] Accept documented near-neighbor findings without deleting or reassigning records.
- [ ] Select held-out-state, W-family transfer and/or generator-domain evaluation; disclose missing W training coverage for exploratory-to-targeted transfer.
- [ ] Approve observed-value/mask-only reconstruction inputs; hidden targets and class/provenance metadata remain separate.
- [ ] Accept restricted generalized-GHZ coverage and W-family limits; do not claim manifold-uniform sampling.
- [ ] Review 100,000 accepted/category, 50,000 per W family, and 206,665 exploratory requests in a new production configuration.
- [ ] Approve 40 GB working + 5 GB free reserve and enforce attempt, shard, runtime and disk stop conditions.
- [ ] Resolve unmeasured million-row audit scratch/recovery behavior, preferably by a separately bounded operational rehearsal with realistic shard counts.
- [ ] Provide separate explicit production authorization after configuration review.

The 35.61 GB conservative working scenario fits the proposed budget under stated assumptions. Generation is estimated at 1.61–4.82 hours; full audit/recovery time is not established. Real recovery experiments cover 235 accepted records and up to 235 shards; 5,000-entry synthetic catalogs are not a million-record filesystem benchmark.

No signature or approval is implied. Ideal-model certificates are not interval proofs. These are simulated exact-expectation references within floating-point precision, without finite-shot noise or device validation. Million-scale generation remains stopped.
