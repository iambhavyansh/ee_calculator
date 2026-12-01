from backend.app.registry.calculator_registry import CalculatorMetadata

time_domain_metadata = CalculatorMetadata(
    id="control.time-domain",
    name="Time-Domain Response",
    category="control",
    category_label="Control Systems",
    description="Step, impulse, ramp, periodic, and custom expression time-domain simulation with performance metrics for continuous and discrete SISO systems.",
    endpoint="/control/time-domain",
    execution="sync",
    mode_field=None,
    modes=[],
)

