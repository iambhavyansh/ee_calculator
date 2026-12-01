from backend.app.registry.calculator_registry import CalculatorMetadata

routh_hurwitz_metadata = CalculatorMetadata(
    id="control.routh-hurwitz",
    name="Routh-Hurwitz Stability",
    category="control",
    category_label="Control Systems",
    description="Routh array, first-column sign changes, RHP/jω root counts, and special-case handling for continuous-time SISO systems.",
    endpoint="/control/routh-hurwitz",
    execution="sync",
    mode_field=None,
    modes=[],
)

