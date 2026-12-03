import math
from typing import Annotated, List, Literal, Optional, Tuple, Union
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.expressions import (
    ExpressionLimitError,
    ExpressionValidationError,
    parse_time_expression,
)
from backend.app.core.schemas import ResponseEnvelope

MAX_EXPRESSION_LENGTH = 500
MAX_COMPONENTS = 20
MAX_FREQ_HZ = 1e9
MAX_SAMPLES = 2000
MIN_CONT_POINTS = 100
MAX_CONT_POINTS = 3000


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


class ToneComponent(BaseModel):
    amplitude: float = 1.0
    freq_hz: float = 50.0
    phase_deg: float = 0.0

    @model_validator(mode="after")
    def validate_tone(self) -> "ToneComponent":
        for name in ("amplitude", "freq_hz", "phase_deg"):
            val = getattr(self, name)
            if not math.isfinite(val):
                _raise_validation((name,), f"{name} must be finite.")
        if abs(self.amplitude) > 1e6:
            _raise_limit(("amplitude",), "amplitude magnitude must not exceed 1e6.")
        if self.freq_hz < 0:
            _raise_validation(("freq_hz",), "freq_hz must be non-negative.")
        if self.freq_hz > MAX_FREQ_HZ:
            _raise_limit(("freq_hz",), f"freq_hz must not exceed {MAX_FREQ_HZ} Hz.")
        return self


class TonesSignalInput(BaseModel):
    kind: Literal["tones"] = "tones"
    components: List[ToneComponent]
    dc_offset: float = 0.0

    @model_validator(mode="after")
    def validate_tones(self) -> "TonesSignalInput":
        if not math.isfinite(self.dc_offset):
            _raise_validation(("dc_offset",), "dc_offset must be finite.")
        if abs(self.dc_offset) > 1e6:
            _raise_limit(("dc_offset",), "dc_offset magnitude must not exceed 1e6.")
        if not self.components:
            _raise_validation(("components",), "At least one tone component is required.")
        if len(self.components) > MAX_COMPONENTS:
            _raise_limit(("components",), f"Number of components must not exceed {MAX_COMPONENTS}.")
        return self


class ExpressionSignalInput(BaseModel):
    kind: Literal["expression"] = "expression"
    expression: str

    @model_validator(mode="after")
    def validate_expr(self) -> "ExpressionSignalInput":
        if not self.expression or not self.expression.strip():
            _raise_validation(("expression",), "expression cannot be empty.")
        try:
            parsed = parse_time_expression(self.expression.strip(), max_length=MAX_EXPRESSION_LENGTH)
        except ExpressionLimitError as exc:
            _raise_limit(("expression",), str(exc))
        except ExpressionValidationError as exc:
            _raise_validation(("expression",), str(exc))

        if parsed.used_impulse:
            _raise_validation(
                ("expression",),
                "Ideal Dirac impulses cannot be pointwise sampled in this calculator.",
            )
        return self


SamplingSignalInput = Annotated[
    Union[TonesSignalInput, ExpressionSignalInput],
    Field(discriminator="kind"),
]


class SamplingRequest(BaseModel):
    signal: SamplingSignalInput
    sampling_rate_hz: float
    t_start: float = 0.0
    t_end: Optional[float] = None
    num_continuous_points: int = 600

    @model_validator(mode="after")
    def validate_request(self) -> "SamplingRequest":
        if not math.isfinite(self.sampling_rate_hz) or self.sampling_rate_hz <= 0:
            _raise_validation(("sampling_rate_hz",), "sampling_rate_hz must be finite and > 0.")
        if self.sampling_rate_hz > MAX_FREQ_HZ:
            _raise_limit(("sampling_rate_hz",), f"sampling_rate_hz must not exceed {MAX_FREQ_HZ} Hz.")

        if not math.isfinite(self.t_start):
            _raise_validation(("t_start",), "t_start must be finite.")

        if self.t_end is not None:
            if not math.isfinite(self.t_end):
                _raise_validation(("t_end",), "t_end must be finite.")
            if self.t_end <= self.t_start:
                _raise_validation(("t_end",), "t_end must be strictly greater than t_start.")
            est_samples = int(math.floor((self.t_end - self.t_start) * self.sampling_rate_hz)) + 1
            if est_samples > MAX_SAMPLES:
                _raise_limit(
                    ("t_end",),
                    f"Sampled point count ({est_samples}) exceeds maximum limit of {MAX_SAMPLES}.",
                )

        if self.num_continuous_points < MIN_CONT_POINTS or self.num_continuous_points > MAX_CONT_POINTS:
            _raise_limit(
                ("num_continuous_points",),
                f"num_continuous_points must be between {MIN_CONT_POINTS} and {MAX_CONT_POINTS}.",
            )
        return self


class SamplingResults(BaseModel):
    expression: SymbolicExpression
    f_max_hz: Optional[float] = None
    nyquist_rate_hz: Optional[float] = None
    min_sampling_freq_hz: Optional[float] = None
    sampling_rate_hz: float
    sampling_period_s: float
    oversampling_ratio: Optional[float] = None
    rate_status: Literal["adequate", "critical", "undersampled", "indeterminate"]
    detected_frequencies_hz: List[float]
    num_samples: int


class SamplingResponse(ResponseEnvelope[SamplingResults]):
    pass
