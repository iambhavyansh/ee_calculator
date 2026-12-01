from fastapi import APIRouter

from backend.app.jobs.manager import job_manager
from backend.app.jobs.models import JobStatusResponse

router = APIRouter(tags=["Jobs"])


@router.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse,
    response_model_exclude_none=True,
)
async def get_job_status(job_id: str) -> JobStatusResponse:
    """Poll the status or retrieve the final result of an asynchronous job."""
    return job_manager.get_job(job_id)

