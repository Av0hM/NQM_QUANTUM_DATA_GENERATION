# Scientific and operational limitations

## Scientific scope

Only normalized ideal pure 2Q/3Q statevectors are generated and classified. There is no mixed-state generator, noise process, finite-shot acquisition, hardware validation, neural-network training or density-matrix reconstruction. Ideal expectations are exact model references subject to floating-point precision, not experimental observations.

The eight labels are exhaustive in the stated pure-state scope, but floating-point evidence can be unresolved. The classifier rejects such samples; it does not introduce another physical class. Structural certificates provide ideal algebra and exact replay binding, not formal interval-arithmetic bounds on all numerical operations.

## Sampling and diversity

Uniform angles and randomized circuits are not Haar-uniform state sampling. Targeted initialization is explicitly inverted; initial-label coverage does not independently diversify its final conditional distribution. Local unitaries change Pauli measurements but preserve entanglement invariants. Generalized-GHZ templates and the bounded W families provide restricted, policy-dependent coverage; a large row count cannot establish comprehensive manifold coverage. Natural exploratory proportions and quota-controlled targeted proportions answer different questions.

Metadata such as family, controlled-gate count, topology and certificate type can act as class shortcuts. Keep them outside future reconstruction inputs. Hidden Pauli entries are targets, not features. Held-out-family and cross-engine evaluation proposals test specific shifts, not universal generalization.

## Duplicate and split limitations

SHA256 grouping preserves known lineage assignments but cannot discover equivalent states from unrelated recipes. The bounded candidate detector is approximate; no global duplicate freedom is established. Phase 8.1's two cross-split high-fidelity pairs are distinct nearby states with no declared shared lineage. They remain in the frozen candidate with the policy warning disclosed; no split was reassigned. Near-neighbors are not automatically exact leakage, but can affect evaluation difficulty.

## Engineering limits

Durability assumes a local POSIX filesystem with working rename/fsync/locking. Tests inject process crashes and corruption; no hardware power-cut or cloud/network-filesystem guarantee is claimed. Batch buffers are bounded, but manifests, indices, catalogs and audit scratch grow with history. Million-scale costs are projections, not directly calibrated production results. CPU timings and RSS high-water marks depend on environment, workload and process lifetime.

Only the reference Linux/Python 3.14 environment was fully exercised for the release candidate. Declared Python/dependency ranges are not an executed compatibility matrix. Fresh online dependency resolution was restricted by DNS; historical installed validation used an isolated environment with copied reference dependencies. Twelve notebook plain-Python checks do not establish Jupyter kernel transport, which was blocked by sandbox sockets.

## Release interpretation

Technical PASS and scientific WARN can coexist. Professor approval, license/publication decisions and production authorization remain separate gates. This documentation does not resolve them by assertion, change tolerances or approve final 1.0.0. See the [production approval package](../slocc_production_approval_package.md) and [release decision](../standalone/release_decision.json).
