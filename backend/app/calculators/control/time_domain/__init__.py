from backend.app.calculators.control.time_domain.logic import compute_time_domain
from backend.app.calculators.control.time_domain.metadata import time_domain_metadata
from backend.app.calculators.control.time_domain.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

# Automatically register Time-Domain Response calculator upon module import
registry.register(
    CalculatorEntry(
        metadata=time_domain_metadata,
        router=router,
        logic_func=compute_time_domain,
    )
)

__all__ = ["router", "time_domain_metadata", "compute_time_domain"]

