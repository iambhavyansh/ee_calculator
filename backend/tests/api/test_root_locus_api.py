from fastapi.testclient import TestClient


def test_root_locus_api_tf(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 6.0, 11.0, 6.0],
        }
    }
    response = client.post("/api/v1/control/root-locus", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "success"
    assert data["calculator"] == "control.root-locus"
    assert data["results"]["num_branches"] == 3
    assert data["results"]["asymptotes"]["count"] == 3
    assert len(data["results"]["imaginary_axis_crossings"]) == 2
    assert len(data["plots"]) == 1
    assert data["plots"][0]["id"] == "root-locus"
    assert data["plots"][0]["type"] == "root_locus"
    assert len(data["plots"][0]["data"]["branches"]) == 3


def test_root_locus_api_gain_override(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 2.0, 0.0],
        },
        "gain_start": 0.0,
        "gain_end": 20.0,
        "num_points": 50,
    }
    response = client.post("/api/v1/control/root-locus", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["results"]["gain_range"]["num_points"] == 50
    assert data["results"]["gain_range"]["min"] == 0.0
    assert data["results"]["gain_range"]["max"] == 20.0
    assert len(data["plots"][0]["data"]["branches"][0]["real"]) == 50


def test_root_locus_api_ss(client: TestClient):
    payload = {
        "system": {
            "type": "ss",
            "A": [[0.0, 1.0], [-2.0, -3.0]],
            "B": [[0.0], [1.0]],
            "C": [[1.0, 0.0]],
            "D": [[0.0]],
        }
    }
    response = client.post("/api/v1/control/root-locus", json=payload)
    assert response.status_code == 200
    assert response.json()["results"]["num_branches"] == 2


def test_root_locus_api_invalid_gain_range(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
        "gain_start": 10.0,
        "gain_end": 5.0,
    }
    response = client.post("/api/v1/control/root-locus", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert any(f["path"] == ["gain_end"] for f in data["error"]["fields"])


def test_root_locus_api_limit_exceeded(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0] * 30,
        },
        "num_points": 6000,
    }
    response = client.post("/api/v1/control/root-locus", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "LIMIT_EXCEEDED"
    paths = [f["path"] for f in data["error"]["fields"]]
    assert ["system", "denominator"] in paths
    assert ["num_points"] in paths


def test_root_locus_in_discovery(client: TestClient):
    response = client.get("/api/v1/calculators")
    assert response.status_code == 200
    data = response.json()
    calc_ids = [c["id"] for c in data["calculators"]]
    assert "control.root-locus" in calc_ids
    meta = next(c for c in data["calculators"] if c["id"] == "control.root-locus")
    assert meta["name"] == "Root Locus"
    assert meta["endpoint"] == "/control/root-locus"
    assert meta["execution"] == "sync"

