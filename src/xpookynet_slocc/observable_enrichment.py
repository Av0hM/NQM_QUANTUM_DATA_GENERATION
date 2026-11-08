"""Acceptance-aware diagnostic enrichment; no generation or storage side effects."""
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .observables import PauliReferenceResult, compute_pauli_expectations
from .slocc_classifier import ClassificationResult


@dataclass
class ObservableEnrichment:
    original_record: dict[str, Any]
    classification: ClassificationResult
    pauli_reference: PauliReferenceResult | None
    clean_dataset_eligible: bool
    processing_status: str

    def to_record(self) -> dict[str, Any]:
        return {"original_record": deepcopy(self.original_record),
                "classification": self.classification.to_record(),
                "pauli_reference": None if self.pauli_reference is None else self.pauli_reference.to_record(),
                "clean_dataset_eligible": self.clean_dataset_eligible,
                "processing_status": self.processing_status}


def enrich_sample_with_observables(generated_sample, classification_result: ClassificationResult,
                                   *, diagnostic_rejected: bool = False) -> ObservableEnrichment:
    """Use the classification already computed for this unchanged sample.

    Caller must supply the result for this state; Phase 3 results carry no
    authenticated state binding. Structural field checks do not authenticate
    an arbitrary externally supplied result. No reclassification is performed.
    """
    result = classification_result
    if not isinstance(result, ClassificationResult):
        raise TypeError("Expected ClassificationResult from this sample")
    allowed = {2: {"SEPARABLE", "ENTANGLED"},
               3: {"FULLY_SEPARABLE", "BISEPARABLE_Q0", "BISEPARABLE_Q1", "BISEPARABLE_Q2", "W", "GHZ"}}
    n = generated_sample.record["n_qubits"]
    accepted = result.validation_status == "ACCEPTED"
    if accepted:
        if result.n_qubits != n or result.verified_slocc_class not in allowed.get(n, ()) or result.rejection_reason is not None:
            raise ValueError("Inconsistent accepted classification")
    elif result.validation_status not in ("REJECTED_AMBIGUOUS", "REJECTED_INVALID") or result.verified_slocc_class is not None or result.rejection_reason is None:
        raise ValueError("Inconsistent rejected classification")
    reference = compute_pauli_expectations(generated_sample.statevector, n) if accepted or diagnostic_rejected else None
    eligible = accepted and reference is not None and reference.validation_status == "VALIDATED"
    status = "CLEAN_REFERENCE" if eligible else "REFERENCE_REJECTED" if accepted else "CLASSIFICATION_REJECTED"
    return ObservableEnrichment(deepcopy(generated_sample.record), deepcopy(result), reference, eligible, status)
