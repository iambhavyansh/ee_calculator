from fastapi import APIRouter
from backend.app.calculators.control.root_locus.schemas import RootLocusRequest, RootLocusResponse
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/control/root-locus", response_model=RootLocusResponse)
async def calculate_root_locus(request: RootLocusRequest) -> RootLocusResponse:
    """
    Computes root locus branches, asymptotes, breakaway/break-in points, and
    stability-boundary crossings for continuous and discrete SISO systems.
    Runs out-of-process in the terminable worker pool.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="control.root-locus",
        payload=payload,
    )

    return RootLocusResponse(
        status="success",
        calculator="control.root-locus",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )

