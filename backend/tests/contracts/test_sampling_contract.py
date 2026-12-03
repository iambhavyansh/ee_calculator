import json
from pathlib import Path
from fastapi.testclient import TestClient


FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_sampling_contract_fixture(client: TestClient):
    payload = {
        "signal": {
            "kind": "tones",
            "components": [
                {"amplitude": 1.0, "freq_hz": 50.0, "phase_deg": 0.0},
                {"amplitude": 0.5, "freq_hz": 120.0, "phase_deg": 30.0},
            ],
            "dc_offset": 0.0,
        },
        "sampling_rate_hz": 300.0,
        "t_start": 0.0,
        "t_end": 0.04,
        "num_continuous_points": 120,
    }
    response = client.post("/api/v1/signals/sampling", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        data.keys()
    )
    assert data["status"] == "success"
    assert data["calculator"] == "signals.sampling"
    assert data["results"]["nyquist_rate_hz"] == 240.0
    assert data["results"]["rate_status"] == "adequate"
    assert data["plots"][0]["type"] == "sampling_comparison"
    assert data["tables"][0]["id"] == "sampled-values"

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    with open(FIXTURE_DIR / "sampling_contract_fixture.json", "w", encoding="utf-8") as f:
        json.dump(
            {"calculator": "signals.sampling", "request": payload, "response": data},
            f,
            indent=2,
        )
