from fastapi.testclient import TestClient


def test_z_transform_in_discovery_catalog(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "signals.z-transform" in calcs
    zt = calcs["signals.z-transform"]
    assert zt["category"] == "signals"
    assert zt["endpoint"] == "/signals/z-transform"
    assert zt["mode_field"] == "operation"
    assert {m["id"]: m["execution"] for m in zt["modes"]} == {
        "forward": "sync",
        "inverse": "sync",
    }


def test_z_transform_api_forward_and_inverse_valid(client: TestClient):
    r_fwd = client.post(
        "/api/v1/signals/z-transform",
        json={
            "operation": "forward",
            "input": {"kind": "expression", "expression": "(0.5)**n * u(n)"},
            "n_end": 15,
        },
    )
    assert r_fwd.status_code == 200
    fwd = r_fwd.json()
    assert fwd["status"] == "success"
    assert fwd["calculator"] == "signals.z-transform"
    assert fwd["results"]["is_bibo_stable"] is True
    assert len(fwd["plots"]) == 2

    r_inv = client.post(
        "/api/v1/signals/z-transform",
        json={
            "operation": "inverse",
            "input": {
                "kind": "expression",
                "expression": "z * (z - 0.5) / (z**2 - 1.2*z + 0.5)",
            },
            "n_end": 20,
        },
    )
    assert r_inv.status_code == 200
    inv = r_inv.json()
    assert inv["status"] == "success"
    assert inv["results"]["output_expression"] is not None
    assert inv["results"]["partial_fraction_latex"] is not None
    assert len(inv["tables"]) == 2


def test_z_transform_api_validation_and_limits(client: TestClient):
    # n_end out of range -> LIMIT_EXCEEDED
    r1 = client.post(
        "/api/v1/signals/z-transform",
        json={
            "operation": "forward",
            "input": {"kind": "expression", "expression": "u(n)"},
            "n_end": 500,
        },
    )
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "LIMIT_EXCEEDED"

    # Scientific notation rejected
    r2 = client.post(
        "/api/v1/signals/z-transform",
        json={
            "operation": "inverse",
            "input": {"kind": "expression", "expression": "1e-2 * z / (z - 0.5)"},
        },
    )
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "VALIDATION_ERROR"

    # Zero leading coefficient in z^-1 convention
    r3 = client.post(
        "/api/v1/signals/z-transform",
        json={
            "operation": "inverse",
            "input": {
                "kind": "rational",
                "numerator": [1.0],
                "denominator": [0.0, 1.0],
                "convention": "z_inv",
            },
        },
    )
    assert r3.status_code == 422
    assert r3.json()["error"]["code"] == "VALIDATION_ERROR"
