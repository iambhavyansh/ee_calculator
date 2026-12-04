from backend.app.calculators.circuits.thevenin.logic import compute_thevenin
from backend.app.calculators.circuits.thevenin.metadata import METADATA
from backend.app.calculators.circuits.thevenin.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_thevenin,
    )
)

__all__ = ["router", "METADATA", "compute_thevenin"]
