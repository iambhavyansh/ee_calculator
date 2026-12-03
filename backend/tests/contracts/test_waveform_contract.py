import json
from pathlib import Path
from fastapi.testclient import TestClient


FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_waveform_contract_fixture(client: TestClient):
    payload = {
        "waveform_type": "three_phase",
        "amplitude": 100.0,
        "frequency_hz": 50.0,
        "phase_deg": 0.0,
        "dc_offset": 0.0,
        "phase_sequence": "ABC",
        "t_start": 0.0,
        "t_end": 0.04,
        "num_points": 120,
    }
    response = client.post("/api/v1/signals/waveform", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        data.keys()
    )
    assert data["status"] == "success"
    assert data["calculator"] == "signals.waveform"
    assert data["plots"][0]["type"] == "waveform"
    assert len(data["plots"][0]["data"]["series"]) == 3
    assert len(data["tables"][0]["rows"]) == 3

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    with open(FIXTURE_DIR / "waveform_contract_fixture.json", "w", encoding="utf-8") as f:
        json.dump(
            {"calculator": "signals.waveform", "request": payload, "response": data},
            f,
            indent=2,
        )
