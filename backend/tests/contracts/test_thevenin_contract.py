import json
from pathlib import Path
from fastapi.testclient import TestClient

FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_thevenin_contract_fixture(client: TestClient):
    payload = {
        "netlist": {
            "mode": "dc",
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 24.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 4.0},
                {"id": "R2", "type": "resistor", "node_p": "a", "node_n": "0", "value": 12.0},
                {"id": "RL", "type": "resistor", "node_p": "a", "node_n": "0", "value": 6.0},
            ],
        },
        "load_element_id": "RL",
    }
    response = client.post("/api/v1/circuits/thevenin", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        data.keys()
    )
    assert data["status"] == "success"
    assert data["calculator"] == "circuits.thevenin"
    assert abs(data["results"]["v_th"]["rect"]["re"] - 18.0) < 1e-9
    assert abs(data["results"]["z_th"]["rect"]["re"] - 3.0) < 1e-9
    assert abs(data["results"]["norton_current"]["rect"]["re"] - 6.0) < 1e-9
    assert data["results"]["load_analysis"]["load_element_id"] == "RL"
    assert data["plots"][0]["id"] == "thevenin_characteristic"
    assert data["tables"][0]["id"] == "thevenin-parameters"

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    with open(FIXTURE_DIR / "thevenin_contract_fixture.json", "w", encoding="utf-8") as f:
        json.dump(
            {"calculator": "circuits.thevenin", "request": payload, "response": data},
            f,
            indent=2,
        )
