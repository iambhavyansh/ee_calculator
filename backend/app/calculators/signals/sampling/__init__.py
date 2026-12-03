from backend.app.calculators.signals.sampling.logic import compute_sampling
from backend.app.calculators.signals.sampling.metadata import METADATA
from backend.app.calculators.signals.sampling.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_sampling,
    )
)

__all__ = ["router", "METADATA", "compute_sampling"]
