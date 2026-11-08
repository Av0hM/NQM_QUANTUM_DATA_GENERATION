# Pure-state SLOCC classification

LOCC permits local quantum operations coordinated by classical messages. SLOCC asks for mutual convertibility with nonzero probability, rather than deterministic success. For pure states this equivalence is characterized by invertible local maps. It is coarser than local-unitary equivalence: states can share a SLOCC label while having different invariant magnitudes and experimental usefulness.

The taxonomy used here follows W. Dür, G. Vidal and J. I. Cirac, *Three qubits can be entangled in two inequivalent ways*, Physical Review A **62**, 062314 (2000), [arXiv:quant-ph/0005115](https://arxiv.org/abs/quant-ph/0005115), [DOI](https://doi.org/10.1103/PhysRevA.62.062314). The residual three-tangle is associated with V. Coffman, J. Kundu and W. K. Wootters, *Distributed entanglement*, Physical Review A **61**, 052306 (2000), [arXiv:quant-ph/9907047](https://arxiv.org/abs/quant-ph/9907047), [DOI](https://doi.org/10.1103/PhysRevA.61.052306). The numerical policies below are this software's conservative implementation choices, not additional classes proposed by those papers.

## Two qubits

For a=(a₀,a₁,a₂,a₃) in |q1 q0⟩ order,

\[C=2|a_0a_3-a_1a_2|.\]

A normalized product state has coefficient matrix of rank one, so determinant and C vanish. Otherwise it is entangled. If the two Schmidt coefficients are s₀,s₁, C=2s₀s₁; the implementation checks agreement independently by SVD. Normalized values lie in [0,1]. A generalized Bell core cosθ|00⟩+e^{iφ}sinθ|11⟩ has C=|sin2θ|.

## Three cut ranks

Reshape amplitudes as a 2×2×2 array with axes (q2,q1,q0). For cut q move axis 2−q to the front and reshape to 2×4. Its singular values give the Schmidt coefficients for that physical qubit against the rest. The squared coefficients are the reduced single-qubit eigenvalues, an independent test reference.

| Ranks in q0,q1,q2 order | Class |
|---|---|
| (1,1,1) | FULLY_SEPARABLE |
| (1,2,2) | BISEPARABLE_Q0 |
| (2,1,2) | BISEPARABLE_Q1 |
| (2,2,1) | BISEPARABLE_Q2 |
| (2,2,2) | Genuine tripartite entanglement; use three-tangle |

Other resolved patterns are inconsistent for a pure three-qubit state and trigger failure. The index on BISEPARABLE identifies the **individual separated qubit**, not an entangled pair index.

## Hyperdeterminant and three-tangle

With complex amplitudes a₀,…,a₇:

\[
\begin{aligned}
d_1&=a_0^2a_7^2+a_1^2a_6^2+a_2^2a_5^2+a_3^2a_4^2,\\
d_2&=a_0a_7(a_3a_4+a_5a_2+a_6a_1)+a_3a_4(a_5a_2+a_6a_1)+a_5a_2a_6a_1,\\
d_3&=a_0a_6a_5a_3+a_7a_1a_2a_4,\\
D&=d_1-2d_2+4d_3,\qquad \tau_3=4|D|.
\end{aligned}
\]

Take the absolute value only after the complex polynomial. At rank pattern (2,2,2), D≠0 identifies GHZ; exact D=0 identifies W. For generalized GHZ, τ₃=sin²2θ. For W cores the support makes every monomial vanish. Local unitaries and global phase preserve C and τ₃ magnitudes. An independent selected-state test uses the CKW relation τ₃=C²(q0|rest)−C²(q0q1)−C²(q0q2), not a duplicate polynomial implementation.

## Actual finite-precision decision policy

Source: [classification_policy.py](../../src/xpookynet_slocc/classification_policy.py), with ε=`np.finfo(np.float64).eps`≈2.220446049250313e−16.

| Quantity | Roundoff/zero allowance | Resolved-nonzero quality margin |
|---|---:|---:|
| Norm squared | abs(norm²−1) ≤ 1e−12 | Invalid outside allowance |
| Smallest Schmidt coefficient | 64ε | >1e−8 |
| Concurrence | 128ε | >1e−8 |
| Three-tangle | 512ε | >1e−10 |
| Invariant consistency | 4096ε | Not a class boundary |

The smaller allowances represent floating-point consistency; the larger margins deliberately avoid poorly resolved data. Rank one needs both a validated zero-cut certificate and a coefficient within its zero allowance. C above its margin accepts ENTANGLED after cross-check; separability needs certified zero-cut evidence and small C. Unresolved C rejects with `CONCURRENCE_UNRESOLVED`. An unresolved three-qubit rank rejects with `SCHMIDT_RANK_UNRESOLVED`. At rank (2,2,2), resolved τ₃ accepts GHZ; W needs certified zero hyperdeterminant plus τ₃ within its zero allowance. Otherwise `THREE_TANGLE_UNRESOLVED` is returned.

```mermaid
flowchart TD
  A[Finite normalized pure vector] --> B{2Q or 3Q}
  B -->|2Q| C[Concurrence and Schmidt cross-check]
  C --> D{Resolved nonzero or certified zero?}
  D -->|Yes| E[ENTANGLED or SEPARABLE]
  D -->|No| R[Reject ambiguous; no verified label]
  B -->|3Q| F[Three certified or resolved cut ranks]
  F --> G{Rank pattern}
  G -->|Product or biseparable| H[Check zero-tangle consistency]
  G -->|All rank two| I[Complex hyperdeterminant]
  I --> J{Resolved nonzero?}
  J -->|Yes| K[GHZ]
  J -->|No| L{Certified zero and consistent?}
  L -->|Yes| M[W]
  L -->|No| R
  F -->|Unresolved| R
```

Inputs must be NumPy arrays or Qiskit Statevectors of shape (4,) or (8,), finite and normalized. No silent normalization occurs. Invalid input/evidence or impossible invariants yields `REJECTED_INVALID`; insufficient resolution yields `REJECTED_AMBIGUOUS`. Only `ACCEPTED` carries `verified_slocc_class`. A `provisional_class` is diagnostic and cannot enter the clean label column. Every exact pure state has a physical class; our floating-point knowledge of it can be insufficient. See [certificates](classification_certificates.md) for the evidence boundary.
