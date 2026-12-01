import json
from pathlib import Path
from fastapi.testclient import TestClient


def test_pole_zero_contract_envelope_and_fixture(client: TestClient):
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

    # Verify all six top-level envelope fields are present (Contract §3)
    required_keys = {"status", "calculator", "results", "plots", "tables", "warnings"}
    assert required_keys.issubset(data.keys())

    assert data["status"] == "success"
    assert data["calculator"] == "control.pole-zero"
    assert isinstance(data["results"], dict)
    assert isinstance(data["plots"], list)
    assert isinstance(data["tables"], list)
    assert isinstance(data["warnings"], list)

    plot = data["plots"][0]
    assert plot["id"] == "pole-zero"
    assert plot["type"] == "pole_zero"
    assert "domain" in plot["data"]
    assert "poles" in plot["data"]
    assert "zeros" in plot["data"]

    table = data["tables"][0]
    assert table["id"] == "pole-zero-summary"
    assert len(table["rows"]) == 3  # 2 complex conjugate poles + 1 zero

    # Save to contracts/fixtures/pole_zero_contract_fixture.json
    fixture_dir = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = fixture_dir / "pole_zero_contract_fixture.json"

    fixture_content = {
        "calculator": "control.pole-zero",
        "request": payload,
        "response": data,
    }

    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(fixture_content, f, indent=2)

    assert fixture_file.exists()

