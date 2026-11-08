# Complete ideal Pauli expectation vectors

For a normalized pure vector ψ and a Pauli string P, mP=⟨ψ|P|ψ⟩. P is a tensor product of I,X,Y,Z; it is Hermitian, so its expectation is real, and its eigenvalues are ±1, so −1≤mP≤1. There are 4ⁿ strings including identity. Excluding the all-identity string leaves **15 for 2Q** and **63 for 3Q**.

`observables.PauliSpecification` freezes the ordering version `pauli_IXYZ_lexicographic_no_identity_v1`. Labels are Cartesian-product lexicographic order over I,X,Y,Z, with only II/III removed. The full 2Q sequence is:

```text
IX IY IZ XI XX XY XZ YI YX YY YZ ZI ZX ZY ZZ
```

For 3Q use the same rule, starting IIX, IIY, IIZ, IXI and ending ZZX, ZZY, ZZZ; the manifest stores all labels, so no consumer should infer a different ordering. Rightmost character acts on q0: IZ is Z(q0), ZI is Z(q1). Initial-label lists instead run q0-first.

## Independent analytical examples

| State | Nonzero examples |
|---|---|
| \|00⟩ | IZ=ZI=ZZ=1; all X/Y-containing strings vanish |
| Bell (\|00⟩+\|11⟩)/√2 | XX=1, YY=−1, ZZ=1; ZI=IZ=0 |
| cosθ\|00⟩+sinθ\|11⟩ | XX=sin2θ, YY=−sin2θ, ZZ=1, IZ=ZI=cos2θ |
| GHZ | XXX=1; XYY=YXY=YYX=−1; ZZI=ZIZ=IZZ=1 |
| Standard W | ZII=IZI=IIZ=1/3; XXI=YYI=2/3 |

The table lists selected entries, not sparse serialization of the reference vector. All 15/63 entries are calculated, including zero and negative values and complex-state cases.

## Deriving the whole-vector identity

The Pauli strings form an orthogonal operator basis: Tr(PQ)=dδPQ, d=2ⁿ. For the proof only, write ρ=|ψ⟩⟨ψ|=d⁻¹ΣP mP P. Orthogonality gives Tr(ρ²)=d⁻¹ΣP mP². Purity makes Tr(ρ²)=1; the identity coefficient is mI=Trρ=1. Therefore ΣP≠I mP²=d−1, equal to 3 or 7. This proof uses an operator expansion, but the implementation does **not** reconstruct or store a density matrix. Satisfying this single scalar identity is not sufficient to certify an arbitrary list as a physical Pauli vector.

## Reference and bitmask arithmetic

The Qiskit path caches `Pauli(label)` objects and evaluates `Statevector.expectation_value`. The optional bitmask path precomputes an X/Y flip mask x, Z/Y phase mask z, and number of Y operators k. Since Y|0⟩=i|1⟩ and Y|1⟩=−i|0⟩,

\[P|j\rangle=i^k(-1)^{\mathrm{popcount}(j\mathbin{\&}z)}|j\mathbin{\oplus}x\rangle,\]
\[m_P=\sum_j \psi^*_{j\oplus x}\,i^k(-1)^{\mathrm{popcount}(j\&z)}\psi_j.\]

This uses only basis permutations and phases, with the conjugate at the permuted index. It has the same exact mathematical action as the tensor-product matrix. Independent dense-matrix and Qiskit comparisons test every component, including Y signs and global phases. Qiskit remains the statevector engine and the old observable API default.

## Validation contract

No silent normalization, rounding or clipping occurs. `IMAGINARY_TOLERANCE=128ε`; `RANGE_TOLERANCE=1e−12+128ε`. The sum allowance is (2ⁿ−1)(2t+t²)+256(4ⁿ−1)ε for t=1e−12, accounting for accepted norm-squared drift and accumulation. Invalid inputs or nonreal/out-of-range/inconsistent expectations yield a structured rejected result. `validate=False` skips only the squared-sum test and returns `NOT_VALIDATED`, never a clean validated vector.

```mermaid
flowchart LR
  A[Validated statevector] --> B[Canonical PauliSpecification]
  B --> C{Explicit observable backend}
  C --> D[Cached Qiskit Pauli]
  C --> E[Precomputed bitmask action]
  D --> F[Shared reality, range and sum checks]
  E --> F
  F --> G[Float64 vector and diagnostics]
```

These values are ideal simulated expectations within floating-point precision, not finite-shot estimates. Future masking experiments must separate observed entries from hidden targets.
