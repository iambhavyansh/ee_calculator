from backend.app.registry.calculator_registry import CalculatorMetadata

bode_metadata = CalculatorMetadata(
    id="control.bode",
    name="Bode Plot",
    category="control",
    category_label="Control Systems",
    description="Magnitude (dB) and phase (degrees) frequency response with gain/phase stability margins for SISO systems.",
    endpoint="/control/bode",
    execution="sync",
    mode_field=None,
    modes=[],
)

