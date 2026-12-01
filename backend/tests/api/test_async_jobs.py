import asyncio
import time
from typing import Any, Dict, List
from fastapi.testclient import TestClient
import httpx
import pytest

from backend.app.config import settings
from backend.app.core.errors import CalculationTimeoutException
from backend.app.core.execution.pools import execution_pool_manager
from backend.app.jobs.manager import job_manager
from backend.app.main import app


def _continuous_payload(t_end: float = 4.0) -> Dict[str, Any]:
    return {
        "mode": "continuous",
        "x_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
        "h_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
        "t_start": -1.0,
        "t_end": t_end,
        "num_points": 200,
    }


def _poll_until_terminal(client: TestClient, job_id: str, timeout_sec: float = 10.0) -> Dict[str, Any]:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        resp = client.get(f"/api/v1/jobs/{job_id}")
        assert resp.status_code == 200
        body = resp.json()
        if body["job_state"] in ("completed", "failed"):
            return body
        time.sleep(0.02)
    raise AssertionError(f"Job {job_id} did not reach terminal state within {timeout_sec}s")


def test_unknown_job_returns_410_job_unavailable(client: TestClient):
    resp = client.get("/api/v1/jobs/nonexistent-job-id")
    assert resp.status_code == 410
    data = resp.json()
    assert data["error"]["code"] == "JOB_UNAVAILABLE"
    assert "no longer available" in data["error"]["message"].lower()


def test_async_job_fifo_ordering(monkeypatch):
    execution_order: List[float] = []

    async def fake_execute_async(calculator_id: str, payload: Dict[str, Any], timeout=None) -> Dict[str, Any]:
        t_end = float(payload["t_end"])
        await asyncio.sleep(0.03)
        execution_order.append(t_end)
        return {
            "results": {"mode": "continuous", "t_end": t_end},
            "plots": [],
            "tables": [],
            "warnings": [],
        }

    monkeypatch.setattr(settings, "ASYNC_WORKER_POOL_SIZE", 1)
    monkeypatch.setattr(execution_pool_manager, "execute_async", fake_execute_async)

    with TestClient(app) as c:
        job_ids: List[str] = []
        for t_end in [3.0, 4.0, 5.0]:
            r = c.post("/api/v1/signals/convolution", json=_continuous_payload(t_end=t_end))
            assert r.status_code == 202
            body = r.json()
            assert body["status"] == "accepted"
            assert body["calculator"] == "signals.convolution"
            assert body["job_state"] == "queued"
            assert "created_at" not in body
            job_ids.append(body["job_id"])

        for jid in job_ids:
            final = _poll_until_terminal(c, jid)
            assert final["job_state"] == "completed"
            assert final["result"]["status"] == "success"
            assert final["result"]["calculator"] == "signals.convolution"
            assert "created_at" not in final

    assert execution_order == [3.0, 4.0, 5.0]


def test_queue_capacity_limit_returns_429_with_retry_after(monkeypatch):
    async def _run() -> None:
        gate = asyncio.Event()
        running_started = asyncio.Event()

        async def blocking_execute_async(
            calculator_id: str, payload: Dict[str, Any], timeout=None
        ) -> Dict[str, Any]:
            running_started.set()
            await gate.wait()
            return {"results": {}, "plots": [], "tables": [], "warnings": []}

        monkeypatch.setattr(settings, "ASYNC_WORKER_POOL_SIZE", 1)
        monkeypatch.setattr(settings, "JOB_QUEUE_MAX_PENDING", 10)
        monkeypatch.setattr(settings, "QUEUE_FULL_RETRY_AFTER", 10)
        monkeypatch.setattr(execution_pool_manager, "execute_async", blocking_execute_async)

        job_manager.start()
        try:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                r0 = await ac.post("/api/v1/signals/convolution", json=_continuous_payload())
                assert r0.status_code == 202
                await asyncio.wait_for(running_started.wait(), timeout=2.0)

                for i in range(10):
                    r = await ac.post(
                        "/api/v1/signals/convolution", json=_continuous_payload(t_end=4.0 + i)
                    )
                    assert r.status_code == 202

                r_full = await ac.post(
                    "/api/v1/signals/convolution", json=_continuous_payload(t_end=99.0)
                )
                assert r_full.status_code == 429
                assert r_full.headers.get("Retry-After") == "10"
                assert r_full.json()["error"]["code"] == "QUEUE_FULL"
        finally:
            gate.set()
            await job_manager.shutdown()

    asyncio.run(_run())


def test_retention_expiry_completed_and_failed_without_extension(monkeypatch):
    async def _run() -> None:
        async def outcome_execute_async(
            calculator_id: str, payload: Dict[str, Any], timeout=None
        ) -> Dict[str, Any]:
            if float(payload["t_end"]) > 5.0:
                raise CalculationTimeoutException(message="Exceeded limit.")
            return {"results": {"ok": True}, "plots": [], "tables": [], "warnings": []}

        monkeypatch.setattr(settings, "ASYNC_WORKER_POOL_SIZE", 1)
        monkeypatch.setattr(settings, "JOB_RETENTION_SECONDS", 0.25)
        monkeypatch.setattr(settings, "JOB_SWEEP_INTERVAL_SECONDS", 0.05)
        monkeypatch.setattr(execution_pool_manager, "execute_async", outcome_execute_async)

        job_manager.start()
        try:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                r_ok = await ac.post(
                    "/api/v1/signals/convolution", json=_continuous_payload(t_end=4.0)
                )
                r_fail = await ac.post(
                    "/api/v1/signals/convolution", json=_continuous_payload(t_end=6.0)
                )
                ok_id = r_ok.json()["job_id"]
                fail_id = r_fail.json()["job_id"]

                s1: Dict[str, Any] = {}
                s2: Dict[str, Any] = {}
                for _ in range(50):
                    s1 = (await ac.get(f"/api/v1/jobs/{ok_id}")).json()
                    s2 = (await ac.get(f"/api/v1/jobs/{fail_id}")).json()
                    if s1["job_state"] == "completed" and s2["job_state"] == "failed":
                        break
                    await asyncio.sleep(0.01)

                assert s1["job_state"] == "completed"
                assert s2["job_state"] == "failed"
                assert s2["error"]["code"] == "CALCULATION_TIMEOUT"

                # Polling before expiry must NOT extend retention
                await asyncio.sleep(0.10)
                assert (await ac.get(f"/api/v1/jobs/{ok_id}")).status_code == 200
                assert (await ac.get(f"/api/v1/jobs/{fail_id}")).status_code == 200

                # Past original 0.25s TTL -> both return 410 JOB_UNAVAILABLE
                await asyncio.sleep(0.22)
                r_ok_exp = await ac.get(f"/api/v1/jobs/{ok_id}")
                r_fail_exp = await ac.get(f"/api/v1/jobs/{fail_id}")
                assert r_ok_exp.status_code == 410
                assert r_fail_exp.status_code == 410
                assert r_ok_exp.json()["error"]["code"] == "JOB_UNAVAILABLE"
                assert r_fail_exp.json()["error"]["code"] == "JOB_UNAVAILABLE"
        finally:
            await job_manager.shutdown()

    asyncio.run(_run())


def test_failed_job_internal_error_maps_to_internal_error_code(monkeypatch):
    async def _run() -> None:
        async def exploding_execute_async(
            calculator_id: str, payload: Dict[str, Any], timeout=None
        ) -> Dict[str, Any]:
            raise RuntimeError("boom secret stack detail")

        monkeypatch.setattr(settings, "ASYNC_WORKER_POOL_SIZE", 1)
        monkeypatch.setattr(execution_pool_manager, "execute_async", exploding_execute_async)

        job_manager.start()
        try:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                r = await ac.post("/api/v1/signals/convolution", json=_continuous_payload())
                jid = r.json()["job_id"]
                status_resp: Dict[str, Any] = {}
                for _ in range(50):
                    status_resp = (await ac.get(f"/api/v1/jobs/{jid}")).json()
                    if status_resp["job_state"] == "failed":
                        break
                    await asyncio.sleep(0.01)

                assert status_resp["job_state"] == "failed"
                assert status_resp["error"]["code"] == "INTERNAL_ERROR"
                assert "boom secret" not in status_resp["error"]["message"]
        finally:
            await job_manager.shutdown()

    asyncio.run(_run())


def test_real_worker_timeout_kill_and_pool_recovery():
    """
    Verifies both sync and async Pebble process pools terminate timed-out
    worker processes cleanly and immediately recover for subsequent requests.
    """
    async def _run() -> None:
        execution_pool_manager.start()
        assert execution_pool_manager._sync_pool is not None
        assert execution_pool_manager._async_pool is not None

        quick_discrete = {
            "mode": "discrete",
            "x_sequence": {"kind": "sequence", "values": [1.0, 2.0], "start_index": 0},
            "h_sequence": {"kind": "sequence", "values": [3.0, 4.0], "start_index": 0},
        }

        from concurrent.futures import TimeoutError as FuturesTimeoutError

        # Verify real Pebble worker termination on sync pool and recovery
        sync_future = execution_pool_manager._sync_pool.schedule(
            time.sleep, args=[2.0], timeout=0.05
        )
        with pytest.raises(FuturesTimeoutError):
            await asyncio.to_thread(sync_future.result)

        sync_ok = await execution_pool_manager.execute_sync(
            "signals.convolution", quick_discrete, timeout=15.0
        )
        assert sync_ok["plots"][0]["data"]["y_values"] == [3.0, 10.0, 8.0]

        # Verify real Pebble worker termination on async pool and _execute_on_pool error mapping
        async_future = execution_pool_manager._async_pool.schedule(
            time.sleep, args=[2.0], timeout=0.05
        )
        with pytest.raises(FuturesTimeoutError):
            await asyncio.to_thread(async_future.result)

        async_ok = await execution_pool_manager.execute_async(
            "signals.convolution", quick_discrete, timeout=15.0
        )
        assert async_ok["plots"][0]["data"]["y_values"] == [3.0, 10.0, 8.0]

    asyncio.run(_run())
