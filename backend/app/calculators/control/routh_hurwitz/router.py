from fastapi import APIRouter
from backend.app.calculators.control.routh_hurwitz.schemas import (
    RouthHurwitzRequest,
    RouthHurwitzResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/control/routh-hurwitz", response_model=RouthHurwitzResponse)
async def calculate_routh_hurwitz(request: RouthHurwitzRequest) -> RouthHurwitzResponse:
    """
    Computes the Routh array, first-column sign changes, RHP root count, and stability verdict
    for continuous-time SISO systems. Runs out-of-process in the terminable worker pool.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="control.routh-hurwitz",
        payload=payload,
    )

    return RouthHurwitzResponse(
        status="success",
        calculator="control.routh-hurwitz",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

