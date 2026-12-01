from fastapi.testclient import TestClient


def test_laplace_in_discovery_catalog(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "signals.laplace" in calcs
    lap = calcs["signals.laplace"]
    assert lap["category"] == "signals"
    assert lap["endpoint"] == "/signals/laplace"
    assert lap["mode_field"] == "operation"
    modes = {m["id"]: m["execution"] for m in lap["modes"]}
    assert modes == {"forward": "sync", "inverse": "sync"}


def test_laplace_api_forward_and_inverse_valid(client: TestClient):
    r_fwd = client.post(
        "/api/v1/signals/laplace",
        json={
            "operation": "forward",
            "input": {"kind": "expression", "expression": "exp(-2*t) * sin(3*t) * u(t)"},
            "t_start": 0.0,
            "t_end": 5.0,
            "num_points": 150,
        },
    )
    assert r_fwd.status_code == 200
    fwd = r_fwd.json()
    assert fwd["status"] == "success"
    assert fwd["calculator"] == "signals.laplace"
    assert fwd["results"]["roc"]["sigma_min"] == -2.0
    assert len(fwd["plots"]) == 1

    r_inv = client.post(
        "/api/v1/signals/laplace",
        json={
            "operation": "inverse",
            "input": {"kind": "expression", "expression": "(2*s + 5) / (s**2 + 4*s + 13)"},
            "t_start": 0.0,
            "t_end": 5.0,
            "num_points": 150,
        },
    )
    assert r_inv.status_code == 200
    inv = r_inv.json()
    assert inv["status"] == "success"
    assert inv["results"]["partial_fraction_latex"] is not None
    assert len(inv["tables"]) == 1


def test_laplace_api_validation_and_limits(client: TestClient):
    # Limit exceeded on num_points
    r1 = client.post(
        "/api/v1/signals/laplace",
        json={
            "operation": "forward",
            "input": {"kind": "expression", "expression": "u(t)"},
            "num_points": 5000,
        },
    )
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "LIMIT_EXCEEDED"

    # Zero denominator polynomial
    r2 = client.post(
        "/api/v1/signals/laplace",
        json={
            "operation": "inverse",
            "input": {"kind": "rational", "numerator": [1.0], "denominator": [0.0, 0.0]},
        },
    )
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "VALIDATION_ERROR"

    # Time helper u(s) invalid in s-domain
    r3 = client.post(
        "/api/v1/signals/laplace",
        json={
            "operation": "inverse",
            "input": {"kind": "expression", "expression": "u(s) / (s + 1)"},
        },
    )
    assert r3.status_code == 422
    assert r3.json()["error"]["code"] == "VALIDATION_ERROR"

    # Scientific notation rejected
    r4 = client.post(
        "/api/v1/signals/laplace",
        json={
            "operation": "inverse",
            "input": {"kind": "expression", "expression": "1e-3 / (s + 1)"},
        },
    )
    assert r4.status_code == 422
    assert r4.json()["error"]["code"] == "VALIDATION_ERROR"

