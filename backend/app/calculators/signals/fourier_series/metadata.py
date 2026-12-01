from backend.app.registry.calculator_registry import CalculatorMetadata

METADATA = CalculatorMetadata(
    id="signals.fourier-series",
    name="Fourier Series Calculator",
    category="signals",
    category_label="Signals and Systems",
    description=(
        "Compute trigonometric Fourier series coefficients (a0, an, bn), harmonic spectrum, "
        "Parseval power check, and N-harmonic reconstruction for periodic signals."
    ),
    endpoint="/signals/fourier-series",
    execution="sync",
    mode_field=None,
    modes=[],
)

