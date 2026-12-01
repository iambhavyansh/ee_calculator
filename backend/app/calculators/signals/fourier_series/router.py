from fastapi import APIRouter

from backend.app.calculators.signals.fourier_series.schemas import (
    FourierSeriesRequest,
    FourierSeriesResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/signals/fourier-series", response_model=FourierSeriesResponse)
async def calculate_fourier_series(
    request: FourierSeriesRequest,
) -> FourierSeriesResponse:
    """
    Computes trigonometric Fourier series coefficients (a0, an, bn), harmonic
    spectrum, Parseval energy metrics, and N-harmonic reconstruction synchronously
    in the terminable worker pool.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="signals.fourier-series",
        payload=payload,
    )

    return FourierSeriesResponse(
        status="success",
        calculator="signals.fourier-series",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

