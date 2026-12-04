from fastapi.testclient import TestClient


def test_thevenin_in_discovery_catalog(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "circuits.thevenin" in calcs
    t = calcs["circuits.thevenin"]
    assert t["category"] == "circuits"
    assert t["endpoint"] == "/circuits/thevenin"
    assert t["execution"] == "sync"


def test_thevenin_api_dc_success(client: TestClient):
    resp = client.post(
        "/api/v1/circuits/thevenin",
        json={
            "netlist": {
                "mode": "dc",
                "elements": [
                    {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "gnd", "value": 12.0},
                    {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 6.0},
                    {"id": "R2", "type": "resistor", "node_p": "a", "node_n": "0", "value": 3.0},
                ],
            },
            "terminal_nodes": ["a", "GND"],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["calculator"] == "circuits.thevenin"
    assert data["results"]["terminals"] == ["a", "0"]
    assert abs(data["results"]["v_th"]["rect"]["re"] - 4.0) < 1e-6
    assert abs(data["results"]["z_th"]["rect"]["re"] - 2.0) < 1e-6
    assert len(data["plots"]) == 1
    assert data["plots"][0]["id"] == "thevenin_characteristic"
    assert len(data["tables"]) == 1
    assert data["tables"][0]["id"] == "thevenin-parameters"


def test_thevenin_api_validation_and_limits(client: TestClient):
    base_elements = [
        {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 10.0},
        {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 5.0},
        {"id": "RL", "type": "resistor", "node_p": "a", "node_n": "0", "value": 5.0},
    ]

    # Exact-one-terminal violated (both passed) -> 422 VALIDATION_ERROR
    r1 = client.post(
        "/api/v1/circuits/thevenin",
        json={
            "netlist": {"mode": "dc", "elements": base_elements},
            "terminal_nodes": ["a", "0"],
            "load_element_id": "RL",
        },
    )
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "VALIDATION_ERROR"

    # Over-limit AC frequency -> 422 LIMIT_EXCEEDED
    r2 = client.post(
        "/api/v1/circuits/thevenin",
        json={
            "netlist": {"mode": "ac", "frequency_hz": 2e9, "elements": base_elements},
            "terminal_nodes": ["a", "0"],
        },
    )
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "LIMIT_EXCEEDED"
