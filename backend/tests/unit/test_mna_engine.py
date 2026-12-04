import cmath
import math
import pytest
from pydantic import ValidationError

from backend.app.core.circuits import (
    CircuitNetlist,
    MNASingularError,
    normalize_node_name,
    solve_circuit_mna,
)


def test_normalize_node_name():
    assert normalize_node_name("0") == "0"
    assert normalize_node_name("gnd") == "0"
    assert normalize_node_name("  GND ") == "0"
    assert normalize_node_name("Ground") == "0"
    assert normalize_node_name(" node_a ") == "node_a"


def test_netlist_validation_and_limits():
    # Missing ground node
    with pytest.raises(ValidationError):
        CircuitNetlist.model_validate(
            {
                "mode": "dc",
                "elements": [
                    {"id": "R1", "type": "resistor", "node_p": "a", "node_n": "b", "value": 10.0}
                ],
            }
        )

    # AC mode requires positive frequency
    with pytest.raises(ValidationError):
        CircuitNetlist.model_validate(
            {
                "mode": "ac",
                "elements": [
                    {"id": "R1", "type": "resistor", "node_p": "a", "node_n": "0", "value": 10.0}
                ],
            }
        )

    # Exceeding max elements triggers limit_exceeded custom error
    too_many = [
        {"id": f"R{i}", "type": "resistor", "node_p": "a", "node_n": "0", "value": 100.0}
        for i in range(51)
    ]
    with pytest.raises(ValidationError) as exc_info:
        CircuitNetlist.model_validate({"mode": "dc", "elements": too_many})
    assert any(err["type"] == "limit_exceeded" for err in exc_info.value.errors())


def test_mna_dc_divider_and_port_signs():
    net = CircuitNetlist.model_validate(
        {
            "mode": "dc",
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 12.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "a", "value": 4.0},
                {"id": "R2", "type": "resistor", "node_p": "a", "node_n": "0", "value": 12.0},
            ],
        }
    ).model_dump()

    res = solve_circuit_mna(net)
    assert res.node_voltages["n1"].real == pytest.approx(12.0, abs=1e-9)
    assert res.node_voltages["a"].real == pytest.approx(9.0, abs=1e-9)

    # Zero sources + 1A into node a -> R_th = 4 || 12 = 3 ohm
    res_inj = solve_circuit_mna(net, zero_independent=True, port_current_injection=("a", "0", 1.0 + 0j))
    assert res_inj.node_voltages["a"].real == pytest.approx(3.0, abs=1e-9)

    # Zero sources + 1V source at (a, 0) -> current leaving test source into a = -branch_current = +1/3 A
    res_v = solve_circuit_mna(net, zero_independent=True, port_voltage_source=("a", "0", 1.0 + 0j))
    assert res_v.node_voltages["a"].real == pytest.approx(1.0, abs=1e-9)
    assert (-res_v.branch_currents["__port_test_voltage__"]).real == pytest.approx(1.0 / 3.0, abs=1e-9)


def test_mna_dc_reactive_elements():
    # In DC: inductor is short circuit, capacitor is open circuit
    net = CircuitNetlist.model_validate(
        {
            "mode": "dc",
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 10.0},
                {"id": "L1", "type": "inductor", "node_p": "n1", "node_n": "a", "value": 0.05},
                {"id": "C1", "type": "capacitor", "node_p": "a", "node_n": "0", "value": 1e-6},
                {"id": "R1", "type": "resistor", "node_p": "a", "node_n": "0", "value": 5.0},
            ],
        }
    ).model_dump()
    res = solve_circuit_mna(net)
    assert res.node_voltages["a"].real == pytest.approx(10.0, abs=1e-9)
    assert res.branch_currents["C1"] == pytest.approx(0.0, abs=1e-12)
    assert res.branch_currents["L1"].real == pytest.approx(2.0, abs=1e-9)


def test_mna_cccs_order_independent_and_chaining():
    # F1 appears BEFORE controlling resistor R1; F2 chains off F1
    net = CircuitNetlist.model_validate(
        {
            "mode": "dc",
            "elements": [
                {"id": "F2", "type": "cccs", "node_p": "c", "node_n": "0", "ctrl_element_id": "F1", "gain": 3.0},
                {"id": "F1", "type": "cccs", "node_p": "b", "node_n": "0", "ctrl_element_id": "R1", "gain": 2.0},
                {"id": "I1", "type": "current_source", "node_p": "0", "node_n": "a", "value": 1.0},
                {"id": "R1", "type": "resistor", "node_p": "a", "node_n": "0", "value": 5.0},
                {"id": "R2", "type": "resistor", "node_p": "b", "node_n": "0", "value": 10.0},
                {"id": "R3", "type": "resistor", "node_p": "c", "node_n": "0", "value": 4.0},
            ],
        }
    ).model_dump()
    res = solve_circuit_mna(net)
    # I(R1) = 1A -> I(F1) = 2A leaving b -> V(b) = -20V -> I(F2) = 6A leaving c -> V(c) = -24V
    assert res.branch_currents["R1"].real == pytest.approx(1.0, abs=1e-9)
    assert res.branch_currents["F1"].real == pytest.approx(2.0, abs=1e-9)
    assert res.branch_currents["F2"].real == pytest.approx(6.0, abs=1e-9)
    assert res.node_voltages["b"].real == pytest.approx(-20.0, abs=1e-9)
    assert res.node_voltages["c"].real == pytest.approx(-24.0, abs=1e-9)


def test_mna_ac_phasor_series_rlc():
    omega = 1000.0
    freq_hz = omega / (2.0 * math.pi)
    net = CircuitNetlist.model_validate(
        {
            "mode": "ac",
            "frequency_hz": freq_hz,
            "elements": [
                {"id": "V1", "type": "voltage_source", "node_p": "n1", "node_n": "0", "value": 10.0, "phase_deg": 0.0},
                {"id": "R1", "type": "resistor", "node_p": "n1", "node_n": "n2", "value": 10.0},
                {"id": "L1", "type": "inductor", "node_p": "n2", "node_n": "n3", "value": 0.02},  # j20 ohm
                {"id": "C1", "type": "capacitor", "node_p": "n3", "node_n": "0", "value": 1e-4},  # -j10 ohm
            ],
        }
    ).model_dump()
    res = solve_circuit_mna(net)
    # Z_total = 10 + j10 ohm -> I = 10 / (10 + j10) = 0.5 - j0.5 A -> V(n3) = I * (-j10) = -5 - j5 V
    assert res.node_voltages["n3"] == pytest.approx(complex(-5.0, -5.0), abs=1e-9)


def test_mna_floating_island_raises_singular():
    net = CircuitNetlist.model_validate(
        {
            "mode": "dc",
            "elements": [
                {"id": "R1", "type": "resistor", "node_p": "a", "node_n": "0", "value": 10.0},
                {"id": "R2", "type": "resistor", "node_p": "x", "node_n": "y", "value": 10.0},
            ],
        }
    ).model_dump()
    with pytest.raises(MNASingularError):
        solve_circuit_mna(net)
