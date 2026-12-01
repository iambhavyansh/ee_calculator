from backend.app.calculators.signals.convolution.logic import compute_convolution
from backend.app.calculators.signals.convolution.metadata import METADATA
from backend.app.calculators.signals.convolution.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_convolution,
    )
)

__all__ = ["router", "METADATA", "compute_convolution"]

