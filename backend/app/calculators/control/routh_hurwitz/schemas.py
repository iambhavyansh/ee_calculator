import math
from typing import List, Literal, Optional
from pydantic import BaseModel, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.control_engine import StateSpaceInput, SystemInput, TransferFunctionInput
from backend.app.core.schemas import ResponseEnvelope

MAX_POLY_COEFFS = 30
MAX_SS_ORDER = 15


class RouthHurwitzRequest(BaseModel):
    """Request payload for Routh-Hurwitz Stability calculation (continuous-time only)."""
    system: SystemInput
    characteristic_target: Literal["denominator", "closed_loop"] = "denominator"

    @model_validator(mode="after")
    def validate_continuous_and_limits(self) -> "RouthHurwitzRequest":
        errors: List[InitErrorDetails] = []

        # Routh-Hurwitz is continuous-time only
        if self.system.dt is not None and self.system.dt > 0:
            errors.append(
                InitErrorDetails(
                    type="value_error",
                    loc=("system", "dt"),
                    input=self.system.dt,
                    ctx={
                        "error": ValueError(
                            "Discrete-time systems (dt > 0) are not supported for Routh-Hurwitz; use continuous-time (s-domain) input."
                        )
                    },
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

            # Check closed-loop D(s) + N(s) non-zero requirement if selected
            if (
                not errors
                and self.characteristic_target == "closed_loop"
                and len(self.system.numerator) <= MAX_POLY_COEFFS
                and len(self.system.denominator) <= MAX_POLY_COEFFS
            ):
                n_len = len(self.system.numerator)
                d_len = len(self.system.denominator)
                max_len = max(n_len, d_len)
                num_pad = [0.0] * (max_len - n_len) + list(self.system.numerator)
                den_pad = [0.0] * (max_len - d_len) + list(self.system.denominator)
                cl_poly = [d + n for d, n in zip(den_pad, num_pad)]
                if all(abs(c) < 1e-12 for c in cl_poly):
                    errors.append(
                        InitErrorDetails(
                            type="value_error",
                            loc=("system", "numerator"),
                            input=self.system.numerator,
                            ctx={
                                "error": ValueError(
                                    "Closed-loop characteristic polynomial D(s) + N(s) cannot be identically zero."
                                )
                            },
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


class CharacteristicPolynomialInfo(BaseModel):
    """Polynomial coefficients and human/LaTeX forms."""
    coefficients: List[float]
    text: str
    latex: str


class AuxiliaryPolynomialInfo(BaseModel):
    """Auxiliary polynomial formed during Special Case 2 (row of zeros)."""
    row_label: str
    coefficients: List[float]
    text: str
    latex: str


class RouthHurwitzResults(BaseModel):
    """Analytical Routh-Hurwitz stability verdict and root counts."""
    characteristic_target: Literal["denominator", "closed_loop"]
    characteristic_polynomial: CharacteristicPolynomialInfo
    stability_status: Literal["stable", "marginally_stable", "unstable"]
    is_stable: bool
    sign_changes: int
    rhp_root_count: int
    lhp_root_count: int
    jw_root_count: int
    special_cases: List[Literal["zero_in_first_column", "row_of_zeros"]]
    first_column: List[Optional[float]]
    auxiliary_polynomials: List[AuxiliaryPolynomialInfo]


RouthHurwitzResponse = ResponseEnvelope[RouthHurwitzResults]

