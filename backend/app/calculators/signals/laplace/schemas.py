import math
from typing import Annotated, List, Literal, Optional, Tuple, Union
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.expressions import (
    ExpressionLimitError,
    ExpressionValidationError,
    parse_time_expression,
    parse_transform_expression,
)
from backend.app.core.schemas import ComplexNumber, ResponseEnvelope


class SymbolicExpression(BaseModel):
    text: str
    latex: str

MAX_EXPRESSION_LENGTH = 500
MAX_POLY_COEFFS = 20
MIN_PLOT_POINTS = 50
MAX_PLOT_POINTS = 2000
MAX_PARAM = 10000.0


def _raise_limit(loc: Tuple[Union[str, int], ...], message: str) -> None:
    raise ValidationError.from_exception_data(
        "LimitExceeded",
        [
            InitErrorDetails(
                type=PydanticCustomError("limit_exceeded", "{msg}", {"msg": message}),
                loc=loc,
                input=None,
            )
        ],
    )


def _raise_validation(loc: Tuple[Union[str, int], ...], message: str) -> None:
    raise ValidationError.from_exception_data(
        "ValidationError",
        [
            InitErrorDetails(
                type=PydanticCustomError("value_error", "{msg}", {"msg": message}),
                loc=loc,
                input=None,
            )
        ],
    )


class ForwardLaplaceInput(BaseModel):
    kind: Literal["expression", "preset"]
    expression: Optional[str] = None
    preset: Optional[
        Literal[
            "impulse",
            "step",
            "ramp",
            "exp_decay",
            "damped_sine",
            "damped_cosine",
            "shifted_step",
        ]
    ] = None
    amplitude: float = 1.0
    decay: float = 1.0
    omega: float = 2.0
    shift: float = 0.0

    @model_validator(mode="after")
    def validate_forward(self) -> "ForwardLaplaceInput":
        for name in ("amplitude", "decay", "omega", "shift"):
            val = getattr(self, name)
            if not math.isfinite(val):
                _raise_validation((name,), f"{name} must be finite.")
            if abs(val) > MAX_PARAM:
                _raise_limit((name,), f"{name} magnitude must not exceed {MAX_PARAM}.")

        if self.shift < 0:
            _raise_validation(("shift",), "Unilateral Laplace time shift must be >= 0.")

        if self.kind == "expression":
            if not self.expression or not self.expression.strip():
                _raise_validation(("expression",), "expression is required when kind is 'expression'.")
            try:
                parse_time_expression(self.expression.strip(), max_length=MAX_EXPRESSION_LENGTH)
            except ExpressionLimitError as exc:
                _raise_limit(("expression",), str(exc))
            except ExpressionValidationError as exc:
                _raise_validation(("expression",), str(exc))
        else:
            if self.preset is None:
                _raise_validation(("preset",), "preset is required when kind is 'preset'.")
            if self.preset in ("damped_sine", "damped_cosine") and self.omega <= 0:
                _raise_validation(("omega",), "omega must be strictly positive.")
        return self


class ForwardLaplaceRequest(BaseModel):
    operation: Literal["forward"] = "forward"
    input: ForwardLaplaceInput
    t_start: float = 0.0
    t_end: float = 6.0
    num_points: int = 400

    @model_validator(mode="after")
    def validate_window(self) -> "ForwardLaplaceRequest":
        return _validate_plot_window(self)


class InverseLaplaceInput(BaseModel):
    kind: Literal["expression", "rational"]
    expression: Optional[str] = None
    numerator: Optional[List[float]] = None
    denominator: Optional[List[float]] = None
    delay: float = 0.0

    @model_validator(mode="after")
    def validate_inverse(self) -> "InverseLaplaceInput":
        if not math.isfinite(self.delay) or self.delay < 0:
            _raise_validation(("delay",), "Delay tau must be finite and >= 0.")
        if self.delay > MAX_PARAM:
            _raise_limit(("delay",), f"Delay tau must not exceed {MAX_PARAM}.")

        if self.kind == "expression":
            if not self.expression or not self.expression.strip():
                _raise_validation(("expression",), "expression is required when kind is 'expression'.")
            try:
                parse_transform_expression(
                    self.expression.strip(),
                    var_name="s",
                    max_length=MAX_EXPRESSION_LENGTH,
                )
            except ExpressionLimitError as exc:
                _raise_limit(("expression",), str(exc))
            except ExpressionValidationError as exc:
                _raise_validation(("expression",), str(exc))
        else:
            if not self.numerator or not self.denominator:
                _raise_validation(("numerator",), "numerator and denominator are required for rational input.")
            if len(self.numerator) > MAX_POLY_COEFFS:
                _raise_limit(("numerator",), f"numerator must have at most {MAX_POLY_COEFFS} coefficients.")
            if len(self.denominator) > MAX_POLY_COEFFS:
                _raise_limit(("denominator",), f"denominator must have at most {MAX_POLY_COEFFS} coefficients.")
            for idx, c in enumerate(self.numerator):
                if not math.isfinite(c):
                    _raise_validation(("numerator", idx), "numerator coefficients must be finite.")
            for idx, c in enumerate(self.denominator):
                if not math.isfinite(c):
                    _raise_validation(("denominator", idx), "denominator coefficients must be finite.")
            if all(abs(c) < 1e-15 for c in self.denominator):
                _raise_validation(("denominator",), "denominator polynomial cannot be identically zero.")
        return self


class InverseLaplaceRequest(BaseModel):
    operation: Literal["inverse"] = "inverse"
    input: InverseLaplaceInput
    t_start: float = 0.0
    t_end: float = 6.0
    num_points: int = 400

    @model_validator(mode="after")
    def validate_window(self) -> "InverseLaplaceRequest":
        return _validate_plot_window(self)


def _validate_plot_window(req: Union[ForwardLaplaceRequest, InverseLaplaceRequest]):
    if not math.isfinite(req.t_start) or not math.isfinite(req.t_end):
        _raise_validation(("t_start",), "t_start and t_end must be finite.")
    if req.t_start < -100.0:
        _raise_limit(("t_start",), "t_start must be >= -100.")
    if req.t_end > 1000.0:
        _raise_limit(("t_end",), "t_end must be <= 1000.")
    if req.t_end <= req.t_start:
        _raise_validation(("t_end",), "t_end must be strictly greater than t_start.")
    if req.num_points < MIN_PLOT_POINTS or req.num_points > MAX_PLOT_POINTS:
        _raise_limit(
            ("num_points",),
            f"num_points must be between {MIN_PLOT_POINTS} and {MAX_PLOT_POINTS}.",
        )
    return req


LaplaceRequest = Annotated[
    Union[ForwardLaplaceRequest, InverseLaplaceRequest],
    Field(discriminator="operation"),
]


class LaplaceRocInfo(BaseModel):
    condition: str
    latex: str
    sigma_min: Optional[float] = None


class LaplaceResults(BaseModel):
    operation: Literal["forward", "inverse"]
    input_expression: SymbolicExpression
    output_expression: Optional[SymbolicExpression] = None
    partial_fraction_latex: Optional[str] = None
    roc: Optional[LaplaceRocInfo] = None
    poles: List[ComplexNumber]
    zeros: List[ComplexNumber]
    initial_value: Optional[float] = None
    final_value: Optional[float] = None


class LaplaceResponse(ResponseEnvelope[LaplaceResults]):
    pass
