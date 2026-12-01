from backend.app.calculators.signals.laplace.logic import compute_laplace
from backend.app.calculators.signals.laplace.metadata import METADATA
from backend.app.calculators.signals.laplace.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_laplace,
    )
)

__all__ = ["router", "METADATA", "compute_laplace"]

