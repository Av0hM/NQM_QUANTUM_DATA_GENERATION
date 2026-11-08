"""Conservative pure 2Q/3Q SLOCC classification, independent of topology labels."""
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from typing import Any
import numpy as np
from qiskit.quantum_info import Statevector

from .classification_policy import ClassificationPolicy, DEFAULT_POLICY
from .classification_certificates import CircuitCertificate, validate_certificate
from .gates import Gate
from .slocc_invariants import concurrence, schmidt_singular_values, three_tangle


@dataclass
class ClassificationResult:
    n_qubits: int | None = None
    validation_status: str = "REJECTED_INVALID"
    verified_slocc_class: str | None = None
    provisional_class: str | None = None
    concurrence: float | None = None
    schmidt_singular_values: list[list[float]] = field(default_factory=list)
    schmidt_rank_decisions: list[int | None] = field(default_factory=list)
    three_tangle: float | None = None
    numerical_margins: dict[str, Any] = field(default_factory=dict)
    certificate: dict[str, Any] = field(default_factory=lambda: {"type": None, "status": "NOT_PROVIDED"})
    rejection_reason: str | None = None
    diagnostics: dict[str, Any] = field(default_factory=dict)
    policy: dict[str, float] = field(default_factory=dict)
    classifier_version: str = "pure_slocc_v1"

    def to_record(self) -> dict[str, Any]:
        return asdict(self)


def classify_pure_state(statevector, policy: ClassificationPolicy = DEFAULT_POLICY,
                        certificate=None) -> ClassificationResult:
    result = ClassificationResult(policy=asdict(policy))

    def reject(reason, invalid=False):
        result.validation_status = "REJECTED_INVALID" if invalid else "REJECTED_AMBIGUOUS"
        result.rejection_reason = reason
        return result

    def accept(label):
        result.validation_status = "ACCEPTED"
        result.verified_slocc_class = label
        result.provisional_class = None
        return result

    if not isinstance(statevector, (np.ndarray, Statevector)):
        return reject("INVALID_INPUT_TYPE", True)
    raw = statevector.data if isinstance(statevector, Statevector) else statevector
    if raw.shape not in ((4,), (8,)):
        return reject("INVALID_DIMENSION", True)
    if raw.dtype.kind not in "fciub":
        return reject("INVALID_AMPLITUDE_TYPE", True)
    a = np.asarray(raw, dtype=np.complex128)
    result.n_qubits = 2 if a.size == 4 else 3
    if not np.isfinite(a).all():
        return reject("NONFINITE_AMPLITUDE", True)
    with np.errstate(over="ignore", invalid="ignore"):
        norm = float(np.vdot(a, a).real)
    if not np.isfinite(norm) or norm == 0:
        return reject("INVALID_NORM", True)
    result.diagnostics.update(norm_squared=norm, normalization_action="NONE")
    result.numerical_margins["normalization_remaining"] = policy.normalization_tolerance - abs(norm-1)
    if abs(norm-1) > policy.normalization_tolerance:
        return reject("INVALID_NORM", True)
    zero_cuts = [False] * result.n_qubits
    zero_tangle = False
    if certificate is not None:
        try:
            result.certificate, zero_cuts, zero_tangle = validate_certificate(certificate, a, policy)
        except (ValueError, TypeError, OverflowError, AttributeError) as exc:
            result.certificate = {"type": type(certificate).__name__, "status": "INVALID", "detail": str(exc)}
            return reject("INVALID_CERTIFICATE", True)
    try:
        singular = schmidt_singular_values(a)
    except np.linalg.LinAlgError:
        return reject("INCONSISTENT_INVARIANTS", True)
    result.schmidt_singular_values = singular
    result.numerical_margins["schmidt"] = [
        {"zero_remaining": policy.schmidt_zero_tolerance - s[1],
         "nonzero_excess": s[1] - policy.schmidt_nonzero_margin} for s in singular]
    ranks = [1 if zero_cuts[q] and s[1] <= policy.schmidt_zero_tolerance else
             2 if s[1] > policy.schmidt_nonzero_margin else None for q, s in enumerate(singular)]
    result.schmidt_rank_decisions = ranks
    if any(abs(sum(x*x for x in s) - norm) > policy.consistency_tolerance for s in singular):
        return reject("INCONSISTENT_INVARIANTS", True)
    if any(zero_cuts[q] and s[1] > policy.schmidt_zero_tolerance for q, s in enumerate(singular)):
        return reject("INCONSISTENT_INVARIANTS", True)
    if result.n_qubits == 2:
        c = concurrence(a)
        result.concurrence = c
        cross = float(2 * np.prod(singular[0]))
        result.diagnostics["schmidt_concurrence"] = cross
        result.diagnostics["concurrence_crosscheck_residual"] = abs(c-cross)
        result.numerical_margins["concurrence"] = {
            "zero_remaining": policy.concurrence_zero_tolerance - c,
            "nonzero_excess": c - policy.concurrence_nonzero_margin}
        if c > 1 + policy.consistency_tolerance or abs(c-cross) > policy.consistency_tolerance:
            return reject("INCONSISTENT_INVARIANTS", True)
        if c > policy.concurrence_nonzero_margin:
            result.schmidt_rank_decisions = [2]
            return accept("ENTANGLED")
        if zero_cuts[0] and c <= policy.concurrence_zero_tolerance and ranks == [1]:
            return accept("SEPARABLE")
        result.provisional_class = "SEPARABLE" if c <= policy.concurrence_zero_tolerance else "ENTANGLED"
        return reject("CONCURRENCE_UNRESOLVED")
    tau = three_tangle(a)
    result.three_tangle = tau
    result.numerical_margins["three_tangle"] = {
        "zero_remaining": policy.tangle_zero_tolerance - tau,
        "nonzero_excess": tau - policy.tangle_nonzero_margin}
    if tau > 1 + policy.consistency_tolerance or (zero_tangle and tau > policy.tangle_zero_tolerance):
        return reject("INCONSISTENT_INVARIANTS", True)
    labels = {(1, 1, 1): "FULLY_SEPARABLE", (1, 2, 2): "BISEPARABLE_Q0",
              (2, 1, 2): "BISEPARABLE_Q1", (2, 2, 1): "BISEPARABLE_Q2"}
    tentative = tuple(1 if s[1] <= policy.schmidt_zero_tolerance else 2 for s in singular)
    if None in ranks:
        result.provisional_class = labels.get(tentative)
        return reject("SCHMIDT_RANK_UNRESOLVED")
    pattern = tuple(ranks)
    if pattern in labels:
        if tau > policy.tangle_zero_tolerance:
            return reject("INCONSISTENT_INVARIANTS", True)
        return accept(labels[pattern])
    if pattern != (2, 2, 2):
        return reject("INCONSISTENT_INVARIANTS", True)
    if tau > policy.tangle_nonzero_margin:
        return accept("GHZ")
    if zero_tangle and tau <= policy.tangle_zero_tolerance:
        return accept("W")
    result.provisional_class = "W" if tau <= policy.tangle_zero_tolerance else "GHZ"
    return reject("THREE_TANGLE_UNRESOLVED")


