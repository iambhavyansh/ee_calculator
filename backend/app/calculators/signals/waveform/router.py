from fastapi import APIRouter

from backend.app.calculators.signals.waveform.schemas import (
    WaveformRequest,
    WaveformResponse,
)
from backend.app.core.execution.pools import execution_pool_manager

router = APIRouter()


@router.post("/signals/waveform", response_model=WaveformResponse)
async def calculate_waveform(request: WaveformRequest) -> WaveformResponse:
    """
    Generates standard EE waveforms (periodic, pulse/test, rectified, three-phase)
    and computes waveform metrics synchronously.
    """
    payload = request.model_dump()
    raw_output = await execution_pool_manager.execute_sync(
        calculator_id="signals.waveform",
        payload=payload,
    )

    return WaveformResponse(
        status="success",
        calculator="signals.waveform",
        results=raw_output["results"],
        plots=raw_output.get("plots", []),
        tables=raw_output.get("tables", []),
        warnings=raw_output.get("warnings", []),
    )
