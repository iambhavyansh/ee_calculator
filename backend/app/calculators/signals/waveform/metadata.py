from backend.app.registry.calculator_registry import CalculatorMetadata

METADATA = CalculatorMetadata(
    id="signals.waveform",
    name="EE Waveform Generator",
    category="signals",
    category_label="Signals and Systems",
    description=(
        "Generate periodic (sine, square, triangle, sawtooth), pulse/test "
        "(step, ramp, impulse, pulse train), half/full-wave rectified, and three-phase waveforms."
    ),
    endpoint="/signals/waveform",
    execution="sync",
    mode_field=None,
    modes=[],
)
