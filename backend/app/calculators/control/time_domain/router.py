from fastapi import APIRouter
from backend.app.calculators.control.time_domain.schemas import (
    TimeDomainRequest,
    TimeDomainResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/control/time-domain", response_model=TimeDomainResponse)
async def calculate_time_domain(request: TimeDomainRequest) -> TimeDomainResponse:
    """
    Computes continuous or discrete time-domain response (step, impulse, ramp, sine,
    square, or safe SymPy expression) and performance metrics for SISO systems.
    Runs out-of-process in the terminable worker pool.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="control.time-domain",
        payload=payload,
    )

    return TimeDomainResponse(
        status="success",
        calculator="control.time-domain",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

