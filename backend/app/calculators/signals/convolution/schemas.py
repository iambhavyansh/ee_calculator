import math
from typing import Annotated, Any, List, Literal, Optional, Tuple, Union
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.expressions import (
    ExpressionLimitError,
    ExpressionValidationError,
    parse_discrete_expression,
    parse_time_expression,
)
from backend.app.core.schemas import ResponseEnvelope

MAX_EXPRESSION_LENGTH = 500
MAX_CONTINUOUS_SPAN = 1000.0
MIN_CONTINUOUS_POINTS = 50
MAX_CONTINUOUS_POINTS = 5000
MAX_DISCRETE_LENGTH = 1000
MIN_DISCRETE_INDEX = -10000
MAX_DISCRETE_INDEX = 10000
MAX_PRESET_PARAM = 1000.0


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


class ContinuousSignalInput(BaseModel):
    kind: Literal["preset", "expression"]
    preset: Optional[Literal["rect", "step", "exp_decay", "ramp", "triangle", "sine_pulse"]] = None
    amplitude: float = 1.0
    shift: float = 0.0
    width: float = 1.0
    decay: float = 1.0
    frequency: float = 1.0
    expression: Optional[str] = None

    @model_validator(mode="after")
    def validate_signal(self) -> "ContinuousSignalInput":
        for name in ("amplitude", "shift", "width", "decay", "frequency"):
            val = getattr(self, name)
            if not math.isfinite(val):
                _raise_validation((name,), f"{name} must be a finite number.")

        if abs(self.amplitude) > 1e6:
            _raise_limit(("amplitude",), "amplitude magnitude must not exceed 1e6.")
        if abs(self.shift) > MAX_PRESET_PARAM:
            _raise_limit(("shift",), f"shift magnitude must not exceed {MAX_PRESET_PARAM}.")

        if self.kind == "preset":
            if self.preset is None:
                _raise_validation(("preset",), "preset is required when kind is 'preset'.")
            if self.preset in ("rect", "triangle", "sine_pulse"):
                if self.width <= 0:
                    _raise_validation(("width",), "width must be strictly positive.")
                if self.width > MAX_PRESET_PARAM:
                    _raise_limit(("width",), f"width must not exceed {MAX_PRESET_PARAM}.")
            if self.preset == "exp_decay":
                if self.decay <= 0:
                    _raise_validation(("decay",), "decay rate must be strictly positive.")
                if self.decay > MAX_PRESET_PARAM:
                    _raise_limit(("decay",), f"decay must not exceed {MAX_PRESET_PARAM}.")
            if self.preset == "sine_pulse":
                if self.frequency <= 0:
                    _raise_validation(("frequency",), "frequency must be strictly positive.")
                if self.frequency > MAX_PRESET_PARAM:
                    _raise_limit(("frequency",), f"frequency must not exceed {MAX_PRESET_PARAM}.")
        else:
            if not self.expression or not self.expression.strip():
                _raise_validation(("expression",), "expression is required when kind is 'expression'.")
            try:
                parse_time_expression(self.expression.strip(), max_length=MAX_EXPRESSION_LENGTH)
            except ExpressionLimitError as exc:
                _raise_limit(("expression",), str(exc))
            except ExpressionValidationError as exc:
                _raise_validation(("expression",), str(exc))

        return self


class ContinuousConvolutionRequest(BaseModel):
    mode: Literal["continuous"] = "continuous"
    x_signal: ContinuousSignalInput
    h_signal: ContinuousSignalInput
    t_start: float = -2.0
    t_end: float = 8.0
    num_points: int = 1000

    @model_validator(mode="after")
    def validate_range(self) -> "ContinuousConvolutionRequest":
        if not math.isfinite(self.t_start):
            _raise_validation(("t_start",), "t_start must be finite.")
        if not math.isfinite(self.t_end):
            _raise_validation(("t_end",), "t_end must be finite.")
        if self.t_end <= self.t_start:
            _raise_validation(("t_end",), "t_end must be strictly greater than t_start.")
        if self.t_end - self.t_start > MAX_CONTINUOUS_SPAN:
            _raise_limit(
                ("t_end",),
                f"Time span (t_end - t_start) must not exceed {MAX_CONTINUOUS_SPAN} seconds.",
            )
        if self.num_points < MIN_CONTINUOUS_POINTS or self.num_points > MAX_CONTINUOUS_POINTS:
            _raise_limit(
                ("num_points",),
                f"num_points must be between {MIN_CONTINUOUS_POINTS} and {MAX_CONTINUOUS_POINTS}.",
            )
        return self


class DiscreteSequenceInput(BaseModel):
    kind: Literal["sequence", "expression"]
    values: Optional[List[float]] = None
    start_index: int = 0
    expression: Optional[str] = None
    n_start: int = 0
    n_end: int = 10

    @model_validator(mode="after")
    def validate_sequence(self) -> "DiscreteSequenceInput":
        if self.kind == "sequence":
            if not self.values or len(self.values) == 0:
                _raise_validation(("values",), "values must contain at least 1 finite number.")
            if len(self.values) > MAX_DISCRETE_LENGTH:
                _raise_limit(
                    ("values",),
                    f"Sequence length must not exceed {MAX_DISCRETE_LENGTH} samples.",
                )
            for idx, v in enumerate(self.values):
                if not math.isfinite(v):
                    _raise_validation(("values", idx), "Sequence values must be finite numbers.")
            if self.start_index < MIN_DISCRETE_INDEX or self.start_index > MAX_DISCRETE_INDEX:
                _raise_limit(
                    ("start_index",),
                    f"start_index must be between {MIN_DISCRETE_INDEX} and {MAX_DISCRETE_INDEX}.",
                )
        else:
            if not self.expression or not self.expression.strip():
                _raise_validation(("expression",), "expression is required when kind is 'expression'.")
            try:
                parse_discrete_expression(
                    self.expression.strip(),
                    allow_k=True,
                    max_length=MAX_EXPRESSION_LENGTH,
                )
            except ExpressionLimitError as exc:
                _raise_limit(("expression",), str(exc))
            except ExpressionValidationError as exc:
                _raise_validation(("expression",), str(exc))

            if self.n_start < MIN_DISCRETE_INDEX or self.n_start > MAX_DISCRETE_INDEX:
                _raise_limit(
                    ("n_start",),
                    f"n_start must be between {MIN_DISCRETE_INDEX} and {MAX_DISCRETE_INDEX}.",
                )
            if self.n_end < MIN_DISCRETE_INDEX or self.n_end > MAX_DISCRETE_INDEX:
                _raise_limit(
                    ("n_end",),
                    f"n_end must be between {MIN_DISCRETE_INDEX} and {MAX_DISCRETE_INDEX}.",
                )
            if self.n_end < self.n_start:
                _raise_validation(("n_end",), "n_end must be greater than or equal to n_start.")
            if (self.n_end - self.n_start + 1) > MAX_DISCRETE_LENGTH:
                _raise_limit(
                    ("n_end",),
                    f"Discrete sample span must not exceed {MAX_DISCRETE_LENGTH} samples.",
                )
        return self


class DiscreteConvolutionRequest(BaseModel):
    mode: Literal["discrete"] = "discrete"
    x_sequence: DiscreteSequenceInput
    h_sequence: DiscreteSequenceInput


ConvolutionRequest = Annotated[
    Union[ContinuousConvolutionRequest, DiscreteConvolutionRequest],
    Field(discriminator="mode"),
]


class ConvolutionPlotData(BaseModel):
    mode: Literal["continuous", "discrete"]
    x: List[float]
    x_values: List[float]
    h: List[float]
    h_values: List[float]
    y: List[float]
    y_values: List[float]
    x_label: str
    h_label: str
    y_label: str


class ConvolutionResults(BaseModel):
    mode: Literal["continuous", "discrete"]
    x_expression: str
    h_expression: str
    x_latex: str
    h_latex: str
    y_start: float
    y_end: float
    y_length: int
    y_start_index: Optional[int] = None
    dt: Optional[float] = None
    peak_value: Optional[float] = None
    peak_magnitude: Optional[float] = None
    peak_at: Optional[float] = None
    energy: Optional[float] = None
    area_or_sum: Optional[float] = None


class ConvolutionResponse(ResponseEnvelope[ConvolutionResults]):
    pass

