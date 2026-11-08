"""Human-readable release reports derived from measured machine records."""
from .observables import pauli_specification


def render_audit(report: dict) -> str:
    a=report['audit']; p=report['experiments']['A']; quality=a['quality']
    lines=['# XpookyNet Phase 8 scientific audit', '',f"Assessment: **{quality['status']}**. Million-scale production is not authorized.", '',
        f"Accepted: **{a['accepted']}**; rejected attempts: **{a['rejected']}**; total attempts: **{a['attempts']}**.",
        f"Generation: {p['generation_seconds']:.3f} seconds; audit: {p['audit_seconds']:.3f} seconds; process peak RSS: {p['peak_rss_mib']:.1f} MiB.",
        f"Parquet bytes: {a['storage']['parquet_bytes']:,}; shards: {a['storage']['shards']}.",
        f"Logical and scientific-audit equality across A/B/C: **{report['reproducibility']['equal']}**.", '',
        '| Engine/system/class | Accepted |','| --- | ---: |']
    lines.extend(f'| {k} | {v} |' for k,v in sorted(a['class_counts'].items()))
    lines += ['', '## Numerical and leakage checks', '',
        f"Maximum Pauli squared-sum residual: {a['pauli_consistency']['maximum_squared_sum_residual']:.3g}.",
        f"Candidate pairs checked: {a['duplicates']['candidate_pairs']}; numerical identity pairs: {a['duplicates']['numerically_identical_pairs']}; additional high-fidelity pairs: {a['duplicates']['confirmed_near_pairs']}.",
        f"Cross-split numerical identity / near pairs: {a['duplicates']['cross_split_identical']} / {a['duplicates']['cross_split_near']}.",
        a['duplicates']['coverage'], '', '## Quality gates', '']
    lines += ['- FAIL: '+x for x in quality['failures']] or ['- No mandatory audit failures.']
    lines += ['- WARN: '+x for x in quality['warnings']]
    lines += ['', '## Interpretation', '',
        'All reports use frozen, pre-pilot thresholds. W diversity is measured through Schmidt spectra, local entropies, CKW pair concurrences and core amplitudes; three-tangle alone is not a W diversity measure.',
        'Initial-product counts describe accepted samples. Targeted basis adaptation removes ideal dependence on initial labels conditional on core/local parameters. Metadata associations are descriptive, not ML validation.',
        'The family holdout proposal retains vacuum-W as a test family while single-excitation W remains available for training. It is not applied to committed splits.',
        'Resume and source checks remain strict. Recovery costs grow with history; resource estimates are environment-specific. See the JSON for complete histograms, quantiles, family distributions, measured shard scaling and budgets.',
        'No empirical audit proves full continuous-state coverage or global duplicate freedom. This is a reviewable release candidate, not an unconditional production approval.']
    return '\n'.join(lines)+'\n'


