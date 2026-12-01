from backend.app.calculators.control.root_locus.logic import compute_root_locus
from backend.app.calculators.control.root_locus.metadata import root_locus_metadata
from backend.app.calculators.control.root_locus.router import router
from backend.app.registry.calculator_registry import CalculatorEntry, registry

# Automatically register Root Locus calculator upon module import
registry.register(
    CalculatorEntry(
        metadata=root_locus_metadata,
        router=router,
        logic_func=compute_root_locus,
    )
)

__all__ = ["router", "root_locus_metadata", "compute_root_locus"]

