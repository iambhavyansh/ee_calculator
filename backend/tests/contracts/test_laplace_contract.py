import json
from pathlib import Path
from fastapi.testclient import TestClient


FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_laplace_contract_fixtures(client: TestClient):
    fwd_payload = {
        "operation": "forward",
        "input": {"kind": "expression", "expression": "exp(-2*t) * cos(4*t) * u(t)"},
        "t_start": 0.0,
        "t_end": 4.0,
        "num_points": 80,
    }
    r_fwd = client.post("/api/v1/signals/laplace", json=fwd_payload)
    assert r_fwd.status_code == 200
    fwd_data = r_fwd.json()
    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        fwd_data.keys()
    )
    assert fwd_data["results"]["operation"] == "forward"
    assert fwd_data["plots"][0]["type"] == "laplace_waveform"

    inv_payload = {
        "operation": "inverse",
        "input": {"kind": "expression", "expression": "(2*s + 5) / (s**2 + 4*s + 13)"},
        "t_start": 0.0,
        "t_end": 4.0,
        "num_points": 80,
    }
    r_inv = client.post("/api/v1/signals/laplace", json=inv_payload)
    assert r_inv.status_code == 200
    inv_data = r_inv.json()
    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        inv_data.keys()
    )
    assert inv_data["results"]["operation"] == "inverse"
    assert inv_data["plots"][0]["type"] == "laplace_waveform"

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    with open(FIXTURE_DIR / "laplace_forward_contract_fixture.json", "w", encoding="utf-8") as f:
        json.dump(
            {"calculator": "signals.laplace", "request": fwd_payload, "response": fwd_data},
            f,
            indent=2,
        )
    with open(FIXTURE_DIR / "laplace_inverse_contract_fixture.json", "w", encoding="utf-8") as f:
        json.dump(
            {"calculator": "signals.laplace", "request": inv_payload, "response": inv_data},
            f,
            indent=2,
        )

