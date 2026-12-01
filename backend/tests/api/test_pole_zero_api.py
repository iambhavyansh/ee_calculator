from fastapi.testclient import TestClient


def test_pole_zero_api_tf(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0, 2.0],
            "denominator": [1.0, 4.0, 13.0],
        }
    }
    response = client.post("/api/v1/control/pole-zero", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["calculator"] == "control.pole-zero"
    assert data["results"]["stability_status"] == "stable"
    assert data["results"]["is_stable"] is True
    assert data["results"]["num_poles"] == 2
    assert data["results"]["num_zeros"] == 1

    assert len(data["plots"]) == 1
    plot = data["plots"][0]
    assert plot["id"] == "pole-zero"
    assert plot["type"] == "pole_zero"
    assert plot["data"]["domain"] == "continuous"
    assert len(plot["data"]["poles"]) == 2
    assert len(plot["data"]["zeros"]) == 1

    assert len(data["tables"]) == 1
    assert data["tables"][0]["id"] == "pole-zero-summary"


def test_pole_zero_api_ss_with_hidden_mode(client: TestClient):
    payload = {
        "system": {
            "type": "ss",
            "A": [[-1.0, 0.0], [0.0, -3.0]],
            "B": [[1.0], [0.0]],
            "C": [[1.0, 1.0]],
            "D": [[0.0]],
        }
    }
    response = client.post("/api/v1/control/pole-zero", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["results"]["num_poles"] == 1
    assert any(w["code"] == "HIDDEN_MODES_CANCELLED" for w in data["warnings"])


def test_pole_zero_api_zero_denominator_validation_error(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [0.0, 0.0],
        }
    }
    response = client.post("/api/v1/control/pole-zero", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"


def test_pole_zero_api_tf_limit_exceeded(client: TestClient):
    # More than 50 polynomial coefficients -> 422 LIMIT_EXCEEDED
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0] * 55,
            "denominator": [1.0] * 55,
        }
    }
    response = client.post("/api/v1/control/pole-zero", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    paths = [f["path"] for f in data["error"]["fields"]]
    assert ["system", "numerator"] in paths
    assert ["system", "denominator"] in paths


def test_pole_zero_api_ss_limit_exceeded(client: TestClient):
    # Order n=21 > 20 -> 422 LIMIT_EXCEEDED
    n = 21
    A = [[0.0] * n for _ in range(n)]
    B = [[0.0] for _ in range(n)]
    C = [[0.0] * n]
    D = [[0.0]]
    payload = {
        "system": {
            "type": "ss",
            "A": A,
            "B": B,
            "C": C,
            "D": D,
        }
    }
    response = client.post("/api/v1/control/pole-zero", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    assert data["error"]["fields"][0]["path"] == ["system", "A"]


def test_pole_zero_in_discovery(client: TestClient):
    response = client.get("/api/v1/calculators")
    assert response.status_code == 200
    data = response.json()
    calc_ids = [c["id"] for c in data["calculators"]]
    assert "control.pole-zero" in calc_ids
    meta = next(c for c in data["calculators"] if c["id"] == "control.pole-zero")
    assert meta["name"] == "Pole-Zero Plot"
    assert meta["endpoint"] == "/control/pole-zero"
    assert meta["execution"] == "sync"

