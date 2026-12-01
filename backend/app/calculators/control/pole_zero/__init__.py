from backend.app.calculators.control.pole_zero.logic import compute_pole_zero
from backend.app.calculators.control.pole_zero.metadata import pole_zero_metadata
from backend.app.calculators.control.pole_zero.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

# Automatically register Pole-Zero Plot calculator upon module import
registry.register(
    CalculatorEntry(
        metadata=pole_zero_metadata,
        router=router,
        logic_func=compute_pole_zero,
    )
)

__all__ = ["router", "pole_zero_metadata", "compute_pole_zero"]

