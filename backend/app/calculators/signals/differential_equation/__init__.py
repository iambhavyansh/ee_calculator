from backend.app.calculators.signals.differential_equation.logic import compute_differential_equation
from backend.app.calculators.signals.differential_equation.metadata import METADATA
from backend.app.calculators.signals.differential_equation.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_differential_equation,
    )
)

__all__ = ["router", "METADATA", "compute_differential_equation"]
