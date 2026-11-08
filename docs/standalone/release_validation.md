# Standalone release validation — 1.0.0rc1

**Technical PASS; release assessment WARN.** No final-release, production or public-publication approval is inferred.

Baseline: 1551 passed in 10.04s. Source: 1569 passed in 12.58s. Installed imports: 1569 passed in 14.00s. Extracted sdist: 1503 passed in 13.95s. All 12 notebooks passed installed-package Python-cell execution. Actual kernel transport was denied by sandbox sockets.

Both build formats succeeded offline using existing build tooling. The wheel was installed with pip into an isolated venv and tested from /tmp without PYTHONPATH. Validated dependencies were copied offline; pip check passed. Fresh dependency resolution is unverified. The historical approval-evidence test module is not redistributed in the sdist; all original tests remain executed in the research checkout.

Source digest: `e24c75cc8ccc3b8bc25f49627381ebb9559b40e46ce71fa1f01f66a1099d3d83`. Frozen candidate: 11871 records verified read-only; all file hashes unchanged. The sibling checkout is clean. Scientific modules are byte-identical to the frozen source; only package __init__ gains version/docstring metadata.

| History | Accepted | Rejected | Generation wall s | Internal pipeline s | Completed resume s | Parquet bytes | Total bytes | Child-process high-water MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 2737 | 63 | 16.674 | 16.155 | 3.079 | 16619857 | 18683333 | 319.93 |
| B | 2737 | 63 | 17.991 | 14.933 | 3.113 | 16619857 | 18683332 | 326.75 |
| C | 2737 | 63 | 17.025 | 16.483 | 3.141 | 16619857 | 18683332 | 340.64 |

B internal timing covers its resume invocation; wall time includes interruption plus resume. RSS is a child-process high-water mark that can include verification/audit, not retained live heap. Generation/classification/Pauli/adapter/writer stage timings are in JSON; targeted stages are combined.

A/B/C full logical hashes, certificates, gates, parameters, labels, Pauli vectors, splits, rejected work and complete audits match. The 800 targeted rows include 100 per class and 50 per W family. Exploratory acceptance is 990 2Q and 947 3Q, with 63 total rejections. No replicas are counted as extra training data.

Uninterrupted pipeline median 16.319 s versus historical Phase 7 optimized 15.400 s (1.060× runtime); historical unoptimized 26.155 s. Same normalized configuration, two current repetitions versus three historical. No major regression or new acceleration claim. Current A throughput: 164.15 accepted/s including CLI startup.

Retained scientific WARN items: nearby independent cross-split states, incomplete duplicate search, restricted GHZ/W families, provenance shortcut risk, and unmeasured million-scale audit/recovery. Feature inputs remain observed values and masks, not labels/provenance/hidden references. Professor approval, licensing decision and separate production specification/authorization remain pending.

Files: pyproject/MANIFEST/README; package __init__, cli.py, dataset_inspection.py; four packaged JSON examples; standalone CLI tests; installed-release validator/finalizer scripts; twelve notebook import bootstraps; developer guide appendix; standalone user/API/scientific/reproducibility/decision/card/validation documents. Existing scientific and durability modules were not redesigned.

Preliminary engineering pilots are retained separately as development evidence. Only standalone_1_0_0rc1_release is the final installed-package validation pilot. No dataset is included in the release artifacts.
