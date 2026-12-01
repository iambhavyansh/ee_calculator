from backend.app.calculators.control.state_space_to_transfer_function.logic import compute_ss_to_tf
from backend.app.calculators.control.state_space_to_transfer_function.metadata import ss_to_tf_metadata
from backend.app.calculators.control.state_space_to_transfer_function.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

# Automatically register State Space to Transfer Function calculator upon module import
registry.register(
    CalculatorEntry(
        metadata=ss_to_tf_metadata,
        router=router,
        logic_func=compute_ss_to_tf,
    )
)

__all__ = ["router", "ss_to_tf_metadata", "compute_ss_to_tf"]

