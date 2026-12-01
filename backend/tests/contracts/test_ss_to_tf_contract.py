import json
from pathlib import Path
from fastapi.testclient import TestClient


def test_ss_to_tf_contract_envelope_and_fixture(client: TestClient):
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

    required_keys = {"status", "calculator", "results", "plots", "tables", "warnings"}
    assert required_keys.issubset(data.keys())

    assert data["status"] == "success"
    assert data["calculator"] == "control.state-space-to-transfer-function"
    assert isinstance(data["results"], dict)
    assert data["plots"] == []
    assert data["tables"] == []
    assert isinstance(data["warnings"], list)

    fixture_dir = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = fixture_dir / "ss_to_tf_contract_fixture.json"

    fixture_content = {
        "calculator": "control.state-space-to-transfer-function",
        "request": payload,
        "response": data,
    }

    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(fixture_content, f, indent=2)

    assert fixture_file.exists()

