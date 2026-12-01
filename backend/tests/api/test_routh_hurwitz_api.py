from fastapi.testclient import TestClient


def test_routh_hurwitz_api_tf(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 2.0, 3.0, 6.0],
        },
        "characteristic_target": "denominator",
    }
    response = client.post("/api/v1/control/routh-hurwitz", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["calculator"] == "control.routh-hurwitz"
    assert data["results"]["stability_status"] == "marginally_stable"
    assert data["results"]["jw_root_count"] == 2
    assert data["plots"] == []
    assert len(data["tables"]) == 1
    assert data["tables"][0]["id"] == "routh-array"


def test_routh_hurwitz_api_ss(client: TestClient):
    payload = {
        "system": {
            "type": "ss",
            "A": [[0.0, 1.0], [-2.0, -3.0]],
            "B": [[0.0], [1.0]],
            "C": [[1.0, 0.0]],
            "D": [[0.0]],
        },
    }
    response = client.post("/api/v1/control/routh-hurwitz", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["results"]["stability_status"] == "stable"
    assert data["results"]["lhp_root_count"] == 2


def test_routh_hurwitz_api_discrete_rejected_422(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [0.2],
            "denominator": [1.0, -0.8],
            "dt": 0.1,
        }
    }
    response = client.post("/api/v1/control/routh-hurwitz", json=payload)
    assert response.status_code == 422

    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert any(f["path"] == ["system", "dt"] for f in data["error"]["fields"])


def test_routh_hurwitz_api_limit_exceeded(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0] * 35,
        }
    }
    response = client.post("/api/v1/control/routh-hurwitz", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    assert data["error"]["fields"][0]["path"] == ["system", "denominator"]


def test_routh_hurwitz_api_closed_loop_zero_poly_rejected(client: TestClient):
    # D(s) + N(s) = (s + 1) + (-s - 1) = 0 -> 422 VALIDATION_ERROR
    payload = {
        "system": {
            "type": "tf",
            "numerator": [-1.0, -1.0],
            "denominator": [1.0, 1.0],
        },
        "characteristic_target": "closed_loop",
    }
    response = client.post("/api/v1/control/routh-hurwitz", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_routh_hurwitz_in_discovery(client: TestClient):
    response = client.get("/api/v1/calculators")
    assert response.status_code == 200
    data = response.json()
    calc_ids = [c["id"] for c in data["calculators"]]
    assert "control.routh-hurwitz" in calc_ids
    meta = next(c for c in data["calculators"] if c["id"] == "control.routh-hurwitz")
    assert meta["name"] == "Routh-Hurwitz Stability"
    assert meta["endpoint"] == "/control/routh-hurwitz"
    assert meta["execution"] == "sync"

