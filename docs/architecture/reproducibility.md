# Reproducibility and versioning

## Random choices and identities

`sampling.sample_rng` validates master seed and sample index as nonnegative uint64 values. It splits each into two 32-bit words, appends eight words from the SHA256 configuration digest, then constructs NumPy `SeedSequence` and PCG64. No process-global NumPy RNG or Python randomized `hash()` participates. Sample 500 therefore has the same draws alone or in a differently ordered batch under the same configuration/version/environment.

Exploratory configuration digests include `exploratory_v1`. Targeted digests include `targeted_v1`, and each attempt derives a separate SHA256 digest from configuration and attempt index. The accepted record retains attempt provenance and previous failures. Batch size and scheduling do not select new angles; changing a sampling config or generator version intentionally changes its stream. Existing sample IDs are preserved by storage and enrichment.

## Several versions, different meanings

| Version | Meaning |
|---|---|
| `1.0.0rc1` | Python package release; not final 1.0.0 approval |
| `exploratory_v1`, `targeted_v1` | Sampling/generation algorithms |
| `pure_slocc_v1` | Classifier implementation contract |
| `slocc_dataset_v1` | Storage record schema |
| `pauli_IXYZ_lexicographic_no_identity_v1` | Reference index mapping |
| `slocc_split_v1` | Stable split mapping |
| Observable backend/reference version | Arithmetic algorithm provenance, separate from ordering |

Manifests preserve configuration hashes, environment versions and a package-source digest. That digest is computed from package Python files. Even a source-only refactor can invalidate resume compatibility; this is why documentation changes avoid touching package modules. Current Git commit is useful workspace provenance but is not substituted for the original source digest in frozen evidence.

## Numerical and storage boundaries

Qiskit statevector remains authoritative. Qiskit and bitmask observable outputs agree within validated tolerances, not necessarily bit-for-bit. Backend configuration is explicit and part of run compatibility; changing it mid-resume is rejected. Float64 references are not rounded for equality. Logical record hashes compare accepted contents across equivalent histories; Parquet byte checksums establish individual shard integrity and need not agree across writer versions or different shard boundaries.

The split function hashes an explicit group key with SHA256 and deterministic proportions (default 80/10/10). Known lineage should supply a shared grouping key. When only a sample ID is available it cannot discover physical equivalence between independent recipes. Approximate fidelity-based audit supplements, but does not prove, leakage freedom. Proposed held-out-family policies do not modify the frozen split.

## Reproduction checklist

Retain the exact configuration, master seed/index coverage, generator and backend versions, dependency environment, source digest, manifests/commits, rejection evidence and audit specification. Use `resume` with the original run ID and compatible source/environment. Verify the completed run and compare logical records rather than only row totals.

An unchanged software environment supports the strongest deterministic claims tested here. Cross-platform/library-version bitwise equality is not guaranteed. Exact certificate replay also depends on its numerical execution path. Historical records include original hardware/software and timings; new documentation cannot retroactively certify another environment.
