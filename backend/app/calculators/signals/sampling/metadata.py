from backend.app.registry.calculator_registry import CalculatorMetadata

METADATA = CalculatorMetadata(
    id="signals.sampling",
    name="Sampling Calculator",
    category="signals",
    category_label="Signals and Systems",
    description=(
        "Compute Nyquist rate, minimum sampling frequency, Nyquist criteria checks "
        "against a supplied sampling rate, and sampled-vs-original comparison plot."
    ),
    endpoint="/signals/sampling",
    execution="sync",
    mode_field=None,
    modes=[],
)
