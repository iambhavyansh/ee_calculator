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
MAX_PERIOD = 10000.0
MAX_SEGMENTS = 20
MAX_HARMONICS = 50
MIN_PLOT_POINTS = 100
MAX_PLOT_POINTS = 3000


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


class PiecewiseSegment(BaseModel):
    start: float
    end: float
    expression: str

    @model_validator(mode="after")
    def validate_segment(self) -> "PiecewiseSegment":
        if not math.isfinite(self.start):
            _raise_validation(("start",), "Segment start must be finite.")
        if not math.isfinite(self.end):
            _raise_validation(("end",), "Segment end must be finite.")
        if self.end <= self.start:
            _raise_validation(("end",), "Segment end must be strictly greater than start.")
        if not self.expression or not self.expression.strip():
            _raise_validation(("expression",), "Segment expression cannot be empty.")

        try:
            parsed = parse_time_expression(self.expression.strip(), max_length=MAX_EXPRESSION_LENGTH)
        except ExpressionLimitError as exc:
            _raise_limit(("expression",), str(exc))
        except ExpressionValidationError as exc:
            _raise_validation(("expression",), str(exc))

        if parsed.used_impulse:
            _raise_validation(
                ("expression",),
                "Dirac impulses (delta/impulse) are not supported inside Fourier segments.",
            )
        return self


class PiecewiseFourierInput(BaseModel):
    type: Literal["piecewise"] = "piecewise"
    period: float = 2.0
    t_start: float = 0.0
    segments: List[PiecewiseSegment]

    @model_validator(mode="after")
    def validate_piecewise(self) -> "PiecewiseFourierInput":
        if not math.isfinite(self.period) or self.period <= 0:
            _raise_validation(("period",), "period must be finite and strictly positive.")
        if self.period > MAX_PERIOD:
            _raise_limit(("period",), f"period must not exceed {MAX_PERIOD}.")
        if not math.isfinite(self.t_start) or abs(self.t_start) > MAX_PERIOD:
            _raise_validation(("t_start",), f"t_start must be finite and within [-{MAX_PERIOD}, {MAX_PERIOD}].")

        if not self.segments:
            _raise_validation(("segments",), "At least one piecewise segment is required.")
        if len(self.segments) > MAX_SEGMENTS:
            _raise_limit(("segments",), f"Number of segments must not exceed {MAX_SEGMENTS}.")

        t_end_period = self.t_start + self.period
        indexed = sorted(enumerate(self.segments), key=lambda pair: (pair[1].start, pair[1].end))

        for orig_idx, seg in indexed:
            if seg.start < self.t_start - 1e-9 or seg.end > t_end_period + 1e-9:
                _raise_validation(
                    ("segments", orig_idx),
                    f"Segment [{seg.start}, {seg.end}] must lie within one fundamental period [{self.t_start}, {t_end_period}].",
                )

        for i in range(1, len(indexed)):
            prev_idx, prev_seg = indexed[i - 1]
            curr_idx, curr_seg = indexed[i]
            if curr_seg.start < prev_seg.end - 1e-9:
                _raise_validation(
                    ("segments", curr_idx, "start"),
                    f"Segment {curr_idx} overlaps with segment {prev_idx}.",
                )

        return self


class PresetFourierInput(BaseModel):
    type: Literal["preset"] = "preset"
    preset: Literal["square", "triangle", "sawtooth", "half_wave", "full_wave"]
    period: float = 2.0
    amplitude: float = 1.0
    duty_cycle: float = 0.5
    dc_offset: float = 0.0

    @model_validator(mode="after")
    def validate_preset(self) -> "PresetFourierInput":
        if not math.isfinite(self.period) or self.period <= 0:
            _raise_validation(("period",), "period must be finite and strictly positive.")
        if self.period > MAX_PERIOD:
            _raise_limit(("period",), f"period must not exceed {MAX_PERIOD}.")

        for field_name in ("amplitude", "dc_offset"):
            val = getattr(self, field_name)
            if not math.isfinite(val):
                _raise_validation((field_name,), f"{field_name} must be finite.")
            if abs(val) > 1e6:
                _raise_limit((field_name,), f"{field_name} magnitude must not exceed 1e6.")

        if not math.isfinite(self.duty_cycle) or self.duty_cycle <= 0.0 or self.duty_cycle >= 1.0:
            _raise_validation(("duty_cycle",), "duty_cycle must be strictly between 0 and 1.")
        return self


FourierSignalInput = Annotated[
    Union[PiecewiseFourierInput, PresetFourierInput],
    Field(discriminator="type"),
]


class FourierSeriesRequest(BaseModel):
    input: FourierSignalInput
    num_harmonics: int = 10
    num_plot_points: int = 800

    @model_validator(mode="after")
    def validate_request(self) -> "FourierSeriesRequest":
        if self.num_harmonics < 1:
            _raise_validation(("num_harmonics",), "num_harmonics must be at least 1.")
        if self.num_harmonics > MAX_HARMONICS:
            _raise_limit(
                ("num_harmonics",),
                f"num_harmonics must not exceed {MAX_HARMONICS}.",
            )
        if self.num_plot_points < MIN_PLOT_POINTS or self.num_plot_points > MAX_PLOT_POINTS:
            _raise_limit(
                ("num_plot_points",),
                f"num_plot_points must be between {MIN_PLOT_POINTS} and {MAX_PLOT_POINTS}.",
            )
        return self


class HarmonicCoefficient(BaseModel):
    n: int
    freq_hz: float
    omega: float
    an: float
    bn: float
    magnitude: float
    phase_deg: float


class FourierSeriesResults(BaseModel):
    period: float
    t_start: float
    fundamental_freq_hz: float
    fundamental_omega: float
    num_harmonics: int
    a0: float
    an: List[float]
    bn: List[float]
    harmonics: List[HarmonicCoefficient]
    dc_power: float
    rms_value: float
    truncated_rms_value: float
    parseval_energy_ratio: float
    series_latex: str
    symmetry: Literal["even", "odd", "half_wave", "none"]


class FourierSeriesResponse(ResponseEnvelope[FourierSeriesResults]):
    pass

