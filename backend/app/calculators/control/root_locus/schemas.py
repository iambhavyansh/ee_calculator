import math
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.control_engine import StateSpaceInput, SystemInput, TransferFunctionInput
from backend.app.core.schemas import ComplexNumber, PlotWrapper, ResponseEnvelope

MAX_POLY_COEFFS = 25
MAX_SS_ORDER = 15
MIN_POINTS = 10
MAX_POINTS = 5000


class RootLocusRequest(BaseModel):
    """Request payload for Root Locus calculation."""
    system: SystemInput
    gain_start: Optional[float] = Field(
        default=None,
        ge=0,
        description="Starting closed-loop gain K >= 0 (optional).",
    )
    gain_end: Optional[float] = Field(
        default=None,
        gt=0,
        description="Ending closed-loop gain K > 0 (optional).",
    )
    num_points: Optional[int] = Field(
        default=None,
        description="Number of gain points to evaluate (10 to 5000, optional).",
    )

    @model_validator(mode="after")
    def validate_limits_and_ranges(self) -> "RootLocusRequest":
        errors: List[InitErrorDetails] = []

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

        if self.gain_start is not None and not math.isfinite(self.gain_start):
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("gain_start",),
                    input=self.gain_start,
                    ctx={"error": ValueError("gain_start must be a finite number.")},
                )
            )
        if self.gain_end is not None and not math.isfinite(self.gain_end):
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("gain_end",),
                    input=self.gain_end,
                    ctx={"error": ValueError("gain_end must be a finite number.")},
                )
            )
        if (
            self.gain_start is not None
            and self.gain_end is not None
            and math.isfinite(self.gain_start)
            and math.isfinite(self.gain_end)
            and self.gain_end <= self.gain_start
        ):
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("gain_end",),
                    input=self.gain_end,
                    ctx={"error": ValueError("gain_end must be strictly greater than gain_start.")},
                )
            )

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

        if errors:
            raise ValidationError.from_exception_data(self.__class__.__name__, errors)
        return self


class AsymptoteInfo(BaseModel):
    count: int
    centroid: Optional[float] = None
    angles_deg: List[float]


class GainPointItem(BaseModel):
    point: ComplexNumber
    gain: float


class GainRangeInfo(BaseModel):
    min: Optional[float] = None
    max: Optional[float] = None
    num_points: int


class RootLocusBranch(BaseModel):
    branch_index: int
    real: List[Optional[float]]
    imag: List[Optional[float]]


class RootLocusPlotData(BaseModel):
    domain: Literal["continuous", "discrete"]
    dt: Optional[float] = None
    gains: List[Optional[float]]
    branches: List[RootLocusBranch]
    open_loop_poles: List[ComplexNumber]
    open_loop_zeros: List[ComplexNumber]
    asymptotes: AsymptoteInfo
    breakaway_points: List[GainPointItem]
    stability_boundary_crossings: List[GainPointItem]


class RootLocusResults(BaseModel):
    domain: Literal["continuous", "discrete"]
    dt: Optional[float] = None
    open_loop_poles: List[ComplexNumber]
    open_loop_zeros: List[ComplexNumber]
    num_branches: int
    asymptotes: AsymptoteInfo
    breakaway_points: List[GainPointItem]
    imaginary_axis_crossings: List[GainPointItem]
    stability_boundary_crossings: List[GainPointItem]
    gain_range: GainRangeInfo


class RootLocusPlotWrapper(PlotWrapper[RootLocusPlotData]):
    id: str = "root-locus"
    type: str = "root_locus"
    title: str = "Root Locus Plot"
    data: RootLocusPlotData


RootLocusResponse = ResponseEnvelope[RootLocusResults]
