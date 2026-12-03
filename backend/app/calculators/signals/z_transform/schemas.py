import math
from typing import Annotated, List, Literal, Optional, Tuple, Union
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.expressions import (
    ExpressionLimitError,
    ExpressionValidationError,
    parse_discrete_expression,
    parse_transform_expression,
)
from backend.app.core.schemas import ComplexNumber, ResponseEnvelope

MAX_EXPRESSION_LENGTH = 500
MAX_SEQUENCE_LEN = 200
MAX_POLY_COEFFS = 20
MIN_N_END = 5
MAX_N_END = 200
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


class SymbolicExpression(BaseModel):
    text: str
    latex: str


class ForwardZInput(BaseModel):
    kind: Literal["expression", "preset", "sequence"]
    expression: Optional[str] = None
    preset: Optional[
        Literal[
            "impulse",
            "step",
            "ramp",
            "exponential",
            "damped_sine",
            "damped_cosine",
            "shifted_step",
        ]
    ] = None
    amplitude: float = 1.0
    base: float = 0.5
    omega: float = math.pi / 3.0
    shift: int = 0
    values: Optional[List[float]] = None
    start_index: int = 0

    @model_validator(mode="after")
    def validate_forward(self) -> "ForwardZInput":
        for name in ("amplitude", "base", "omega"):
            val = getattr(self, name)
            if not math.isfinite(val):
                _raise_validation((name,), f"{name} must be finite.")
            if abs(val) > MAX_PARAM:
                _raise_limit((name,), f"{name} magnitude must not exceed {MAX_PARAM}.")

        if abs(self.shift) > MAX_PARAM:
            _raise_limit(("shift",), f"shift magnitude must not exceed {MAX_PARAM}.")
        if self.shift < 0:
            _raise_validation(("shift",), "Unilateral discrete shift n₀ must be >= 0.")

        if self.kind == "expression":
            if not self.expression or not self.expression.strip():
                _raise_validation(("expression",), "expression is required when kind is 'expression'.")
            try:
                parse_discrete_expression(
                    self.expression.strip(),
                    allow_k=False,
                    max_length=MAX_EXPRESSION_LENGTH,
                )
            except ExpressionLimitError as exc:
                _raise_limit(("expression",), str(exc))
            except ExpressionValidationError as exc:
                _raise_validation(("expression",), str(exc))
        elif self.kind == "preset":
            if self.preset is None:
                _raise_validation(("preset",), "preset is required when kind is 'preset'.")
            if self.preset in ("damped_sine", "damped_cosine") and abs(self.omega) < 1e-15:
                _raise_validation(("omega",), "omega must be non-zero.")
        else:
            if not self.values or len(self.values) == 0:
                _raise_validation(("values",), "values must contain at least 1 sample.")
            if len(self.values) > MAX_SEQUENCE_LEN:
                _raise_limit(("values",), f"Sequence length must not exceed {MAX_SEQUENCE_LEN} samples.")
            for idx, v in enumerate(self.values):
                if not math.isfinite(v):
                    _raise_validation(("values", idx), "Sequence values must be finite numbers.")
            if abs(self.start_index) > MAX_PARAM:
                _raise_limit(("start_index",), f"start_index magnitude must not exceed {int(MAX_PARAM)}.")
        return self


class ForwardZRequest(BaseModel):
    operation: Literal["forward"] = "forward"
    input: ForwardZInput
    n_end: int = 20

    @model_validator(mode="after")
    def validate_horizon(self) -> "ForwardZRequest":
        if self.n_end < MIN_N_END or self.n_end > MAX_N_END:
            _raise_limit(("n_end",), f"n_end must be between {MIN_N_END} and {MAX_N_END}.")
        return self


class InverseZInput(BaseModel):
    kind: Literal["expression", "rational"]
    expression: Optional[str] = None
    numerator: Optional[List[float]] = None
    denominator: Optional[List[float]] = None
    convention: Literal["z_inv", "z"] = "z_inv"

    @model_validator(mode="after")
    def validate_inverse(self) -> "InverseZInput":
        if self.kind == "expression":
            if not self.expression or not self.expression.strip():
                _raise_validation(("expression",), "expression is required when kind is 'expression'.")
            try:
                parse_transform_expression(
                    self.expression.strip(),
                    var_name="z",
                    max_length=MAX_EXPRESSION_LENGTH,
                )
            except ExpressionLimitError as exc:
                _raise_limit(("expression",), str(exc))
            except ExpressionValidationError as exc:
                _raise_validation(("expression",), str(exc))
        else:
            if not self.numerator or not self.denominator:
                _raise_validation(("numerator",), "numerator and denominator are required.")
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
            if self.convention == "z_inv" and abs(self.denominator[0]) < 1e-15:
                _raise_validation(
                    ("denominator", 0),
                    "Leading constant term a_0 in z⁻¹ convention must be non-zero.",
                )
        return self


class InverseZRequest(BaseModel):
    operation: Literal["inverse"] = "inverse"
    input: InverseZInput
    n_end: int = 25

    @model_validator(mode="after")
    def validate_horizon(self) -> "InverseZRequest":
        if self.n_end < MIN_N_END or self.n_end > MAX_N_END:
            _raise_limit(("n_end",), f"n_end must be between {MIN_N_END} and {MAX_N_END}.")
        return self


ZTransformRequest = Annotated[
    Union[ForwardZRequest, InverseZRequest],
    Field(discriminator="operation"),
]


class ZRocInfo(BaseModel):
    condition: str
    latex: str
    radius_min: Optional[float] = None


class ZTransformResults(BaseModel):
    operation: Literal["forward", "inverse"]
    input_expression: SymbolicExpression
    output_expression: Optional[SymbolicExpression] = None
    partial_fraction_latex: Optional[str] = None
    roc: Optional[ZRocInfo] = None
    poles: List[ComplexNumber]
    zeros: List[ComplexNumber]
    is_bibo_stable: Optional[bool] = None
    initial_value: Optional[float] = None
    final_value: Optional[float] = None


class ZTransformResponse(ResponseEnvelope[ZTransformResults]):
    pass
