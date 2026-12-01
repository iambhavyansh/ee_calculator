from backend.app.registry.calculator_registry import (
    CalculatorMetadata,
    CalculatorModeMetadata,
)

METADATA = CalculatorMetadata(
    id="signals.convolution",
    name="Convolution Response",
    category="signals",
    category_label="Signals and Systems",
    description=(
        "Compute continuous-time (numerical approximation) and discrete-time (exact) "
        "linear convolution y = x * h."
    ),
    endpoint="/signals/convolution",
    execution="sync",
    mode_field="mode",
    modes=[
        CalculatorModeMetadata(
            id="continuous",
            label="Continuous-Time",
            execution="async",
        ),
        CalculatorModeMetadata(
            id="discrete",
            label="Discrete-Time",
            execution="sync",
        ),
    ],
)

