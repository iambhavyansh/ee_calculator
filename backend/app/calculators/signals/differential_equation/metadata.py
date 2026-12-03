from backend.app.registry.calculator_registry import (
    CalculatorMetadata,
    CalculatorModeMetadata,
)

METADATA = CalculatorMetadata(
    id="signals.differential-equation",
    name="Differential Equation Solver",
    category="signals",
    category_label="Signals and Systems",
    description=(
        "Solve linear constant-coefficient ODEs (orders 1–6) and general 1st/2nd-order "
        "text ODEs symbolically with automatic numerical fallback or asynchronously via ODE solver."
    ),
    endpoint="/signals/differential-equation",
    execution="sync",
    mode_field="solution_type",
    modes=[
        CalculatorModeMetadata(id="symbolic", label="Symbolic (Sync)", execution="sync"),
        CalculatorModeMetadata(id="numerical", label="Numerical (Async)", execution="async"),
    ],
)
