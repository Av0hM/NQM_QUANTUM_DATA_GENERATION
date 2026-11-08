# 1.0.0rc1 release notes

Standalone packaging and release engineering only. Existing scientific algorithms, numerical tolerances, sampling identities, record schema, certificate semantics and storage transaction protocol are unchanged.

Added: canonical CLI; read-only generic dataset inspection/verification; explicit budgeted example envelopes; complete standalone scientific/user/API documentation; reference dependency snapshot; offline wheel-install validation; installed-package pilot and release checksums. Package version is independent of `exploratory_v1`, `targeted_v1`, `pure_slocc_v1`, `slocc_storage_v1` and observable/split versions.

The existing Python imports remain available. `__version__` and the CLI are additive. Notebook bootstraps now prefer an installed package and fall back to local src only when unavailable. The legacy scripts remain operational.

The package-wide source digest changes for this release, so old frozen datasets must use their recorded source/environment for resume. Read-only verify/audit remains available without rewriting them. No migration or silent schema conversion is introduced.

RC status remains WARN pending scientific/evaluation and licensing decisions. No PyPI publication, public dataset release, final 1.0.0 promotion or million-scale generation was authorized. Python version lower bounds are declared compatibility targets, not an executed minimum-version matrix. Build/installation and platform limitations are explicit in reproducibility.md.
