from backend.app.calculators.signals.fourier_series.logic import compute_fourier_series
from backend.app.calculators.signals.fourier_series.metadata import METADATA
from backend.app.calculators.signals.fourier_series.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_fourier_series,
    )
)

__all__ = ["router", "METADATA", "compute_fourier_series"]

