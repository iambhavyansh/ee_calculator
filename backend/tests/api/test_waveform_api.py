from fastapi.testclient import TestClient


def test_waveform_in_discovery_catalog(client: TestClient):
    resp = client.get("/api/v1/calculators")
    assert resp.status_code == 200
    calcs = {c["id"]: c for c in resp.json()["calculators"]}
    assert "signals.waveform" in calcs
    wf = calcs["signals.waveform"]
    assert wf["category"] == "signals"
    assert wf["endpoint"] == "/signals/waveform"
    assert wf["execution"] == "sync"


def test_waveform_api_valid_requests(client: TestClient):
    for payload in (
        {"waveform_type": "sine", "amplitude": 5.0, "frequency_hz": 50.0},
        {"waveform_type": "three_phase", "amplitude": 100.0, "frequency_hz": 60.0, "phase_sequence": "ACB"},
        {"waveform_type": "single_pulse", "amplitude": 3.0, "delay_s": 0.01, "pulse_width_s": 0.02},
        {"waveform_type": "step", "amplitude": 2.0, "delay_s": 1.0},
        {"waveform_type": "ramp", "amplitude": 1.5, "delay_s": 0.5},
    ):
        resp = client.post("/api/v1/signals/waveform", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["calculator"] == "signals.waveform"
        assert data["plots"][0]["type"] == "waveform"


def test_waveform_api_validation_and_limits(client: TestClient):
    # PWM excluded -> 422 VALIDATION_ERROR
    r1 = client.post("/api/v1/signals/waveform", json={"waveform_type": "pwm"})
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "VALIDATION_ERROR"

    # num_points limit -> 422 LIMIT_EXCEEDED
    r2 = client.post(
        "/api/v1/signals/waveform",
        json={"waveform_type": "sine", "frequency_hz": 50.0, "num_points": 20000},
    )
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "LIMIT_EXCEEDED"

    # Invalid duty cycle -> 422 VALIDATION_ERROR
    r3 = client.post(
        "/api/v1/signals/waveform",
        json={"waveform_type": "square", "frequency_hz": 50.0, "duty_cycle": 1.2},
    )
    assert r3.status_code == 422
    assert r3.json()["error"]["code"] == "VALIDATION_ERROR"
