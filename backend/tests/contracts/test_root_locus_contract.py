import json
from pathlib import Path
from fastapi.testclient import TestClient


def test_root_locus_contract_envelope_and_fixture(client: TestClient):
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 6.0, 11.0, 6.0],
        },
        "gain_start": 0.0,
        "gain_end": 100.0,
        "num_points": 40,
    }

    response = client.post("/api/v1/control/root-locus", json=payload)
    assert response.status_code == 200

    data = response.json()

    required_keys = {"status", "calculator", "results", "plots", "tables", "warnings"}
    assert required_keys.issubset(data.keys())

    assert data["status"] == "success"
    assert data["calculator"] == "control.root-locus"
    assert isinstance(data["results"], dict)
    assert isinstance(data["plots"], list) and len(data["plots"]) == 1
    assert isinstance(data["tables"], list)
    assert isinstance(data["warnings"], list)

    plot = data["plots"][0]
    assert plot["id"] == "root-locus"
    assert plot["type"] == "root_locus"
    assert len(plot["data"]["branches"]) == 3

    fixture_dir = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_file = fixture_dir / "root_locus_contract_fixture.json"

    fixture_content = {
        "calculator": "control.root-locus",
        "request": payload,
        "response": data,
    }

    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(fixture_content, f, indent=2)

    assert fixture_file.exists()

