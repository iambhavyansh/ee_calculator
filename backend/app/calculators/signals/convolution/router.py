from fastapi import APIRouter
from fastapi.responses import JSONResponse

from backend.app.calculators.signals.convolution.schemas import (
    ConvolutionRequest,
    ConvolutionResponse,
)
from backend.app.core.execution.pools import execution_pool_manager
from backend.app.jobs.manager import job_manager
from backend.app.jobs.models import AcceptedJobResponse

router = APIRouter()


@router.post(
    "/signals/convolution",
    responses={
        200: {"model": ConvolutionResponse},
        202: {"model": AcceptedJobResponse},
    },
)
async def calculate_convolution(request: ConvolutionRequest) -> JSONResponse:
    """
    Computes continuous-time (async 202) or discrete-time (sync 200)
    linear convolution y = x * h.
    """
    payload = request.model_dump()

    if request.mode == "continuous":
        accepted = await job_manager.submit(
            calculator_id="signals.convolution",
            payload=payload,
        )
        return JSONResponse(status_code=202, content=accepted.model_dump())

    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="signals.convolution",
        payload=payload,
    )
    response = ConvolutionResponse(
        status="success",
        calculator="signals.convolution",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )
    return JSONResponse(status_code=200, content=response.model_dump())

