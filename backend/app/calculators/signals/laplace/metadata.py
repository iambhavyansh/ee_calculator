from backend.app.registry.calculator_registry import (
    CalculatorMetadata,
    CalculatorModeMetadata,
)

METADATA = CalculatorMetadata(
    id="signals.laplace",
    name="Laplace Transform",
    category="signals",
    category_label="Signals and Systems",
    description=(
        "Compute unilateral forward and inverse Laplace transforms with ROC, "
        "partial fractions, poles/zeros, initial/final value checks, and time-domain plot."
    ),
    endpoint="/signals/laplace",
    execution="sync",
    mode_field="operation",
    modes=[
        CalculatorModeMetadata(id="forward", label="Forward L{x(t)}", execution="sync"),
        CalculatorModeMetadata(id="inverse", label="Inverse L⁻¹{X(s)}", execution="sync"),
    ],
)

