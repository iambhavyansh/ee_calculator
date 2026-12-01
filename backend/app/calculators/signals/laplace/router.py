from fastapi import APIRouter

from backend.app.calculators.signals.laplace.schemas import (
    LaplaceRequest,
    LaplaceResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/signals/laplace", response_model=LaplaceResponse)
async def calculate_laplace(request: LaplaceRequest) -> LaplaceResponse:
    """
    Computes unilateral forward or inverse Laplace transforms synchronously
    in the terminable worker pool.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="signals.laplace",
        payload=payload,
    )

    return LaplaceResponse(
        status="success",
        calculator="signals.laplace",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

