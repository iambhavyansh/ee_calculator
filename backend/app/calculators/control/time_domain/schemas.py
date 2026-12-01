import math
from typing import List, Literal, Optional, Union
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.control_engine import StateSpaceInput, SystemInput, TransferFunctionInput
from backend.app.core.expressions import (
    ExpressionLimitError,
    ExpressionValidationError,
    parse_time_expression,
)
from backend.app.core.schemas import PlotWrapper, ResponseEnvelope

MAX_POLY_COEFFS = 25
MAX_SS_ORDER = 15
MIN_POINTS = 10
MAX_POINTS = 5000


class StepInputSignal(BaseModel):
    type: Literal["step"] = "step"
    amplitude: float = Field(default=1.0, description="Step amplitude.")


class ImpulseInputSignal(BaseModel):
    type: Literal["impulse"] = "impulse"
    amplitude: float = Field(default=1.0, description="Impulse scaling amplitude.")


class RampInputSignal(BaseModel):
    type: Literal["ramp"] = "ramp"
    slope: float = Field(default=1.0, description="Ramp slope (units/s).")


class SineInputSignal(BaseModel):
    type: Literal["sine"] = "sine"
    amplitude: float = Field(default=1.0, description="Sinusoid amplitude.")
    frequency_rad: float = Field(default=1.0, gt=0, description="Angular frequency in rad/s.")
    phase_deg: float = Field(default=0.0, description="Phase shift in degrees.")


class SquareInputSignal(BaseModel):
    type: Literal["square"] = "square"
    amplitude: float = Field(default=1.0, description="Square wave amplitude (+/- amplitude).")
    frequency_rad: float = Field(default=1.0, gt=0, description="Angular frequency in rad/s.")
    duty_cycle: float = Field(default=0.5, gt=0, lt=1, description="Duty cycle in (0, 1).")


class ExpressionInputSignal(BaseModel):
    type: Literal["expression"] = "expression"
    expression: str = Field(..., min_length=1, description="Time-domain input expression.")


InputSignal = Union[
    StepInputSignal,
    ImpulseInputSignal,
    RampInputSignal,
    SineInputSignal,
    SquareInputSignal,
    ExpressionInputSignal,
]


class TimeDomainRequest(BaseModel):
    """Request payload for Time-Domain Response calculation."""
    system: SystemInput
    loop_mode: Literal["open_loop", "unity_closed_loop"] = "open_loop"
    input_signal: InputSignal = Field(default_factory=StepInputSignal)
    initial_state: Optional[List[float]] = Field(
        default=None,
        description="Initial state vector x(0) (valid for state-space systems only).",
    )
    t_start: Optional[float] = Field(default=None, ge=0, description="Start time in seconds.")
    t_end: Optional[float] = Field(default=None, gt=0, description="End time in seconds.")
    num_points: Optional[int] = Field(
        default=None,
        description="Number of simulation points (10 to 5000, optional).",
    )

    @model_validator(mode="after")
    def validate_request(self) -> "TimeDomainRequest":
        errors: List[InitErrorDetails] = []

        # 1. Validate system limits and finiteness
        if isinstance(self.system, TransferFunctionInput):
            if len(self.system.numerator) > MAX_POLY_COEFFS:
                errors.append(
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "limit_exceeded",
                            f"Numerator polynomial cannot exceed {MAX_POLY_COEFFS} coefficients.",
                        ),
                        loc=("system", "numerator"),
                        input=self.system.numerator,
                    )
                )
            elif any(not math.isfinite(c) for c in self.system.numerator):
                errors.append(
                    InitErrorDetails(
                        type="value_error",
                        loc=("system", "numerator"),
                        input=self.system.numerator,
                        ctx={"error": ValueError("Numerator coefficients must be finite numbers.")},
                    )
                )

            if len(self.system.denominator) > MAX_POLY_COEFFS:
                errors.append(
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "limit_exceeded",
                            f"Denominator polynomial cannot exceed {MAX_POLY_COEFFS} coefficients.",
                        ),
                        loc=("system", "denominator"),
                        input=self.system.denominator,
                    )
                )
            elif any(not math.isfinite(c) for c in self.system.denominator):
                errors.append(
                    InitErrorDetails(
                        type="value_error",
                        loc=("system", "denominator"),
                        input=self.system.denominator,
                        ctx={"error": ValueError("Denominator coefficients must be finite numbers.")},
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

        # 2. Validate initial_state applicability and dimensions
        if self.initial_state is not None:
            if isinstance(self.system, TransferFunctionInput):
                errors.append(
                    InitErrorDetails(
                        type="value_error",
                        loc=("initial_state",),
                        input=self.initial_state,
                        ctx={
                            "error": ValueError(
                                "Initial conditions apply only to state-space systems; transfer-function systems start from rest."
                            )
                        },
                    )
                )
            elif isinstance(self.system, StateSpaceInput):
                n = len(self.system.A)
                if len(self.initial_state) != n:
                    errors.append(
                        InitErrorDetails(
                            type="value_error",
                            loc=("initial_state",),
                            input=self.initial_state,
                            ctx={
                                "error": ValueError(
                                    f"initial_state must have length {n} matching state matrix A."
                                )
                            },
                        )
                    )
                elif any(not math.isfinite(v) for v in self.initial_state):
                    errors.append(
                        InitErrorDetails(
                            type="value_error",
                            loc=("initial_state",),
                            input=self.initial_state,
                            ctx={"error": ValueError("initial_state entries must be finite numbers.")},
                        )
                    )

        # 3. Validate time range and num_points limits
        if self.t_start is not None and not math.isfinite(self.t_start):
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("t_start",),
                    input=self.t_start,
                    ctx={"error": ValueError("t_start must be a finite number.")},
                )
            )
        if self.t_end is not None and not math.isfinite(self.t_end):
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("t_end",),
                    input=self.t_end,
                    ctx={"error": ValueError("t_end must be a finite number.")},
                )
            )
        t0 = float(self.t_start) if self.t_start is not None else 0.0
        if self.t_end is not None and math.isfinite(self.t_end) and self.t_end <= t0:
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("t_end",),
                    input=self.t_end,
                    ctx={"error": ValueError("t_end must be strictly greater than t_start.")},
                )
            )

        if self.num_points is not None:
            if self.num_points < MIN_POINTS or self.num_points > MAX_POINTS:
                errors.append(
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "limit_exceeded",
                            f"num_points must be between {MIN_POINTS} and {MAX_POINTS}.",
                        ),
                        loc=("num_points",),
                        input=self.num_points,
                    )
                )

        # Discrete sample count limit check if explicit t_end provided
        is_discrete = self.system.dt is not None and self.system.dt > 0
        if is_discrete and self.t_end is not None and math.isfinite(self.t_end) and self.t_end > t0:
            dt = float(self.system.dt)
            n_samples = int(math.floor((self.t_end - t0) / dt)) + 1
            if n_samples > MAX_POINTS:
                errors.append(
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "limit_exceeded",
                            f"Discrete simulation horizon produces {n_samples} samples, exceeding maximum of {MAX_POINTS}.",
                        ),
                        loc=("t_end",),
                        input=self.t_end,
                    )
                )

        # 4. Validate signal numeric parameters & custom expression at boundary
        if isinstance(self.input_signal, StepInputSignal):
            if not math.isfinite(self.input_signal.amplitude):
                errors.append(
                    InitErrorDetails(
                        type="value_error",
                        loc=("input_signal", "amplitude"),
                        input=self.input_signal.amplitude,
                        ctx={"error": ValueError("amplitude must be finite.")},
                    )
                )
        elif isinstance(self.input_signal, ImpulseInputSignal):
            if not math.isfinite(self.input_signal.amplitude):
                errors.append(
                    InitErrorDetails(
                        type="value_error",
                        loc=("input_signal", "amplitude"),
                        input=self.input_signal.amplitude,
                        ctx={"error": ValueError("amplitude must be finite.")},
                    )
                )
        elif isinstance(self.input_signal, RampInputSignal):
            if not math.isfinite(self.input_signal.slope):
                errors.append(
                    InitErrorDetails(
                        type="value_error",
                        loc=("input_signal", "slope"),
                        input=self.input_signal.slope,
                        ctx={"error": ValueError("slope must be finite.")},
                    )
                )
        elif isinstance(self.input_signal, ExpressionInputSignal):
            try:
                parse_time_expression(self.input_signal.expression, allow_k=is_discrete)
            except ExpressionLimitError as exc:
                errors.append(
                    InitErrorDetails(
                        type=PydanticCustomError("limit_exceeded", str(exc)),
                        loc=("input_signal", "expression"),
                        input=self.input_signal.expression,
                    )
                )
            except ExpressionValidationError as exc:
                errors.append(
                    InitErrorDetails(
                        type="value_error",
                        loc=("input_signal", "expression"),
                        input=self.input_signal.expression,
                        ctx={"error": ValueError(str(exc))},
                    )
                )

        if errors:
            raise ValidationError.from_exception_data(self.__class__.__name__, errors)
        return self


class TimeRangeInfo(BaseModel):
    start: float
    end: float
    num_points: int


class TimeDomainMetrics(BaseModel):
    rise_time: Optional[float] = None
    settling_time: Optional[float] = None
    peak_time: Optional[float] = None
    peak_value: Optional[float] = None
    overshoot_pct: Optional[float] = None
    steady_state_value: Optional[float] = None
    steady_state_error: Optional[float] = None


class SymbolicExpression(BaseModel):
    text: str
    latex: str


class TimeDomainPlotData(BaseModel):
    domain: Literal["continuous", "discrete"]
    dt: Optional[float] = None
    time: List[float]
    response: List[Optional[float]]
    input: List[Optional[float]]


class TimeDomainResults(BaseModel):
    domain: Literal["continuous", "discrete"]
    dt: Optional[float] = None
    loop_mode: Literal["open_loop", "unity_closed_loop"]
    input_type: Literal["step", "impulse", "ramp", "sine", "square", "expression"]
    is_stable: bool
    time_range: TimeRangeInfo
    metrics: TimeDomainMetrics
    expression_parsed: Optional[SymbolicExpression] = None


class TimeDomainPlotWrapper(PlotWrapper[TimeDomainPlotData]):
    id: str = "time-response"
    type: str = "time_response"
    title: str = "Time-Domain Response"
    data: TimeDomainPlotData


TimeDomainResponse = ResponseEnvelope[TimeDomainResults]

