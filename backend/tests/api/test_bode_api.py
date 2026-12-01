from fastapi.testclient import TestClient


def test_bode_api_tf(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 2.0, 1.0],
        },
        "num_points": 100,
    }
    response = client.post("/api/v1/control/bode", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["calculator"] == "control.bode"
    assert "results" in data
    assert "plots" in data
    assert "tables" in data
    assert "warnings" in data
    assert len(data["plots"]) == 1

    plot = data["plots"][0]
    assert plot["id"] == "bode"
    assert plot["type"] == "bode"
    assert "frequency" in plot["data"]
    assert "magnitude_db" in plot["data"]
    assert "phase_deg" in plot["data"]
    assert len(plot["data"]["frequency"]) == 100


def test_bode_api_ss(client: TestClient):
    payload = {
        "system": {
            "type": "ss",
            "A": [[-2.0]],
            "B": [[1.0]],
            "C": [[1.0]],
            "D": [[0.0]],
        },
    }
    response = client.post("/api/v1/control/bode", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["calculator"] == "control.bode"
    assert data["results"]["is_stable"] is True


def test_bode_api_invalid_frequency_range(client: TestClient):
    # omega_end <= omega_start
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
        "omega_start": 10.0,
        "omega_end": 5.0,
    }
    response = client.post("/api/v1/control/bode", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"


def test_bode_api_limit_exceeded(client: TestClient):
    # num_points > 10000 limit
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
        "num_points": 20000,
    }
    response = client.post("/api/v1/control/bode", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    assert any(f["code"] == "LIMIT_EXCEEDED" for f in data["error"].get("fields", []))


def test_bode_in_discovery(client: TestClient):
    response = client.get("/api/v1/calculators")
    assert response.status_code == 200
    data = response.json()
    calc_ids = [c["id"] for c in data["calculators"]]
    assert "control.bode" in calc_ids
    bode_meta = next(c for c in data["calculators"] if c["id"] == "control.bode")
    assert bode_meta["name"] == "Bode Plot"
    assert bode_meta["endpoint"] == "/control/bode"

