import time
from fastapi.testclient import TestClient


def test_convolution_in_catalog_with_mode_execution(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "signals.convolution" in calcs
    conv = calcs["signals.convolution"]
    assert conv["category"] == "signals"
    assert conv["endpoint"] == "/signals/convolution"
    assert conv["mode_field"] == "mode"
    modes = {m["id"]: m["execution"] for m in conv["modes"]}
    assert modes == {"continuous": "async", "discrete": "sync"}


def test_discrete_convolution_api_sync_200(client: TestClient):
    payload = {
        "mode": "discrete",
        "x_sequence": {"kind": "sequence", "values": [1.0, 2.0, 3.0], "start_index": 0},
        "h_sequence": {"kind": "sequence", "values": [0.5, 0.5], "start_index": -1},
    }
    resp = client.post("/api/v1/signals/convolution", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["calculator"] == "signals.convolution"
    assert data["results"]["y_start_index"] == -1
    assert data["plots"][0]["type"] == "convolution"
    assert data["plots"][0]["data"]["y_values"] == [0.5, 1.5, 2.5, 1.5]


def test_continuous_convolution_api_async_202_and_poll(client: TestClient):
    payload = {
        "mode": "continuous",
        "x_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
        "h_signal": {"kind": "preset", "preset": "exp_decay", "amplitude": 1.0, "shift": 0.0, "decay": 1.0},
        "t_start": -1.0,
        "t_end": 5.0,
        "num_points": 200,
    }
    resp = client.post("/api/v1/signals/convolution", json=payload)
    assert resp.status_code == 202
    accepted = resp.json()
    assert accepted["status"] == "accepted"
    assert accepted["calculator"] == "signals.convolution"
    assert accepted["job_state"] == "queued"
    job_id = accepted["job_id"]

    final = None
    for _ in range(300):
        poll = client.get(f"/api/v1/jobs/{job_id}")
        assert poll.status_code == 200
        body = poll.json()
        if body["job_state"] == "completed":
            final = body
            break
        assert body["job_state"] in ("queued", "running")
        time.sleep(0.02)

    assert final is not None
    assert final["result"]["status"] == "success"
    assert final["result"]["calculator"] == "signals.convolution"
    assert final["result"]["plots"][0]["type"] == "convolution"


def test_convolution_validation_errors_rejected_before_queueing(client: TestClient):
    # Invalid symbol 'z' in continuous expression -> 422 VALIDATION_ERROR
    bad_expr = {
        "mode": "continuous",
        "x_signal": {"kind": "expression", "expression": "sin(z)"},
        "h_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
    }
    r1 = client.post("/api/v1/signals/convolution", json=bad_expr)
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "VALIDATION_ERROR"

    # Scientific notation rejected -> 422 VALIDATION_ERROR
    sci_expr = {
        "mode": "continuous",
        "x_signal": {"kind": "expression", "expression": "1e-3 * rect(t)"},
        "h_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
    }
    r2 = client.post("/api/v1/signals/convolution", json=sci_expr)
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "VALIDATION_ERROR"

    # Exceeding num_points limit -> 422 LIMIT_EXCEEDED
    too_many_points = {
        "mode": "continuous",
        "x_signal": {"kind": "preset", "preset": "rect"},
        "h_signal": {"kind": "preset", "preset": "rect"},
        "num_points": 50000,
    }
    r3 = client.post("/api/v1/signals/convolution", json=too_many_points)
    assert r3.status_code == 422
    assert r3.json()["error"]["code"] == "LIMIT_EXCEEDED"
    assert any(f["path"] == ["num_points"] for f in r3.json()["error"]["fields"])

    # Discrete sequence length > 1000 -> 422 LIMIT_EXCEEDED
    too_long_seq = {
        "mode": "discrete",
        "x_sequence": {"kind": "sequence", "values": [1.0] * 1005, "start_index": 0},
        "h_sequence": {"kind": "sequence", "values": [1.0], "start_index": 0},
    }
    r4 = client.post("/api/v1/signals/convolution", json=too_long_seq)
    assert r4.status_code == 422
    assert r4.json()["error"]["code"] == "LIMIT_EXCEEDED"
