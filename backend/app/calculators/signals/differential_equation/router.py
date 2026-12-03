from fastapi import APIRouter
from fastapi.responses import JSONResponse

from backend.app.calculators.signals.differential_equation.schemas import (
    DifferentialEquationRequest,
    DifferentialEquationResponse,
)
from backend.app.core.execution.pools import execution_pool_manager
from backend.app.jobs.manager import job_manager
from backend.app.jobs.models import AcceptedJobResponse

router = APIRouter()


@router.post(
    "/signals/differential-equation",
    responses={
        200: {"model": DifferentialEquationResponse},
        202: {"model": AcceptedJobResponse},
    },
)
async def calculate_differential_equation(
    request: DifferentialEquationRequest,
) -> JSONResponse:
    """
    Solves an ODE symbolically (sync 200 OK with automatic numerical fallback)
    or numerically via async background job submission (202 Accepted + polling).
    """
    payload = request.model_dump()

    if request.solution_type == "numerical":
        accepted = await job_manager.submit(
            calculator_id="signals.differential-equation",
            payload=payload,
        )
        return JSONResponse(status_code=202, content=accepted.model_dump())

    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="signals.differential-equation",
        payload=payload,
    )
    response = DifferentialEquationResponse(
        status="success",
        calculator="signals.differential-equation",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )
    return JSONResponse(status_code=200, content=response.model_dump())
