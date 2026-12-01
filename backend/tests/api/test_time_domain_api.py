from fastapi.testclient import TestClient


def test_time_domain_api_step_tf(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [25.0],
            "denominator": [1.0, 4.0, 25.0],
        },
        "input_signal": {"type": "step", "amplitude": 1.0},
        "t_start": 0.0,
        "t_end": 4.0,
        "num_points": 200,
    }
    response = client.post("/api/v1/control/time-domain", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["calculator"] == "control.time-domain"
    assert data["results"]["is_stable"] is True
    assert data["results"]["metrics"]["overshoot_pct"] > 20.0
    assert len(data["plots"]) == 1
    assert data["plots"][0]["id"] == "time-response"
    assert data["plots"][0]["type"] == "time_response"
    assert len(data["plots"][0]["data"]["time"]) == 200


def test_time_domain_api_ss_with_initial_state(client: TestClient):
    payload = {
        "system": {
            "type": "ss",
            "A": [[-2.0]],
            "B": [[1.0]],
            "C": [[1.0]],
            "D": [[0.0]],
        },
        "input_signal": {"type": "step", "amplitude": 0.0},
        "initial_state": [2.5],
        "t_end": 3.0,
        "num_points": 50,
    }
    response = client.post("/api/v1/control/time-domain", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert abs(data["plots"][0]["data"]["response"][0] - 2.5) < 1e-5


def test_time_domain_api_initial_state_rejected_for_tf(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
        "initial_state": [1.0],
    }
    response = client.post("/api/v1/control/time-domain", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert any(f["path"] == ["initial_state"] for f in data["error"]["fields"])


def test_time_domain_api_expression_scientific_notation_rejected(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
        "input_signal": {"type": "expression", "expression": "2e3 * sin(t)"},
    }
    response = client.post("/api/v1/control/time-domain", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert any(f["path"] == ["input_signal", "expression"] for f in data["error"]["fields"])


def test_time_domain_api_limit_exceeded(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
        "input_signal": {"type": "expression", "expression": "1 + " * 200 + "1"},
        "num_points": 6000,
    }
    response = client.post("/api/v1/control/time-domain", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    paths = [f["path"] for f in data["error"]["fields"]]
    assert ["num_points"] in paths
    assert ["input_signal", "expression"] in paths


def test_time_domain_in_discovery(client: TestClient):
    response = client.get("/api/v1/calculators")
    assert response.status_code == 200
    data = response.json()
    calc_ids = [c["id"] for c in data["calculators"]]
    assert "control.time-domain" in calc_ids
    meta = next(c for c in data["calculators"] if c["id"] == "control.time-domain")
    assert meta["name"] == "Time-Domain Response"
    assert meta["endpoint"] == "/control/time-domain"
    assert meta["execution"] == "sync"

