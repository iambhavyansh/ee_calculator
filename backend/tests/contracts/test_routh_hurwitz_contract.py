import json
from pathlib import Path
from fastapi.testclient import TestClient


def test_routh_hurwitz_contract_envelope_and_fixture(client: TestClient):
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

    required_keys = {"status", "calculator", "results", "plots", "tables", "warnings"}
    assert required_keys.issubset(data.keys())

    assert data["status"] == "success"
    assert data["calculator"] == "control.routh-hurwitz"
    assert isinstance(data["results"], dict)
    assert data["plots"] == []
    assert isinstance(data["tables"], list) and len(data["tables"]) == 1
    assert isinstance(data["warnings"], list)

    table = data["tables"][0]
    assert table["id"] == "routh-array"
    assert len(table["rows"]) == 4  # s^3, s^2, s^1, s^0

    fixture_dir = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = fixture_dir / "routh_hurwitz_contract_fixture.json"

    fixture_content = {
        "calculator": "control.routh-hurwitz",
        "request": payload,
        "response": data,
    }

    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(fixture_content, f, indent=2)

    assert fixture_file.exists()

