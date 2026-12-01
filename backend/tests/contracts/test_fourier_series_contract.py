import json
from pathlib import Path
from fastapi.testclient import TestClient


FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_fourier_series_contract_fixture(client: TestClient):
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
        "num_harmonics": 5,
        "num_plot_points": 120,
    }

    response = client.post("/api/v1/signals/fourier-series", json=payload)
    assert response.status_code == 200
    data = response.json()

    required_keys = {"status", "calculator", "results", "plots", "tables", "warnings"}
    assert required_keys.issubset(data.keys())
    assert data["status"] == "success"
    assert data["calculator"] == "signals.fourier-series"
    assert len(data["results"]["an"]) == 5
    assert len(data["results"]["bn"]) == 5
    assert len(data["plots"]) == 2
    assert data["plots"][0]["type"] == "fourier_reconstruction"
    assert data["plots"][1]["type"] == "fourier_spectrum"
    assert len(data["tables"]) == 1
    assert data["tables"][0]["id"] == "fourier-coefficients"

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    fixture_file = FIXTURE_DIR / "fourier_series_contract_fixture.json"
    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(
            {
                "calculator": "signals.fourier-series",
                "request": payload,
                "response": data,
            },
            f,
            indent=2,
        )
    assert fixture_file.exists()

