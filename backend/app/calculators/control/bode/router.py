from fastapi import APIRouter
from backend.app.calculators.control.bode.schemas import BodeRequest, BodeResponse
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/control/bode", response_model=BodeResponse)
async def calculate_bode(request: BodeRequest) -> BodeResponse:
    """
    Computes Bode magnitude and phase frequency response and stability margins for a SISO system.
    Runs out-of-process in the terminable worker pool with timeout enforcement.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="control.bode",
        payload=payload,
    )

    return BodeResponse(
        status="success",
        calculator="control.bode",
        results=raw_output["results"],
        plots=raw_output["plots"],
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

