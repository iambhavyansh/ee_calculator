import math
from typing import Literal, Optional, Tuple, Union
from pydantic import BaseModel, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.schemas import ResponseEnvelope

MAX_FREQ_HZ = 1e9
MAX_AMPLITUDE = 1e6
MAX_TIME_SPAN = 1e4
MIN_POINTS = 50
MAX_POINTS = 5000

WaveformType = Literal[
    "sine",
    "square",
    "triangle",
    "sawtooth",
    "single_pulse",
    "pulse_train",
    "step",
    "ramp",
    "impulse",
    "half_wave",
    "full_wave",
    "three_phase",
]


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


class WaveformRequest(BaseModel):
    waveform_type: WaveformType
    amplitude: float = 5.0
    frequency_hz: float = 50.0
    phase_deg: float = 0.0
    dc_offset: float = 0.0
    duty_cycle: float = 0.5
    delay_s: float = 0.0
    pulse_width_s: float = 0.005
    phase_sequence: Literal["ABC", "ACB"] = "ABC"
    t_start: float = 0.0
    t_end: Optional[float] = None
    num_points: int = 800

    @model_validator(mode="after")
    def validate_waveform(self) -> "WaveformRequest":
        for name in (
            "amplitude",
            "frequency_hz",
            "phase_deg",
            "dc_offset",
            "duty_cycle",
            "delay_s",
            "pulse_width_s",
            "t_start",
        ):
            val = getattr(self, name)
            if not math.isfinite(val):
                _raise_validation((name,), f"{name} must be finite.")

        if abs(self.amplitude) > MAX_AMPLITUDE:
            _raise_limit(("amplitude",), f"amplitude magnitude must not exceed {MAX_AMPLITUDE}.")
        if abs(self.dc_offset) > MAX_AMPLITUDE:
            _raise_limit(("dc_offset",), f"dc_offset magnitude must not exceed {MAX_AMPLITUDE}.")

        if self.waveform_type in (
            "sine",
            "square",
            "triangle",
            "sawtooth",
            "pulse_train",
            "half_wave",
            "full_wave",
            "three_phase",
        ):
            if self.frequency_hz <= 0:
                _raise_validation(("frequency_hz",), "frequency_hz must be strictly positive.")
            if self.frequency_hz > MAX_FREQ_HZ:
                _raise_limit(("frequency_hz",), f"frequency_hz must not exceed {MAX_FREQ_HZ} Hz.")

        if self.waveform_type in ("square", "pulse_train"):
            if self.duty_cycle <= 0.0 or self.duty_cycle >= 1.0:
                _raise_validation(("duty_cycle",), "duty_cycle must be strictly between 0 and 1.")

        if self.waveform_type == "single_pulse":
            if self.pulse_width_s <= 0:
                _raise_validation(("pulse_width_s",), "pulse_width_s must be strictly positive.")
            if self.pulse_width_s > MAX_TIME_SPAN:
                _raise_limit(("pulse_width_s",), f"pulse_width_s must not exceed {MAX_TIME_SPAN} s.")

        if self.t_end is not None:
            if not math.isfinite(self.t_end):
                _raise_validation(("t_end",), "t_end must be finite.")
            if self.t_end <= self.t_start:
                _raise_validation(("t_end",), "t_end must be strictly greater than t_start.")
            if self.t_end - self.t_start > MAX_TIME_SPAN:
                _raise_limit(("t_end",), f"Time span must not exceed {MAX_TIME_SPAN} seconds.")

        if self.num_points < MIN_POINTS or self.num_points > MAX_POINTS:
            _raise_limit(
                ("num_points",),
                f"num_points must be between {MIN_POINTS} and {MAX_POINTS}.",
            )
        return self


class WaveformResults(BaseModel):
    waveform_type: WaveformType
    expression: SymbolicExpression
    period_s: Optional[float] = None
    t_start: float
    t_end: float
    dt: float
    peak_positive: float
    peak_negative: float
    peak_to_peak: float
    mean_value: float
    rms_value: float
    crest_factor: Optional[float] = None
    form_factor: Optional[float] = None
    line_to_line_rms: Optional[float] = None


class WaveformResponse(ResponseEnvelope[WaveformResults]):
    pass
