import json
from pathlib import Path
from fastapi.testclient import TestClient


FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_z_transform_contract_fixtures(client: TestClient):
    fwd_payload = {
        "operation": "forward",
        "input": {"kind": "expression", "expression": "(0.5)**n * cos(pi*n/3) * u(n)"},
        "n_end": 15,
    }
    r_fwd = client.post("/api/v1/signals/z-transform", json=fwd_payload)
    assert r_fwd.status_code == 200
    fwd_data = r_fwd.json()
    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        fwd_data.keys()
    )
    assert fwd_data["results"]["operation"] == "forward"
    assert fwd_data["plots"][0]["type"] == "z_sequence"
    assert fwd_data["plots"][1]["type"] == "z_pole_zero"

    inv_payload = {
        "operation": "inverse",
        "input": {
            "kind": "rational",
            "numerator": [1.0, -0.5],
            "denominator": [1.0, -1.2, 0.5],
            "convention": "z_inv",
        },
        "n_end": 15,
    }
    r_inv = client.post("/api/v1/signals/z-transform", json=inv_payload)
    assert r_inv.status_code == 200
    inv_data = r_inv.json()
    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        inv_data.keys()
    )
    assert inv_data["results"]["operation"] == "inverse"
    assert inv_data["plots"][0]["type"] == "z_sequence"

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    with open(FIXTURE_DIR / "z_transform_forward_contract_fixture.json", "w", encoding="utf-8") as f:
        json.dump(
            {"calculator": "signals.z-transform", "request": fwd_payload, "response": fwd_data},
            f,
            indent=2,
        )
    with open(FIXTURE_DIR / "z_transform_inverse_contract_fixture.json", "w", encoding="utf-8") as f:
        json.dump(
            {"calculator": "signals.z-transform", "request": inv_payload, "response": inv_data},
            f,
            indent=2,
        )
