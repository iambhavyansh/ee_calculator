import math
from typing import List, Literal, Optional
from pydantic import BaseModel, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.control_engine import StateSpaceInput, SystemInput, TransferFunctionInput
from backend.app.core.schemas import ComplexNumber, ResponseEnvelope

MAX_SS_ORDER = 15


class StateSpaceToTfRequest(BaseModel):
    """Request payload for State Space to Transfer Function conversion."""
    system: SystemInput

    @model_validator(mode="after")
    def validate_ss_only_and_limits(self) -> "StateSpaceToTfRequest":
        errors: List[InitErrorDetails] = []

        if isinstance(self.system, TransferFunctionInput):
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("system", "type"),
                    input=self.system.type,
                    ctx={
                        "error": ValueError(
                            "State Space to Transfer Function requires a state-space model (type='ss')."
                        )
                    },
                )
            )
        elif isinstance(self.system, StateSpaceInput):
            n = len(self.system.A)
            if n > MAX_SS_ORDER:
                errors.append(
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "limit_exceeded",
                            f"State-space order cannot exceed {MAX_SS_ORDER} states.",
                        ),
                        loc=("system", "A"),
                        input=self.system.A,
                    )
                )
            for name, mat in (("A", self.system.A), ("B", self.system.B), ("C", self.system.C), ("D", self.system.D)):
                if any(not math.isfinite(v) for row in mat for v in row):
                    errors.append(
                        InitErrorDetails(
                            type="value_error",
                            loc=("system", name),
                            input=mat,
                            ctx={"error": ValueError(f"Matrix {name} entries must be finite numbers.")},
                        )
                    )

        if errors:
            raise ValidationError.from_exception_data(self.__class__.__name__, errors)
        return self


class SymbolicExpression(BaseModel):
    """Shared symbolic expression object with text and LaTeX forms (Contract §3.2)."""
    text: str
    latex: str


class StateSpaceToTfResults(BaseModel):
    """Converted minimal transfer function, expression, poles, zeros, and hidden modes."""
    domain: Literal["continuous", "discrete"]
    dt: Optional[float] = None
    state_order: int
    tf_order: int
    numerator: List[float]
    denominator: List[float]
    expression: SymbolicExpression
    poles: List[ComplexNumber]
    zeros: List[ComplexNumber]
    hidden_modes: List[ComplexNumber]
    dc_gain: Optional[float] = None


StateSpaceToTfResponse = ResponseEnvelope[StateSpaceToTfResults]

