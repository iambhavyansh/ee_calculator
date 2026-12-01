from backend.app.calculators.control.routh_hurwitz.logic import compute_routh_hurwitz
from backend.app.calculators.control.routh_hurwitz.metadata import routh_hurwitz_metadata
from backend.app.calculators.control.routh_hurwitz.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

# Automatically register Routh-Hurwitz Stability calculator upon module import
registry.register(
    CalculatorEntry(
        metadata=routh_hurwitz_metadata,
        router=router,
        logic_func=compute_routh_hurwitz,
    )
)

__all__ = ["router", "routh_hurwitz_metadata", "compute_routh_hurwitz"]

