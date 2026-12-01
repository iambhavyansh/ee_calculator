import json
from pathlib import Path
from fastapi.testclient import TestClient


def test_time_domain_contract_envelope_and_fixture(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [25.0],
            "denominator": [1.0, 4.0, 25.0],
        },
        "loop_mode": "open_loop",
        "input_signal": {
            "type": "step",
            "amplitude": 1.0,
        },
        "t_start": 0.0,
        "t_end": 4.0,
        "num_points": 50,
    }

    response = client.post("/api/v1/control/time-domain", json=payload)
    assert response.status_code == 200

    data = response.json()

    required_keys = {"status", "calculator", "results", "plots", "tables", "warnings"}
    assert required_keys.issubset(data.keys())

    assert data["status"] == "success"
    assert data["calculator"] == "control.time-domain"
    assert isinstance(data["results"], dict)
    assert isinstance(data["plots"], list) and len(data["plots"]) == 1
    assert isinstance(data["tables"], list)
    assert isinstance(data["warnings"], list)

    plot = data["plots"][0]
    assert plot["id"] == "time-response"
    assert plot["type"] == "time_response"
    assert len(plot["data"]["time"]) == 50
    assert len(plot["data"]["response"]) == 50

    fixture_dir = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = fixture_dir / "time_domain_contract_fixture.json"

    fixture_content = {
        "calculator": "control.time-domain",
        "request": payload,
        "response": data,
    }

    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(fixture_content, f, indent=2)

    assert fixture_file.exists()

