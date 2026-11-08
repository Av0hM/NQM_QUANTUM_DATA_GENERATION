"""XpookyNet ideal pure-state generator; scientific contracts remain versioned separately."""
__version__ = "1.0.0rc1"
from .gates import ALLOWED_GATES, Gate, circuit_from_gates, operation_log
from .initial_states import PAULI_LABELS, pauli_eigenstate, preparation_gates, prepare_pauli_product

__all__ = ["ALLOWED_GATES", "Gate", "circuit_from_gates", "operation_log",
           "PAULI_LABELS", "pauli_eigenstate", "preparation_gates", "prepare_pauli_product"]
