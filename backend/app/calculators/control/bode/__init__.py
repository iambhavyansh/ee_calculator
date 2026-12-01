from backend.app.calculators.control.bode.logic import compute_bode
from backend.app.calculators.control.bode.metadata import bode_metadata
from backend.app.calculators.control.bode.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

# Automatically register Bode calculator upon module import
registry.register(
    CalculatorEntry(
        metadata=bode_metadata,
        router=router,
        logic_func=compute_bode,
    )
)

__all__ = ["router", "bode_metadata", "compute_bode"]

