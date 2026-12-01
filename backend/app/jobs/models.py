from dataclasses import dataclass
from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel

JobState = Literal["queued", "running", "completed", "failed"]


class JobErrorDetail(BaseModel):
    code: str
    message: str


class AcceptedJobResponse(BaseModel):
    """Contract §5.2 async job submission acknowledgement."""

    status: Literal["accepted"] = "accepted"
    calculator: str
    job_id: str
    job_state: Literal["queued"] = "queued"


class JobStatusResponse(BaseModel):
    """Contract §5.3 job polling response."""

    job_id: str
    job_state: JobState
    result: Optional[Dict[str, Any]] = None
    error: Optional[JobErrorDetail] = None


@dataclass
class JobRecord:
    """Internal in-memory async job state record (timestamps never exposed)."""

    job_id: str
    calculator: str
    payload: Dict[str, Any]
    job_state: JobState = "queued"
    result: Optional[Dict[str, Any]] = None
    error: Optional[JobErrorDetail] = None
    expires_at: Optional[float] = None