def render_dataset_card(report: dict, spec: dict) -> str:
    a=report['audit']
    return f'''# XpookyNet ideal pure-state release candidate

Version: {spec['version']}; audit: {a['version']}; release digest: `{a['release_digest']}`.
Status: **{a['quality']['status']} — scientific review required before production**.

## Purpose and intended use

This dataset supports future reconstruction of missing Pauli expectations from a selected observed subset. Full Pauli vectors are reference targets; hidden entries must never be exposed as model inputs. Density-matrix reconstruction is not the current research objective. No experimental hardware validation is claimed.

Data represents ideal normalized pure states. Values are simulated expectation references within float64 precision. No finite-shot measurements, device noise, mixed states, hardware acquisition or neural-network training are included. Samples are **not Haar-uniform**.

## Systems and mathematical labels

2Q: SEPARABLE, ENTANGLED. 3Q: FULLY_SEPARABLE, BISEPARABLE_Q0, BISEPARABLE_Q1, BISEPARABLE_Q2, W, GHZ. A biseparable index identifies the separated physical qubit.

Concurrence, per-cut Schmidt singular values and complex Cayley hyperdeterminant/three-tangle determine labels independently of requested targets. Existing conservative guard bands reject unresolved cases. Boundary classes require validated evidence. W certificates bind approved analytical templates, parameters, local transformations and exact circuit replay. Certificates are ideal-model structural evidence, not formal interval-arithmetic proofs.

## Generation distributions

Dataset A uses the explicitly configured six-gate ensembles and G0–G3 topologies, preserving natural class frequencies and rejection reasons. Dataset B uses separate class quotas and approved product, Schmidt-pair, generalized-GHZ, single-excitation-W and vacuum-W families. Core amplitudes vary; independent local Euler rotations change basis without changing entanglement invariants. Targeted families cover restricted regions, particularly generalized-GHZ local-unitary orbits; no comprehensive class coverage is claimed.

Only RX, RY, RZ, CRX, CRY, CRZ are logged. Angles are radians and gates act in list order. Initial X+, X-, Y+, Y-, Z+, Z- labels are sampled independently and uniformly per physical qubit. Targeted generation explicitly logs inverse basis adaptation: original labels do not independently influence ideal final states conditional on core/local parameters. Exploratory initialization is retained physically.

The complete configuration, per-family distributions, margins, quotas, local layers, seeds and backend versions are in `configs/slocc_release_candidate.json`. Exploratory and targeted engines remain separate physical partitions and typed fields; no unrecorded mixture is defined.

## Observable and field specification

Ordering version: `{pauli_specification(2).ordering_version}`. Cartesian product of I,X,Y,Z, removing identity; rightmost character acts on q0. Statevector basis is |q1 q0> / |q2 q1 q0>. All 15/63 expectations are float64 fixed-size Arrow lists.

2Q ordering: `{', '.join(pauli_specification(2).labels)}`.

3Q ordering: `{', '.join(pauli_specification(3).labels)}`.

Typed fields preserve sample/run IDs, index/attempt/seed, configuration/schema/backend provenance, initial labels/preparation/adaptation, ordered gates, angles/control/target, depth/counts/topology/family, verified labels and invariants, certificate evidence, Pauli vectors and split/group information. Versioned JSON fields preserve full scientific evidence; no statevectors or density matrices are stored. See `dataset_schema.py` and manifest schema metadata for exact field types.

## Quality and empirical coverage

Accepted records: **{a['accepted']}**; rejected attempts: **{a['rejected']}**.
Class distributions, family coverage, concurrence/three-tangle quantiles, W pairwise concurrences, local entropies/Bloch vectors, initial-product frequencies and gate/angle histograms are in `docs/slocc_phase8_audit.json` and the accompanying audit report. Missing or sparsely sampled regions are not inferred to be impossible. Purity identity sums are 3/7; the maximum observed residual is {a['pauli_consistency']['maximum_squared_sum_residual']:.3g}.

Numerical identity pairs found: {a['duplicates']['numerically_identical_pairs']}; additional high-fidelity pairs: {a['duplicates']['confirmed_near_pairs']}. Cross-split identity/near pairs: {a['duplicates']['cross_split_identical']}/{a['duplicates']['cross_split_near']}.

## Splits and shortcuts

Existing slocc_split_v1 uses stable cryptographic hashing with 80/10/10 proportions for this release. Explicit lineage is used if supplied; otherwise sample ID is the grouping key. Sample IDs do not identify all equivalent physical states. Approximate, bounded candidate search followed by exact Pauli-fidelity evaluation cannot prove global duplicate freedom. Numerical identity thresholds are not symbolic proofs. Cross-split high-fidelity findings require review; this release does not silently reassign existing splits.

A separate future held-out-family evaluation can reserve vacuum-W entirely from training, retaining single-excitation-W training examples. It needs an explicit new split-policy version. Family coverage is not the same as held-out-state evaluation.

Circuit depth/counts, initialization, family, engine, angle-distribution IDs and certificates may reveal the label. They are provenance/quality metadata, not default model features. SLOCC labels are auxiliary ground truth; complete Pauli vectors are targets. Any future observed-feature mask must prevent target leakage.

## Reproducibility, resources and limitations

A/B/C logical record and scientific-audit equality: {report['reproducibility']['equal']}. Source/environment digests, exact configuration, gate logs, immutable commits, checksums and separate rejected-attempt diagnostics are preserved. Qiskit statevectors and bitmask Pauli references retain existing numerical policy. Backend changes cannot silently resume runs.

Environment: {spec['provenance']}. Hardware details and measured runtime/RSS/shard scaling are in the audit JSON. Local POSIX durability assumptions apply; cloud/network-filesystem guarantees are not established. Resource estimates are planning assumptions, and checkpoint memory/runtime checks are soft bounds rather than OS-enforced limits.

Million-scale production, noise/finite-shot inference, device validation, class-manifold uniformity and unrestricted ML generalization are unsupported interpretations. This release candidate requires documented warning review and a separately authorized production configuration.
'''
