from typing import List, Optional
from pydantic import BaseModel, Field, model_validator

from backend.app.core.control_engine import SystemInput
from backend.app.core.schemas import ComplexNumber, PlotWrapper, ResponseEnvelope


class BodeRequest(BaseModel):
    """Request payload for Bode plot calculation."""
    system: SystemInput
    omega_start: Optional[float] = Field(
        default=None,
        ge=0,
        description="Starting frequency in rad/s (optional).",
    )
    omega_end: Optional[float] = Field(
        default=None,
        gt=0,
        description="Ending frequency in rad/s (optional).",
    )
    num_points: int = Field(
        default=1000,
        ge=10,
        le=10000,
        description="Number of frequency evaluation points (10 to 10000).",
    )

    @model_validator(mode="after")
    def validate_frequency_range(self) -> "BodeRequest":
        if self.omega_start is not None and self.omega_end is not None:
            if self.omega_end <= self.omega_start:
                raise ValueError("omega_end must be strictly greater than omega_start.")
        return self


class BodePlotData(BaseModel):
    """Plot data containing frequency, magnitude in dB, and phase in degrees."""
    frequency: List[Optional[float]]
    magnitude_db: List[Optional[float]]
    phase_deg: List[Optional[float]]


class BodeResults(BaseModel):
    """Analytical stability, margins, bandwidth, and poles/zeros for Bode."""
    gain_margin_db: Optional[float] = None
    gain_margin_freq: Optional[float] = None
    phase_margin_deg: Optional[float] = None
    phase_margin_freq: Optional[float] = None
    bandwidth_freq: Optional[float] = None
    is_stable: bool
    poles: List[ComplexNumber]
    zeros: List[ComplexNumber]


class BodePlotWrapper(PlotWrapper[BodePlotData]):
    id: str = "bode"
    type: str = "bode"
    title: str = "Bode Plot"
    data: BodePlotData


# Full response type
BodeResponse = ResponseEnvelope[BodeResults]

