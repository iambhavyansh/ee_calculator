from backend.app.calculators.signals.z_transform.logic import compute_z_transform
from backend.app.calculators.signals.z_transform.metadata import METADATA
from backend.app.calculators.signals.z_transform.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

registry.register(
    CalculatorEntry(
        metadata=METADATA,
        router=router,
        logic_func=compute_z_transform,
    )
)

__all__ = ["router", "METADATA", "compute_z_transform"]
