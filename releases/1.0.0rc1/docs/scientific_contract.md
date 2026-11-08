# Scientific contract — Pure-State Generator 1.0.0rc1

This release candidate proposes the v1.0 scientific contract; final promotion is approval-gated. Package version, generator algorithm versions, storage schema and observable ordering are independent version identifiers. Packaging changes do not reissue scientific sample identities.

## Systems, basis and operations

Only normalized pure statevectors of dimension 4 or 8 are supported. Qiskit little-endian index j has qubit q in bit q: |q1 q0> / |q2 q1 q0>. Initial labels are stored q0 first. Pauli strings are written q(n-1)…q0; the rightmost symbol acts on q0.

Z± are |0>, |1>; X±=(|0>±|1>)/sqrt(2); Y±=(|0>±i|1>)/sqrt(2). Initialization is independently uniform among these six labels per qubit. All actual preparation and adaptation operations remain logged. Exploratory initialization influences the circuit. Targeted templates explicitly invert the initial preparation; conditional on template/local parameters, initial labels do not independently affect the ideal final state.

Only RX, RY, RZ, CRX, CRY, CRZ are permitted in logged circuits. R_P(theta)=exp(-i theta P/2), angles in radians, operations applied in log order, control active on |1>. Global phase does not affect classes or expectations. CRX(pi) followed by RZ(pi/2) on its control implements CNOT up to global phase, with relative phases accounted for.

## Sampling and classes

Exploratory uses deterministic per-sample NumPy Generator/SeedSequence streams, configured counts, axes, directed interactions and uniform [0,2pi) angles. G0 is local-only, G1 uses one interaction pair, G2 connects 3Q interactions, G3 uses deeper configured counts. Construction topology is not a physical class; unsupported 2Q configurations are rejected.

Targeted families: product states, Schmidt-pair states, all three disconnected biseparable partitions, generalized GHZ, single-excitation W, vacuum-plus-excitation W, plus logged local Euler transformations/permutations. Parameters and distribution IDs are preserved. Both W families have nonzero excitation amplitudes; vacuum W also has a vacuum amplitude. Safe boundary margins exclude some weak entanglement. Local-unitary variation does not broaden entanglement invariants. Generalized-GHZ local-unitary orbits are only a restricted part of GHZ class. No Haar-uniformity or complete manifold coverage is claimed.

2Q labels: SEPARABLE, ENTANGLED. Concurrence C=2|a0 a3−a1 a2| is cross-checked against twice the Schmidt-coefficient product.

3Q labels: FULLY_SEPARABLE; BISEPARABLE_Q0/Q1/Q2, indexing the separated qubit; W; GHZ. One-versus-rest 2×4 coefficient matrices give Schmidt spectra. Rank patterns (1,1,1), (1,2,2)/(2,1,2)/(2,2,1), and (2,2,2) distinguish product, biseparable and genuine entanglement. Complex Cayley hyperdeterminant gives tau3=4|Det(a)|. Resolved nonzero tau3 with full ranks gives GHZ. W requires full ranks plus validated structural zero-hyperdeterminant evidence; tiny numerical tau3 alone never proves W.

For amplitudes a0…a7: d1=a0²a7²+a1²a6²+a2²a5²+a3²a4²;
d2=a0a7(a3a4+a5a2+a6a1)+a3a4(a5a2+a6a1)+a5a2a6a1;
d3=a0a6a5a3+a7a1a2a4; Det=d1−2d2+4d3.

## Numerical decisions and certificates

Float64/complex128 calculations retain the established policy: normalization tolerance 1e-12; zero allowances Schmidt 64ε, concurrence 128ε, tangle 512ε; quality margins 1e-8, 1e-8, 1e-10 respectively; consistency tolerance 4096ε, ε=float64 machine epsilon. No silent renormalization or tolerance relaxation. Boundary acceptance requires applicable validated structural evidence, not only floating-point near-zero tests.

ACCEPTED, REJECTED_AMBIGUOUS and REJECTED_INVALID are validation statuses, not new physical classes. Rejected samples have no accepted class label and remain separate from clean Parquet rows. Structured reasons and attempt identities are retained. Targeted retries are bounded and counted.

Certificates bind mathematical family, parameter domain, permitted transformations, qubit roles, approved circuit replay and final-state agreement. A claimed target/family string is insufficient. Structural certificates are ideal-model evidence, not formal interval-arithmetic proofs. Exact boundaries cannot generally be established from arbitrary floating-point amplitudes alone.

## Complete ideal Pauli references

For every nonidentity Pauli P, m_P=<psi|P|psi>. Ordering is Cartesian product of I,X,Y,Z, omitting all-I, version `pauli_IXYZ_lexicographic_no_identity_v1`. Counts are 15/63. Values are float64, real within tolerance, bounded within numerical tolerance of [-1,1], without clipping invalid data. The complete pure-state squared sum is 3/7. This identity alone is not proof that arbitrary vectors are physical. Qiskit is the reference; optional bitmask evaluation is independently parity-tested. No finite shots, noise or density-matrix reconstruction.

## Records, durability and reproducibility

Unchanged `slocc_dataset_v1` schemas (storage software `slocc_storage_v1`) preserve IDs, seeds, configurations, all gates/angles, preparations/adaptations, classification metrics/certificates, fixed-size float64 Pauli vectors and split/group provenance. Statevectors are transient; density matrices are not persisted.

SHA256 split policy `slocc_split_v1` groups explicit lineage when supplied, otherwise sample ID. Default proportions 80/10/10. IDs alone do not prevent equivalent-state leakage. Existing published splits are immutable. Proposed family/domain overlays require separate policy review.

Local POSIX protocol: temporary shard, validated footer/schema/count, fsync, durable intent, atomic rename, immutable commit, atomic manifest. Single-writer locking and durable history remain authoritative. Resume rejects incompatible scientific configuration or software/source environment. Package changes alter the source digest even when algorithms are unchanged; frozen runs must use their frozen environment. Cross-version bitwise identity is not promised. Network/cloud filesystems and distributed writers are unvalidated.

## Audit interpretation and empirical limits

Verify checks storage, work coverage and attached scientific evidence; audit adds coverage and approximate duplicate/leakage diagnostics using an explicit scientific release specification. The complete-Pauli fidelity formula F=(1+m·n)/2^q verifies candidate pairs. Approximate candidates, quantization boundaries and caps prevent a claim of global duplicate freedom.

Phase 8.1 retained two distinct close neighbors (F≈.999022 and .999371), with no declared common lineage. Retention/evaluation policy approval remains pending. Metadata-only class prediction from controlled-gate count reached 75.7%; provenance, certificates and SLOCC labels must not enter reconstruction features. Only observed values, masks and legitimate measurement context are inputs; hidden Pauli entries are targets. Empirical distributions do not establish continuous-class coverage.

The 12,000-request candidate and small catalog experiments do not prove million-scale audit/recovery behavior. No million-scale production or external publication is authorized by this contract.
