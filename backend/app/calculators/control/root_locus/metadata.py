from backend.app.registry.calculator_registry import CalculatorMetadata

root_locus_metadata = CalculatorMetadata(
    id="control.root-locus",
    name="Root Locus",
    category="control",
    category_label="Control Systems",
    description="Closed-loop root locus branches, asymptotes, breakaway/break-in points, and stability-boundary crossings for continuous and discrete SISO systems.",
    endpoint="/control/root-locus",
    execution="sync",
    mode_field=None,
    modes=[],
)

