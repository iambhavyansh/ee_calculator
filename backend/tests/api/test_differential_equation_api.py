import time
from fastapi.testclient import TestClient


def test_diff_eq_in_discovery_catalog(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "signals.differential-equation" in calcs
    de = calcs["signals.differential-equation"]
    assert de["category"] == "signals"
    assert de["endpoint"] == "/signals/differential-equation"
    assert de["mode_field"] == "solution_type"
    assert {m["id"]: m["execution"] for m in de["modes"]} == {
        "symbolic": "sync",
        "numerical": "async",
    }


def test_diff_eq_api_symbolic_sync_and_numerical_async(client: TestClient):
    r_sym = client.post(
        "/api/v1/signals/differential-equation",
        json={
            "solution_type": "symbolic",
            "ode": {
                "kind": "linear",
                "lhs_coefficients": [1.0, 3.0, 2.0],
                "forcing": {"kind": "preset", "preset": "step", "amplitude": 2.0},
                "initial_conditions": [0.0, 0.0],
            },
            "t_start": 0.0,
            "t_end": 5.0,
            "num_points": 120,
        },
    )
    assert r_sym.status_code == 200
    sym_data = r_sym.json()
    assert sym_data["status"] == "success"
    assert sym_data["calculator"] == "signals.differential-equation"
    assert sym_data["results"]["symbolic_solution"] is not None
    assert len(sym_data["plots"]) == 1

    # Numerical -> 202 Accepted + polling
    r_num = client.post(
        "/api/v1/signals/differential-equation",
        json={
            "solution_type": "numerical",
            "ode": {
                "kind": "text",
                "equation": "y'' + 0.5*y' + sin(y) = cos(t)",
                "initial_conditions": [0.5, 0.0],
            },
            "t_start": 0.0,
            "t_end": 6.0,
            "num_points": 150,
        },
    )
    assert r_num.status_code == 202
    accepted = r_num.json()
    assert accepted["status"] == "accepted"
    assert accepted["calculator"] == "signals.differential-equation"
    assert accepted["job_state"] == "queued"

    final = None
    for _ in range(300):
        poll = client.get(f"/api/v1/jobs/{accepted['job_id']}")
        assert poll.status_code == 200
        body = poll.json()
        if body["job_state"] == "completed":
            final = body
            break
        time.sleep(0.02)

    assert final is not None
    assert final["result"]["status"] == "success"
    assert final["result"]["results"]["solution_type_actual"] == "numerical"
    assert final["result"]["plots"][0]["type"] == "ode_solution"


def test_diff_eq_api_validation_rejected_before_queueing(client: TestClient):
    # Systems of ODEs rejected -> 422 VALIDATION_ERROR
    r1 = client.post(
        "/api/v1/signals/differential-equation",
        json={
            "solution_type": "numerical",
            "ode": {"kind": "text", "equation": "y' + x(t) = 0", "initial_conditions": [0.0]},
        },
    )
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "VALIDATION_ERROR"

    # Text ODE order > 2 rejected
    r2 = client.post(
        "/api/v1/signals/differential-equation",
        json={
            "solution_type": "numerical",
            "ode": {
                "kind": "text",
                "equation": "diff(y(t), t, 3) + y(t) = 0",
                "initial_conditions": [0.0, 0.0, 0.0],
            },
        },
    )
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "VALIDATION_ERROR"

    # Linear order > 6 -> LIMIT_EXCEEDED
    r3 = client.post(
        "/api/v1/signals/differential-equation",
        json={
            "solution_type": "numerical",
            "ode": {"kind": "linear", "lhs_coefficients": [1.0] * 8},
        },
    )
    assert r3.status_code == 422
    assert r3.json()["error"]["code"] == "LIMIT_EXCEEDED"

    # Initial conditions mismatch -> VALIDATION_ERROR
    r4 = client.post(
        "/api/v1/signals/differential-equation",
        json={
            "solution_type": "symbolic",
            "ode": {
                "kind": "linear",
                "lhs_coefficients": [1.0, 3.0, 2.0],
                "initial_conditions": [1.0],
            },
        },
    )
    assert r4.status_code == 422
    assert r4.json()["error"]["code"] == "VALIDATION_ERROR"
