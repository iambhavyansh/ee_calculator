from fastapi import APIRouter
from backend.app.calculators.control.state_space_to_transfer_function.schemas import (
    StateSpaceToTfRequest,
    StateSpaceToTfResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post(
    "/control/state-space-to-transfer-function",
    response_model=StateSpaceToTfResponse,
)
async def calculate_ss_to_tf(request: StateSpaceToTfRequest) -> StateSpaceToTfResponse:
    """
    Converts a SISO state-space model (A, B, C, D) to minimal transfer function form
    with hidden-mode cancellation warnings. Runs out-of-process in the worker pool.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="control.state-space-to-transfer-function",
        payload=payload,
    )

    return StateSpaceToTfResponse(
        status="success",
        calculator="control.state-space-to-transfer-function",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

