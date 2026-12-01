from backend.app.registry.calculator_registry import CalculatorMetadata

pole_zero_metadata = CalculatorMetadata(
    id="control.pole-zero",
    name="Pole-Zero Plot",
    category="control",
    category_label="Control Systems",
    description="Pole-zero map in the s-plane or z-plane with stability classification, damping ratios, and natural frequencies.",
    endpoint="/control/pole-zero",
    execution="sync",
    mode_field=None,
    modes=[],
)

