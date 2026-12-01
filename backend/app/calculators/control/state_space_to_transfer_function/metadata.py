from backend.app.registry.calculator_registry import CalculatorMetadata

ss_to_tf_metadata = CalculatorMetadata(
    id="control.state-space-to-transfer-function",
    name="State Space to Transfer Function",
    category="control",
    category_label="Control Systems",
    description="Converts continuous or discrete SISO state-space models (A, B, C, D) to minimal transfer function form with hidden-mode detection.",
    endpoint="/control/state-space-to-transfer-function",
    execution="sync",
    mode_field=None,
    modes=[],
)

