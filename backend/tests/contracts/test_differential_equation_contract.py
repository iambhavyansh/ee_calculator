import json
from pathlib import Path
import time
from fastapi.testclient import TestClient


FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_differential_equation_contract_fixtures(client: TestClient):
    sym_payload = {
        "solution_type": "symbolic",
        "ode": {
            "kind": "linear",
            "lhs_coefficients": [1.0, 3.0, 2.0],
            "forcing": {"kind": "expression", "expression": "exp(-t)"},
            "initial_conditions": [1.0, 0.0],
        },
        "t_start": 0.0,
        "t_end": 5.0,
        "num_points": 80,
    }
    r_sym = client.post("/api/v1/signals/differential-equation", json=sym_payload)
    assert r_sym.status_code == 200
    sym_data = r_sym.json()
    assert {"status", "calculator", "results", "plots", "tables", "warnings"}.issubset(
        sym_data.keys()
    )
    assert sym_data["results"]["solution_type_actual"] == "symbolic"
    assert sym_data["plots"][0]["type"] == "ode_solution"
    assert sym_data["tables"][0]["id"] == "characteristic-roots"

    num_payload = {
        "solution_type": "numerical",
        "ode": {
            "kind": "text",
            "equation": "y'' + 0.5*y' + sin(y) = cos(t)",
            "initial_conditions": [0.5, 0.0],
        },
        "t_start": 0.0,
        "t_end": 6.0,
        "num_points": 80,
    }
    r_acc = client.post("/api/v1/signals/differential-equation", json=num_payload)
    assert r_acc.status_code == 202
    accepted = r_acc.json()
    assert set(accepted.keys()) == {"status", "calculator", "job_id", "job_state"}

    final_status = None
    for _ in range(300):
        poll = client.get(f"/api/v1/jobs/{accepted['job_id']}")
        assert poll.status_code == 200
        body = poll.json()
        if body["job_state"] == "completed":
            final_status = body
            break
        time.sleep(0.02)

    assert final_status is not None
    assert final_status["result"]["status"] == "success"
    assert final_status["result"]["plots"][0]["type"] == "ode_solution"

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    with open(
        FIXTURE_DIR / "differential_equation_symbolic_contract_fixture.json", "w", encoding="utf-8"
    ) as f:
        json.dump(
            {
                "calculator": "signals.differential-equation",
                "request": sym_payload,
                "response": sym_data,
            },
            f,
            indent=2,
        )
    with open(
        FIXTURE_DIR / "differential_equation_numerical_contract_fixture.json", "w", encoding="utf-8"
    ) as f:
        json.dump(
            {
                "calculator": "signals.differential-equation",
                "request": num_payload,
                "accepted_response": accepted,
                "job_status_response": final_status,
                "response": final_status["result"],
            },
            f,
            indent=2,
        )
