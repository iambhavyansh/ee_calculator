from backend.app.registry.calculator_registry import CalculatorMetadata

METADATA = CalculatorMetadata(
    id="circuits.thevenin",
    name="Thevenin Equivalent Calculator",
    category="circuits",
    category_label="Circuits",
    description=(
        "Compute the Thevenin equivalent voltage, equivalent impedance, Norton current, "
        "maximum power transfer conditions, and optional load operating point for DC and AC circuits."
    ),
    endpoint="/circuits/thevenin",
    execution="sync",
    mode_field=None,
    modes=[],
)
