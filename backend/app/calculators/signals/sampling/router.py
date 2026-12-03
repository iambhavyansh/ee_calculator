from fastapi import APIRouter

from backend.app.calculators.signals.sampling.schemas import (
    SamplingRequest,
    SamplingResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/signals/sampling", response_model=SamplingResponse)
async def calculate_sampling(request: SamplingRequest) -> SamplingResponse:
    """
    Computes Nyquist rate, minimum sampling frequency, sampling-rate adequacy
    check, and sampled-vs-original comparison plot synchronously.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="signals.sampling",
        payload=payload,
    )

    return SamplingResponse(
        status="success",
        calculator="signals.sampling",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )
