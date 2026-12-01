import asyncio
from collections import deque
import logging
import time
from typing import Any, Deque, Dict, List, Optional
import uuid
from fastapi import HTTPException, status

from backend.app.config import settings
from backend.app.core.errors import CalculatorException
from backend.app.core.execution.pools import execution_pool_manager
from backend.app.jobs.models import (
    AcceptedJobResponse,
    JobErrorDetail,
    JobRecord,
    JobStatusResponse,
)

logger = logging.getLogger(__name__)


class JobManager:
    """
    In-memory async job manager implementing Contract §5:
    - Strict FIFO pending queue capped at settings.JOB_QUEUE_MAX_PENDING
    - Fixed retention for completed & failed jobs without extending expiry on access
    - Dispatches to isolated async worker pool via ExecutionPoolManager
    """

    def __init__(self) -> None:
        self._jobs: Dict[str, JobRecord] = {}
        self._queue: Deque[str] = deque()
        self._condition: Optional[asyncio.Condition] = None
        self._workers: List[asyncio.Task[None]] = []
        self._sweep_task: Optional[asyncio.Task[None]] = None
        self._running: bool = False
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def _ensure_started(self) -> None:
        loop = asyncio.get_running_loop()
        if self._running and self._loop is loop:
            return
        if self._loop is not None and self._loop is not loop:
            # Reset stale references from a previously closed event loop in tests
            self._workers.clear()
            self._sweep_task = None
            self._condition = None
            self._running = False
        self.start()

    def start(self) -> None:
        """Starts background async worker tasks and retention sweeper."""
        if self._running:
            return
        self._loop = asyncio.get_running_loop()
        self._condition = asyncio.Condition()
        self._running = True

        worker_count = max(1, int(settings.ASYNC_WORKER_POOL_SIZE))
        self._workers = [
            asyncio.create_task(self._worker_loop(idx), name=f"async-job-worker-{idx}")
            for idx in range(worker_count)
        ]
        self._sweep_task = asyncio.create_task(self._sweep_loop(), name="async-job-sweeper")
        logger.info("JobManager started with %d async dispatch workers", worker_count)

    async def shutdown(self) -> None:
        """Stops background worker tasks and clears job state cleanly."""
        if not self._running:
            return
        self._running = False
        if self._condition is not None:
            async with self._condition:
                self._condition.notify_all()

        tasks: List[asyncio.Task[None]] = list(self._workers)
        if self._sweep_task is not None:
            tasks.append(self._sweep_task)

        for task in tasks:
            task.cancel()

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        self._workers.clear()
        self._sweep_task = None
        self._jobs.clear()
        self._queue.clear()
        self._condition = None
        self._loop = None
        logger.info("JobManager stopped")

    def _sweep_expired_unlocked(self, now: Optional[float] = None) -> None:
        current = time.monotonic() if now is None else now
        expired_ids = [
            job_id
            for job_id, rec in self._jobs.items()
            if rec.expires_at is not None and current >= rec.expires_at
        ]
        for job_id in expired_ids:
            self._jobs.pop(job_id, None)

    async def submit(self, calculator_id: str, payload: Dict[str, Any]) -> AcceptedJobResponse:
        """Admits a calculation job atomically into the FIFO queue or raises 429."""
        self._ensure_started()
        assert self._condition is not None

        async with self._condition:
            self._sweep_expired_unlocked()
            max_pending = int(settings.JOB_QUEUE_MAX_PENDING)
            if len(self._queue) >= max_pending:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="The server is busy. Try again in a moment.",
                    headers={"Retry-After": str(settings.QUEUE_FULL_RETRY_AFTER)},
                )

            job_id = str(uuid.uuid4())
            self._jobs[job_id] = JobRecord(
                job_id=job_id,
                calculator=calculator_id,
                payload=payload,
                job_state="queued",
            )
            self._queue.append(job_id)
            self._condition.notify(1)

            return AcceptedJobResponse(
                status="accepted",
                calculator=calculator_id,
                job_id=job_id,
                job_state="queued",
            )

    def get_job(self, job_id: str) -> JobStatusResponse:
        """Returns current job status without extending its retention expiry."""
        record = self._jobs.get(job_id)
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="This calculation result is no longer available.",
            )

        if record.expires_at is not None and time.monotonic() >= record.expires_at:
            self._jobs.pop(job_id, None)
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="This calculation result is no longer available.",
            )

        return JobStatusResponse(
            job_id=record.job_id,
            job_state=record.job_state,
            result=record.result,
            error=record.error,
        )

    async def _worker_loop(self, worker_idx: int) -> None:
        while self._running:
            assert self._condition is not None
            job_id: Optional[str] = None

            try:
                async with self._condition:
                    while self._running and not self._queue:
                        await self._condition.wait()

                    if not self._running:
                        break

                    job_id = self._queue.popleft()
                    record = self._jobs.get(job_id)
                    if record is None:
                        continue
                    record.job_state = "running"

                # Execute on isolated terminable async worker pool (timeout starts now)
                raw_output = await execution_pool_manager.execute_async(
                    record.calculator,
                    record.payload,
                )
                if (
                    isinstance(raw_output, dict)
                    and raw_output.get("status") == "success"
                    and "results" in raw_output
                ):
                    record.result = raw_output
                else:
                    record.result = {
                        "status": "success",
                        "calculator": record.calculator,
                        "results": raw_output.get("results", {}),
                        "plots": raw_output.get("plots", []),
                        "tables": raw_output.get("tables", []),
                        "warnings": raw_output.get("warnings", []),
                    }
                record.job_state = "completed"
                record.expires_at = time.monotonic() + float(settings.JOB_RETENTION_SECONDS)
            except asyncio.CancelledError:
                break
            except CalculatorException as exc:
                if job_id and job_id in self._jobs:
                    record = self._jobs[job_id]
                    record.error = JobErrorDetail(code=exc.code, message=exc.message)
                    record.job_state = "failed"
                    record.expires_at = time.monotonic() + float(settings.JOB_RETENTION_SECONDS)
            except Exception as exc:
                logger.exception("Async worker %d failed job %s: %s", worker_idx, job_id, exc)
                if job_id and job_id in self._jobs:
                    record = self._jobs[job_id]
                    record.error = JobErrorDetail(
                        code="INTERNAL_ERROR",
                        message="An unexpected error occurred during calculation.",
                    )
                    record.job_state = "failed"
                    record.expires_at = time.monotonic() + float(settings.JOB_RETENTION_SECONDS)

    async def _sweep_loop(self) -> None:
        while self._running:
            try:
                interval = max(0.05, float(settings.JOB_SWEEP_INTERVAL_SECONDS))
                await asyncio.sleep(interval)
                if self._condition is not None:
                    async with self._condition:
                        self._sweep_expired_unlocked()
            except asyncio.CancelledError:
                break


job_manager = JobManager()
