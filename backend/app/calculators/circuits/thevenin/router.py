from fastapi import APIRouter

from backend.app.calculators.circuits.thevenin.schemas import (
    TheveninRequest,
    TheveninResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/circuits/thevenin", response_model=TheveninResponse)
async def calculate_thevenin(request: TheveninRequest) -> TheveninResponse:
    """
    Computes Thevenin equivalent voltage, impedance, Norton current, maximum power
    transfer, and optional load operating point synchronously.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="circuits.thevenin",
        payload=payload,
    )

    return TheveninResponse(
        status="success",
        calculator="circuits.thevenin",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )
