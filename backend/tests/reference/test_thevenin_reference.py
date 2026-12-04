import math
import pytest

from backend.app.calculators.circuits.thevenin.logic import compute_thevenin


def test_reference_dc_bridge_with_vccs():
    """
    Closed-form analytical benchmark:
    V1 = 10V (n1 -> 0), R1 = 4 ohm (n1 -> a), R2 = 4 ohm (a -> 0),
    VCCS G1 (a -> 0, ctrl = V(a) - V(0), gm = 0.25 S).
    Exact solution:
      V_th = 10 / 3 V
      R_th = 4 / 3 ohm
      I_N  = 2.5 A
      P_max = 25 / 12 W
    """
    payload = {
        "netlist": {
            "mode": "dc",
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 10.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 4.0},
                {"id": "R2", "type": "resistor", "node_p": "a", "node_n": "0", "value": 4.0},
                {
                    "id": "G1",
                    "type": "vccs",
                    "node_p": "a",
                    "node_n": "0",
                    "ctrl_p": "a",
                    "ctrl_n": "0",
                    "gain": 0.25,
                },
            ],
        },
        "terminal_nodes": ["a", "0"],
    }
    out = compute_thevenin(payload)
    r = out["results"]
    assert r["v_th"]["rect"]["re"] == pytest.approx(10.0 / 3.0, rel=1e-9)
    assert r["z_th"]["rect"]["re"] == pytest.approx(4.0 / 3.0, rel=1e-9)
    assert r["norton_current"]["rect"]["re"] == pytest.approx(2.5, rel=1e-9)
    assert r["max_power_transfer"]["achievable"] is True
    assert r["max_power_transfer"]["max_power_w"] == pytest.approx(25.0 / 12.0, rel=1e-9)


def test_reference_ccvs_negative_thevenin_resistance():
    """
    Closed-form analytical benchmark with CCVS yielding negative equivalent resistance:
    I1 = 3A (0 -> a), R1 = 10 ohm (a -> b), CCVS H1 (b -> 0, ctrl = R1, rm = -15 ohm).
    Exact solution:
      V_th = 3 * 10 + 3 * (-15) = -15 V
      R_th = 10 - 15 = -5 ohm
      I_N = -15 / -5 = +3 A
      Max power transfer unachievable; warning NEGATIVE_EQUIVALENT_RESISTANCE emitted.
    """
    payload = {
        "netlist": {
            "mode": "dc",
            "elements": [
                {"id": "I1", "type": "current_source", "node_p": "0", "node_n": "a", "value": 3.0},
                {"id": "R1", "type": "resistor", "node_p": "a", "node_n": "b", "value": 10.0},
                {
                    "id": "H1",
                    "type": "ccvs",
                    "node_p": "b",
                    "node_n": "0",
                    "ctrl_element_id": "R1",
                    "gain": -15.0,
                },
            ],
        },
        "terminal_nodes": ["a", "0"],
    }
    out = compute_thevenin(payload)
    r = out["results"]
    assert r["v_th"]["rect"]["re"] == pytest.approx(-15.0, rel=1e-9)
    assert r["z_th"]["rect"]["re"] == pytest.approx(-5.0, rel=1e-9)
    assert r["norton_current"]["rect"]["re"] == pytest.approx(3.0, rel=1e-9)
    assert r["max_power_transfer"]["achievable"] is False
    assert out["plots"] == []
    assert any(w["code"] == "NEGATIVE_EQUIVALENT_RESISTANCE" for w in out["warnings"])


def test_reference_ac_phasor_rlc_network():
    """
    Closed-form AC phasor benchmark at omega = 1000 rad/s:
    V1 = 10 < 0 deg V (n1 -> 0), R1 = 100 ohm (n1 -> n2),
    L1 = 0.1 H (n2 -> a, j100 ohm), C1 = 10 uF (a -> 0, -j100 ohm).
    Exact solution across (a, 0):
      V_th = -j10 V (10 < -90 deg)
      Z_th = 100 - j100 ohm
      I_N = 0.05 - j0.05 A
      Z_L_opt = 100 + j100 ohm
      P_max = 10^2 / (4 * 100) = 0.25 W
    """
    freq_hz = 1000.0 / (2.0 * math.pi)
    payload = {
        "netlist": {
            "mode": "ac",
            "frequency_hz": freq_hz,
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 10.0, "phase_deg": 0.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "n2", "value": 100.0},
                {"id": "L1", "type": "inductor", "node_p": "n2", "node_n": "a", "value": 0.1},
                {"id": "C1", "type": "capacitor", "node_p": "a", "node_n": "0", "value": 10e-6},
            ],
        },
        "terminal_nodes": ["a", "0"],
    }
    out = compute_thevenin(payload)
    r = out["results"]
    assert r["v_th"]["rect"]["re"] == pytest.approx(0.0, abs=1e-9)
    assert r["v_th"]["rect"]["im"] == pytest.approx(-10.0, rel=1e-9)
    assert r["v_th"]["polar"]["angle_deg"] == pytest.approx(-90.0, abs=1e-7)
    assert r["z_th"]["rect"]["re"] == pytest.approx(100.0, rel=1e-9)
    assert r["z_th"]["rect"]["im"] == pytest.approx(-100.0, rel=1e-9)
    assert r["norton_current"]["rect"]["re"] == pytest.approx(0.05, rel=1e-9)
    assert r["norton_current"]["rect"]["im"] == pytest.approx(-0.05, rel=1e-9)
    assert r["max_power_transfer"]["optimal_load_impedance"]["rect"]["re"] == pytest.approx(100.0, rel=1e-9)
    assert r["max_power_transfer"]["optimal_load_impedance"]["rect"]["im"] == pytest.approx(100.0, rel=1e-9)
    assert r["max_power_transfer"]["max_power_w"] == pytest.approx(0.25, rel=1e-9)
