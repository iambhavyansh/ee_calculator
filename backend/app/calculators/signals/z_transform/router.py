from fastapi import APIRouter

from backend.app.calculators.signals.z_transform.schemas import (
    ZTransformRequest,
    ZTransformResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/signals/z-transform", response_model=ZTransformResponse)
async def calculate_z_transform(request: ZTransformRequest) -> ZTransformResponse:
    """
    Computes unilateral forward or inverse Z-transforms synchronously
    in the terminable worker pool.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="signals.z-transform",
        payload=payload,
    )

    return ZTransformResponse(
        status="success",
        calculator="signals.z-transform",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )
