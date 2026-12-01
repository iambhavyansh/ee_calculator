import math
from typing import List, Literal, Optional
from pydantic import BaseModel, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.control_engine import StateSpaceInput, SystemInput, TransferFunctionInput
from backend.app.core.schemas import ComplexNumber, PlotWrapper, ResponseEnvelope

MAX_POLY_COEFFS = 50
MAX_SS_ORDER = 20


class PoleZeroRequest(BaseModel):
    """Request payload for Pole-Zero Plot calculation."""
    system: SystemInput

    @model_validator(mode="after")
    def validate_limits_and_finiteness(self) -> "PoleZeroRequest":
        errors: List[InitErrorDetails] = []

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


class PoleZeroPlotData(BaseModel):
    """Plot data for Pole-Zero map in the s-plane or z-plane."""
    domain: Literal["continuous", "discrete"]
    dt: Optional[float] = None
    poles: List[ComplexNumber]
    zeros: List[ComplexNumber]


class PoleZeroResults(BaseModel):
    """Analytical stability classification, pole/zero counts, and coordinates."""
    domain: Literal["continuous", "discrete"]
    dt: Optional[float] = None
    stability_status: Literal["stable", "marginally_stable", "unstable"]
    is_stable: bool
    poles: List[ComplexNumber]
    zeros: List[ComplexNumber]
    num_poles: int
    num_zeros: int
    unstable_pole_count: int
    boundary_pole_count: int


class PoleZeroPlotWrapper(PlotWrapper[PoleZeroPlotData]):
    id: str = "pole-zero"
    type: str = "pole_zero"
    title: str = "Pole-Zero Map"
    data: PoleZeroPlotData


PoleZeroResponse = ResponseEnvelope[PoleZeroResults]

