import json
from pathlib import Path
import time
from fastapi.testclient import TestClient


FIXTURE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def test_convolution_discrete_contract_fixture(client: TestClient):
    payload = {
        "mode": "discrete",
        "x_sequence": {"kind": "sequence", "values": [1.0, 2.0, 3.0], "start_index": 0},
        "h_sequence": {"kind": "sequence", "values": [1.0, -1.0, 2.0], "start_index": -1},
    }

    response = client.post("/api/v1/signals/convolution", json=payload)
    assert response.status_code == 200
    data = response.json()

    required_keys = {"status", "calculator", "results", "plots", "tables", "warnings"}
    assert required_keys.issubset(data.keys())
    assert data["status"] == "success"
    assert data["calculator"] == "signals.convolution"
    assert len(data["plots"]) == 1
    assert data["plots"][0]["type"] == "convolution"
    assert len(data["tables"]) == 1

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    fixture_file = FIXTURE_DIR / "convolution_discrete_contract_fixture.json"
    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(
            {
                "calculator": "signals.convolution",
                "mode": "discrete",
                "request": payload,
                "response": data,
            },
            f,
            indent=2,
        )
    assert fixture_file.exists()


def test_convolution_continuous_contract_fixture(client: TestClient):
    payload = {
        "mode": "continuous",
        "x_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
        "h_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
        "t_start": -1.0,
        "t_end": 3.0,
        "num_points": 80,
    }

    accept_resp = client.post("/api/v1/signals/convolution", json=payload)
    assert accept_resp.status_code == 202
    accepted = accept_resp.json()
    assert set(accepted.keys()) == {"status", "calculator", "job_id", "job_state"}
    assert accepted["status"] == "accepted"
    assert accepted["job_state"] == "queued"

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
    assert final_status["result"]["plots"][0]["type"] == "convolution"
    assert len(final_status["result"]["plots"][0]["data"]["y"]) == 80

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    fixture_file = FIXTURE_DIR / "convolution_continuous_contract_fixture.json"
    with open(fixture_file, "w", encoding="utf-8") as f:
        json.dump(
            {
                "calculator": "signals.convolution",
                "mode": "continuous",
                "request": payload,
                "accepted_response": accepted,
                "job_status_response": final_status,
                "response": final_status["result"],
            },
            f,
            indent=2,
        )
    assert fixture_file.exists()
