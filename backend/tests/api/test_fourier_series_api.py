from fastapi.testclient import TestClient


def test_fourier_series_in_discovery_catalog(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "signals.fourier-series" in calcs
    fs = calcs["signals.fourier-series"]
    assert fs["category"] == "signals"
    assert fs["endpoint"] == "/signals/fourier-series"
    assert fs["execution"] == "sync"


def test_fourier_series_api_piecewise_valid(client: TestClient):
    payload = {
        "input": {
            "type": "piecewise",
            "period": 2.0,
            "t_start": -1.0,
            "segments": [
                {"start": -1.0, "end": 0.0, "expression": "0"},
                {"start": 0.0, "end": 1.0, "expression": "1"},
            ],
        },
        "num_harmonics": 10,
        "num_plot_points": 400,
    }
    resp = client.post("/api/v1/signals/fourier-series", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["calculator"] == "signals.fourier-series"
    assert abs(data["results"]["a0"] - 0.5) < 1e-9
    assert len(data["results"]["an"]) == 10
    assert len(data["results"]["bn"]) == 10
    assert len(data["plots"]) == 2
    assert len(data["tables"]) == 1
    assert len(data["tables"][0]["rows"]) == 11


def test_fourier_series_api_max_harmonics_limit_exceeded(client: TestClient):
    payload = {
        "input": {"type": "preset", "preset": "square", "period": 2.0},
        "num_harmonics": 51,
    }
    resp = client.post("/api/v1/signals/fourier-series", json=payload)
    assert resp.status_code == 422
    data = resp.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    assert any(f["path"] == ["num_harmonics"] for f in data["error"]["fields"])


def test_fourier_series_api_validation_errors(client: TestClient):
    # Overlapping segments -> 422 VALIDATION_ERROR
    overlap = {
        "input": {
            "type": "piecewise",
            "period": 2.0,
            "t_start": 0.0,
            "segments": [
                {"start": 0.0, "end": 1.5, "expression": "1"},
                {"start": 1.0, "end": 2.0, "expression": "0"},
            ],
        }
    }
    r1 = client.post("/api/v1/signals/fourier-series", json=overlap)
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "VALIDATION_ERROR"

    # Out-of-period segment -> 422 VALIDATION_ERROR
    out_of_bounds = {
        "input": {
            "type": "piecewise",
            "period": 2.0,
            "t_start": 0.0,
            "segments": [{"start": 0.0, "end": 2.5, "expression": "1"}],
        }
    }
    r2 = client.post("/api/v1/signals/fourier-series", json=out_of_bounds)
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "VALIDATION_ERROR"

    # Scientific notation rejected -> 422 VALIDATION_ERROR
    sci_expr = {
        "input": {
            "type": "piecewise",
            "period": 2.0,
            "t_start": 0.0,
            "segments": [{"start": 0.0, "end": 2.0, "expression": "1e-3 * t"}],
        }
    }
    r3 = client.post("/api/v1/signals/fourier-series", json=sci_expr)
    assert r3.status_code == 422
    assert r3.json()["error"]["code"] == "VALIDATION_ERROR"

    # Impulse rejected inside piecewise -> 422 VALIDATION_ERROR
    imp_expr = {
        "input": {
            "type": "piecewise",
            "period": 2.0,
            "t_start": 0.0,
            "segments": [{"start": 0.0, "end": 2.0, "expression": "delta(t - 1)"}],
        }
    }
    r4 = client.post("/api/v1/signals/fourier-series", json=imp_expr)
    assert r4.status_code == 422
    assert r4.json()["error"]["code"] == "VALIDATION_ERROR"

    # Too many segments -> 422 LIMIT_EXCEEDED
    segs = [{"start": i * 0.1, "end": (i + 1) * 0.1, "expression": "1"} for i in range(21)]
    too_many_segs = {
        "input": {
            "type": "piecewise",
            "period": 5.0,
            "t_start": 0.0,
            "segments": segs,
        }
    }
    r5 = client.post("/api/v1/signals/fourier-series", json=too_many_segs)
    assert r5.status_code == 422
    assert r5.json()["error"]["code"] == "LIMIT_EXCEEDED"