def classify_generated_sample(sample, policy=DEFAULT_POLICY, *, enrich=False):
    """Replay the actual circuit, never infer class from its topology metadata.

    Derives only no-crossing-cut certificates. Does not prove W or special-angle
    cancellations. Optional enriched record is a deep copy; original is untouched.
    """
    try:
        operations = []
        for instruction in sample.circuit.data:
            indices = [sample.circuit.find_bit(q).index for q in instruction.qubits]
            if len(indices) not in (1, 2) or len(instruction.operation.params) != 1:
                raise ValueError("Unsupported instruction in generated circuit")
            operations.append(Gate(instruction.operation.name.upper(), float(instruction.operation.params[0]),
                                   indices[-1], sample.circuit.num_qubits,
                                   indices[0] if len(indices) == 2 else None))
        certificate = CircuitCertificate(sample.circuit.num_qubits, tuple(operations),
                                         origin="audited sample circuit; " + sample.record["sample_id"],
                                         global_phase=float(sample.circuit.global_phase))
        result = classify_pure_state(sample.statevector, policy, certificate)
    except (ValueError, TypeError, KeyError) as exc:
        result = ClassificationResult(rejection_reason="INVALID_CERTIFICATE", policy=asdict(policy),
                                      certificate={"status": "INVALID", "detail": str(exc)})
    if enrich:
        record = deepcopy(sample.record)
        record["classification"] = result.to_record()
        return result, record
    return result
