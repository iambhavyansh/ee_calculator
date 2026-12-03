from backend.app.calculators.signals.waveform.logic import compute_waveform
from backend.app.calculators.signals.waveform.metadata import METADATA
from backend.app.calculators.signals.waveform.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_waveform,
    )
)

__all__ = ["router", "METADATA", "compute_waveform"]
