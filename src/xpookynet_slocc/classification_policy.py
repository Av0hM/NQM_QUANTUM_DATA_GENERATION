"""Float64 error allowances are separate from dataset-quality margins."""
from dataclasses import asdict, dataclass
import math
import numpy as np

EPS = float(np.finfo(np.float64).eps)


@dataclass(frozen=True)
class ClassificationPolicy:
    normalization_tolerance: float = 1e-12
    schmidt_zero_tolerance: float = 64 * EPS
    schmidt_nonzero_margin: float = 1e-8
    concurrence_zero_tolerance: float = 128 * EPS
    concurrence_nonzero_margin: float = 1e-8
    tangle_zero_tolerance: float = 512 * EPS
    tangle_nonzero_margin: float = 1e-10
    consistency_tolerance: float = 4096 * EPS

    def __post_init__(self) -> None:
        for value in asdict(self).values():
            if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
                raise ValueError("Policy tolerances must be finite and positive")
        for prefix in ("schmidt", "concurrence", "tangle"):
            if getattr(self, prefix + "_zero_tolerance") >= getattr(self, prefix + "_nonzero_margin"):
                raise ValueError("Roundoff allowance must be below the quality margin")


DEFAULT_POLICY = ClassificationPolicy()
