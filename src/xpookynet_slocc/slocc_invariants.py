"""Pure-state invariants; callers validate shape, finiteness and norm first.

Array axis 0 is q(n-1). The q cut moves axis n-1-q to the front;
remaining columns retain descending physical-qubit order.
"""
import numpy as np
from numpy.typing import NDArray


def coefficient_matrix(a: NDArray[np.complex128], q: int) -> NDArray[np.complex128]:
    if a.shape not in ((4,), (8,)):
        raise ValueError("Expected four or eight amplitudes")
    n = 2 if a.size == 4 else 3
    if isinstance(q, bool) or not isinstance(q, (int, np.integer)) or not 0 <= q < n:
        raise ValueError("Invalid cut qubit")
    return np.moveaxis(a.reshape((2,) * n), n - 1 - q, 0).reshape(2, -1)


def schmidt_singular_values(a: NDArray[np.complex128]) -> list[list[float]]:
    return [np.linalg.svd(coefficient_matrix(a, q), compute_uv=False).tolist()
            for q in range(1 if a.size == 4 else 3)]


def concurrence(a: NDArray[np.complex128]) -> float:
    return float(2 * abs(a[0]*a[3] - a[1]*a[2]))


def hyperdeterminant(a):
    """Cayley polynomial; also supports exact Gaussian-rational operands."""
    d1 = a[0]**2*a[7]**2 + a[1]**2*a[6]**2 + a[2]**2*a[5]**2 + a[3]**2*a[4]**2
    d2 = a[0]*a[7]*(a[3]*a[4]+a[5]*a[2]+a[6]*a[1]) + a[3]*a[4]*(a[5]*a[2]+a[6]*a[1]) + a[5]*a[2]*a[6]*a[1]
    d3 = a[0]*a[6]*a[5]*a[3] + a[7]*a[1]*a[2]*a[4]
    return d1 - 2*d2 + 4*d3


def three_tangle(a: NDArray[np.complex128]) -> float:
    return float(4 * abs(hyperdeterminant(a)))
