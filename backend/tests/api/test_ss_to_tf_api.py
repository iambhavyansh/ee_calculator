from fastapi.testclient import TestClient


def test_ss_to_tf_api_valid_continuous(client: TestClient):
    payload = {
        "system": {
            "type": "ss",
            "A": [[0.0, 1.0], [-2.0, -3.0]],
            "B": [[0.0], [1.0]],
            "C": [[1.0, 0.0]],
            "D": [[0.0]],
        }
    }
    response = client.post("/api/v1/control/state-space-to-transfer-function", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["calculator"] == "control.state-space-to-transfer-function"
    assert data["results"]["numerator"] == [1.0]
    assert data["results"]["denominator"] == [1.0, 3.0, 2.0]
    assert "text" in data["results"]["expression"]
    assert "latex" in data["results"]["expression"]
    assert data["plots"] == []
    assert data["tables"] == []


def test_ss_to_tf_api_tf_rejected_422(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        }
    }
    response = client.post("/api/v1/control/state-space-to-transfer-function", json=payload)
    assert response.status_code == 422

    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert any(f["path"] == ["system", "type"] for f in data["error"]["fields"])


def test_ss_to_tf_api_limit_exceeded(client: TestClient):
    n = 16
    payload = {
        "system": {
            "type": "ss",
            "A": [[0.0] * n for _ in range(n)],
            "B": [[0.0] for _ in range(n)],
            "C": [[0.0] * n],
            "D": [[0.0]],
        }
    }
    response = client.post("/api/v1/control/state-space-to-transfer-function", json=payload)
    assert response.status_code == 422

    data = response.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    assert data["error"]["fields"][0]["path"] == ["system", "A"]


def test_ss_to_tf_in_discovery(client: TestClient):
    response = client.get("/api/v1/calculators")
    assert response.status_code == 200
    data = response.json()
    calc_ids = [c["id"] for c in data["calculators"]]
    assert "control.state-space-to-transfer-function" in calc_ids
    meta = next(
        c for c in data["calculators"] if c["id"] == "control.state-space-to-transfer-function"
    )
    assert meta["name"] == "State Space to Transfer Function"
    assert meta["endpoint"] == "/control/state-space-to-transfer-function"
    assert meta["execution"] == "sync"

