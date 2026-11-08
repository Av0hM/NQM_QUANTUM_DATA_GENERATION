# Scientific auditing

An audit asks more than whether files are intact: which classes, families, initial products and invariant ranges were sampled, and what limitations affect evaluation? The CLI is `xpookynet-slocc audit --run-dir PATH --spec SPEC.json [--report NEW.json]`. Freeze the explicit specification before assessing the run.

The existing release specification expects all eight targeted quotas and both engine definitions. Use the mixed-source or eight-class example for a full audit; use `verify` for a single partial-class dataset. Do not invent absent classes or alter audit thresholds after seeing results. `make_release(config['generation'])` builds the supported specification in the generation environment.

Reports include class counts, acceptance/rejection rates, initial-state marginals/products, circuit frequencies, invariant summaries, approximate duplicate candidates and split comparisons. Coverage is class/family conditional. W diversity uses pairwise entanglement and cut spectra because three-tangle is zero throughout W. Local Euler variation alone does not vary entanglement invariants.

PASS means declared mandatory checks passed. WARN includes scientific/evaluation limitations; it is not automatic release approval. FAIL includes corrupt/inconsistent scientific or storage evidence. Candidate duplicate blocking followed by fidelity verification is bounded and approximate, not exhaustive all-pairs search. Near-neighbors are not automatically identical states or shared lineage. Existing committed splits are never silently rewritten by an audit.

The [Phase 8.1 review](../slocc_phase8_1_review.md) and [limitations](../validation/scientific_limitations.md) explain the current WARN status and professor decisions still pending.

## RC audit path limitation

Supply an absolute run directory to `audit`, for example `--run-dir "$PWD/runs/demo"`. The current RC can report false subpath/accounting failures for a relative root. `verify` supports the demonstrated relative path. This issue was reproduced during documentation checks; no package behavior or frozen evidence was changed. A future path-normalization fix requires its own reviewed source change.
