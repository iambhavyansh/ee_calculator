from fastapi import APIRouter
from backend.app.calculators.control.pole_zero.schemas import PoleZeroRequest, PoleZeroResponse
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/control/pole-zero", response_model=PoleZeroResponse)
async def calculate_pole_zero(request: PoleZeroRequest) -> PoleZeroResponse:
    """
    Computes poles, zeros, stability classification, and pole-zero map data for a SISO system.
    Runs out-of-process in the terminable worker pool with timeout enforcement.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="control.pole-zero",
        payload=payload,
    )

    return PoleZeroResponse(
        status="success",
        calculator="control.pole-zero",
        results=raw_output["results"],
        plots=raw_output["plots"],
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

