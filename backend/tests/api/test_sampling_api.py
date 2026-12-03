from fastapi.testclient import TestClient


def test_sampling_in_discovery_catalog(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "signals.sampling" in calcs
    s = calcs["signals.sampling"]
    assert s["category"] == "signals"
    assert s["endpoint"] == "/signals/sampling"
    assert s["execution"] == "sync"


def test_sampling_api_indeterminate_returns_200_omitting_nyquist(client: TestClient):
    resp = client.post(
        "/api/v1/signals/sampling",
        json={
            "signal": {"kind": "expression", "expression": "exp(-t**2)"},
            "sampling_rate_hz": 10.0,
            "t_start": -2.0,
            "t_end": 2.0,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["results"]["nyquist_rate_hz"] is None
    assert data["results"]["min_sampling_freq_hz"] is None
    assert data["results"]["rate_status"] == "indeterminate"
    assert len(data["plots"]) == 1
    assert any(w["code"] == "FREQUENCY_CONTENT_INDETERMINATE" for w in data["warnings"])


def test_sampling_api_validation_and_limits(client: TestClient):
    # Too many samples over window -> LIMIT_EXCEEDED
    r1 = client.post(
        "/api/v1/signals/sampling",
        json={
            "signal": {"kind": "expression", "expression": "sin(2*pi*10*t)"},
            "sampling_rate_hz": 1000.0,
            "t_start": 0.0,
            "t_end": 5.0,
        },
    )
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "LIMIT_EXCEEDED"

    # Sampling rate <= 0 -> VALIDATION_ERROR
    r2 = client.post(
        "/api/v1/signals/sampling",
        json={
            "signal": {"kind": "expression", "expression": "sin(2*pi*10*t)"},
            "sampling_rate_hz": 0.0,
        },
    )
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "VALIDATION_ERROR"

    # Impulse rejected
    r3 = client.post(
        "/api/v1/signals/sampling",
        json={
            "signal": {"kind": "expression", "expression": "delta(t)"},
            "sampling_rate_hz": 50.0,
        },
    )
    assert r3.status_code == 422
    assert r3.json()["error"]["code"] == "VALIDATION_ERROR"
