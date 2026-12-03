from backend.app.registry.calculator_registry import (
    CalculatorMetadata,
    CalculatorModeMetadata,
)

METADATA = CalculatorMetadata(
    id="signals.z-transform",
    name="Z-Transform",
    category="signals",
    category_label="Signals and Systems",
    description=(
        "Compute unilateral forward and inverse Z-transforms with ROC, partial fractions, "
        "pole-zero stability on the unit circle, initial/final value checks, and stem plot."
    ),
    endpoint="/signals/z-transform",
    execution="sync",
    mode_field="operation",
    modes=[
        CalculatorModeMetadata(id="forward", label="Forward Z{x[n]}", execution="sync"),
        CalculatorModeMetadata(id="inverse", label="Inverse Z⁻¹{X(z)}", execution="sync"),
    ],
)
