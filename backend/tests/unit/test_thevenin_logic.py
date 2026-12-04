import math
import pytest
from pydantic import ValidationError

from backend.app.calculators.circuits.thevenin.logic import compute_thevenin
from backend.app.calculators.circuits.thevenin.schemas import TheveninRequest
from backend.app.core.errors import CalculatorException


def test_thevenin_exact_one_terminal_validation():
    base_net = {
        "mode": "dc",
        "elements": [
            {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 10.0},
            {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 4.0},
            {"id": "RL", "type": "resistor", "node_p": "a", "node_n": "0", "value": 6.0},
        ],
    }

    with pytest.raises(ValidationError):
        TheveninRequest.model_validate({"netlist": base_net})

    with pytest.raises(ValidationError):
        TheveninRequest.model_validate(
            {"netlist": base_net, "terminal_nodes": ["a", "0"], "load_element_id": "RL"}
        )

    with pytest.raises(ValidationError):
        TheveninRequest.model_validate({"netlist": base_net, "load_element_id": "V1"})

    with pytest.raises(ValidationError):
        TheveninRequest.model_validate({"netlist": base_net, "terminal_nodes": ["missing", "0"]})


def test_thevenin_dc_with_load_element_id():
    payload = {
        "netlist": {
            "mode": "dc",
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 24.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 4.0},
                {"id": "R2", "type": "resistor", "node_p": "a", "node_n": "0", "value": 12.0},
                {"id": "RL", "type": "resistor", "node_p": "a", "node_n": "0", "value": 3.0},
            ],
        },
        "load_element_id": "RL",
    }
    out = compute_thevenin(payload)
    r = out["results"]

    assert r["v_th"]["rect"]["re"] == pytest.approx(18.0, abs=1e-9)
    assert r["z_th"]["rect"]["re"] == pytest.approx(3.0, abs=1e-9)
    assert r["norton_current"]["rect"]["re"] == pytest.approx(6.0, abs=1e-9)
    assert r["max_power_transfer"]["achievable"] is True
    assert r["max_power_transfer"]["max_power_w"] == pytest.approx(27.0, abs=1e-9)

    la = r["load_analysis"]
    assert la is not None
    assert la["load_voltage"]["rect"]["re"] == pytest.approx(9.0, abs=1e-9)
    assert la["load_current"]["rect"]["re"] == pytest.approx(3.0, abs=1e-9)
    assert la["load_active_power_w"] == pytest.approx(27.0, abs=1e-9)
    assert la["efficiency_pct"] == pytest.approx(50.0, abs=1e-9)

    assert len(out["plots"]) == 1
    plot_data = out["plots"][0]["data"]
    assert plot_data["operating_rl_ohm"] == pytest.approx(3.0, abs=1e-9)
    assert plot_data["operating_power_w"] == pytest.approx(27.0, abs=1e-9)


def test_thevenin_short_circuit_ideal_voltage_source():
    payload = {
        "netlist": {
            "mode": "dc",
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "a", "node_n": "0", "value": 15.0},
                {"id": "R1", "type": "resistor", "node_p": "a", "node_n": "0", "value": 10.0},
            ],
        },
        "terminal_nodes": ["a", "0"],
    }
    out = compute_thevenin(payload)
    r = out["results"]
    assert r["v_th"]["rect"]["re"] == pytest.approx(15.0, abs=1e-9)
    assert r["is_short_circuit"] is True
    assert r["z_th"]["rect"]["re"] == pytest.approx(0.0, abs=1e-12)
    assert r["norton_current"] is None
    assert r["max_power_transfer"]["achievable"] is False
    assert out["plots"] == []
    assert any(w["code"] == "ZERO_IMPEDANCE_SHORT_CIRCUIT" for w in out["warnings"])


def test_thevenin_singular_floating_node_raises_calculator_exception():
    payload = {
        "netlist": {
            "mode": "dc",
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 10.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "0", "value": 5.0},
                {"id": "C1", "type": "capacitor", "node_p": "a", "node_n": "0", "value": 1e-6},
            ],
        },
        "terminal_nodes": ["a", "0"],
    }
    with pytest.raises(CalculatorException) as exc_info:
        compute_thevenin(payload)
    assert exc_info.value.status_code == 422


def test_thevenin_ac_with_reactive_load_element():
    omega = 1000.0
    freq_hz = omega / (2.0 * math.pi)
    payload = {
        "netlist": {
            "mode": "ac",
            "frequency_hz": freq_hz,
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 20.0, "phase_deg": 0.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 10.0},
                {"id": "L1", "type": "inductor", "node_p": "a", "node_n": "0", "value": 0.01},  # j10 ohm
                {"id": "ZL", "type": "impedance", "node_p": "a", "node_n": "0", "impedance": {"re": 5.0, "im": -5.0}},
            ],
        },
        "load_element_id": "ZL",
    }
    out = compute_thevenin(payload)
    r = out["results"]
    # Open circuit (without ZL): V_th = 20 * j10 / (10 + j10) = 10 + j10 V
    # Z_th = 10 || j10 = 5 + j5 ohm
    assert r["v_th"]["rect"]["re"] == pytest.approx(10.0, abs=1e-9)
    assert r["v_th"]["rect"]["im"] == pytest.approx(10.0, abs=1e-9)
    assert r["z_th"]["rect"]["re"] == pytest.approx(5.0, abs=1e-9)
    assert r["z_th"]["rect"]["im"] == pytest.approx(5.0, abs=1e-9)
    # Conjugate match ZL = 5 - j5 ohm -> maximum power transfer!
    # I_L = (10 + j10) / 10 = 1 + j1 A -> |I_L|^2 = 2 -> P_L = 2 * 5 = 10 W
    assert r["max_power_transfer"]["max_power_w"] == pytest.approx(10.0, abs=1e-9)
    la = r["load_analysis"]
    assert la["load_active_power_w"] == pytest.approx(10.0, abs=1e-9)
    assert la["load_reactive_power_var"] == pytest.approx(-10.0, abs=1e-9)
