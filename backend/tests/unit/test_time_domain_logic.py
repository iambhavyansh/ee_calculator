import math
import pytest
from backend.app.calculators.control.time_domain.logic import compute_time_domain


def test_time_domain_first_order_step():
    """
    G(s) = 1 / (s + 1) with unit step
    - Steady-state value: 1.0, steady-state error: 0.0
    - No overshoot (0%)
    - Rise time: ln(9) ~= 2.197 s
    - Settling time (2%): -ln(0.02) ~= 3.912 s
    """
    res = compute_time_domain({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 1.0]},
        "input_signal": {"type": "step", "amplitude": 1.0},
        "t_start": 0.0,
        "t_end": 8.0,
        "num_points": 800,
    })
    results = res["results"]
    m = results["metrics"]

    assert results["is_stable"] is True
    assert pytest.approx(m["steady_state_value"], abs=1e-4) == 1.0
    assert pytest.approx(m["steady_state_error"], abs=1e-4) == 0.0
    assert pytest.approx(m["overshoot_pct"], abs=1e-4) == 0.0
    assert pytest.approx(m["rise_time"], abs=0.05) == math.log(9.0)
    assert pytest.approx(m["settling_time"], abs=0.05) == -math.log(0.02)


def test_time_domain_state_space_nonzero_initial_state():
    """
    dx/dt = -2x + u, y = x, x(0) = [3.0], step amplitude = 0.0
    Response y(t) = 3 * exp(-2t), starts at 3.0 and decays to 0.
    """
    res = compute_time_domain({
        "system": {
            "type": "ss",
            "A": [[-2.0]],
            "B": [[1.0]],
            "C": [[1.0]],
            "D": [[0.0]],
        },
        "input_signal": {"type": "step", "amplitude": 0.0},
        "initial_state": [3.0],
        "t_start": 0.0,
        "t_end": 4.0,
        "num_points": 200,
    })
    y = res["plots"][0]["data"]["response"]
    assert pytest.approx(y[0], abs=1e-5) == 3.0
    assert pytest.approx(y[-1], abs=1e-2) == 3.0 * math.exp(-8.0)


def test_time_domain_impulse_and_ramp_and_waveforms():
    tf_sys = {"type": "tf", "numerator": [1.0], "denominator": [1.0, 2.0]}

    res_imp = compute_time_domain({
        "system": tf_sys,
        "input_signal": {"type": "impulse", "amplitude": 1.0},
        "t_end": 5.0,
        "num_points": 200,
    })
    assert res_imp["results"]["metrics"]["rise_time"] is None
    assert pytest.approx(res_imp["results"]["metrics"]["steady_state_value"], abs=1e-6) == 0.0
    assert pytest.approx(res_imp["plots"][0]["data"]["response"][0], abs=1e-3) == 1.0

    res_ramp = compute_time_domain({
        "system": tf_sys,
        "input_signal": {"type": "ramp", "slope": 1.0},
        "t_end": 5.0,
        "num_points": 200,
    })
    assert res_ramp["results"]["metrics"]["overshoot_pct"] is None
    assert res_ramp["plots"][0]["data"]["response"][-1] > 1.5

    res_sine = compute_time_domain({
        "system": tf_sys,
        "input_signal": {"type": "sine", "amplitude": 2.0, "frequency_rad": 2.0, "phase_deg": 0.0},
        "t_end": 5.0,
        "num_points": 200,
    })
    assert len(res_sine["plots"][0]["data"]["response"]) == 200

    res_sq = compute_time_domain({
        "system": tf_sys,
        "input_signal": {"type": "square", "amplitude": 1.0, "frequency_rad": 2.0, "duty_cycle": 0.5},
        "t_end": 5.0,
        "num_points": 200,
    })
    assert len(res_sq["plots"][0]["data"]["response"]) == 200


def test_time_domain_expression_with_impulse_warning():
    res = compute_time_domain({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 1.0]},
        "input_signal": {"type": "expression", "expression": "impulse(t) + 0.5*u(t)"},
        "t_end": 5.0,
        "num_points": 200,
    })
    assert res["results"]["expression_parsed"] is not None
    assert any(w["code"] == "IMPULSE_NUMERICAL_APPROXIMATION" for w in res["warnings"])


def test_time_domain_discrete_step():
    """G(z) = 0.2 / (z - 0.8), dt = 0.1 -> DC gain = 1.0."""
    res = compute_time_domain({
        "system": {"type": "tf", "numerator": [0.2], "denominator": [1.0, -0.8], "dt": 0.1},
        "input_signal": {"type": "step", "amplitude": 1.0},
        "t_end": 5.0,
    })
    assert res["results"]["domain"] == "discrete"
    assert res["results"]["dt"] == 0.1
    assert pytest.approx(res["results"]["metrics"]["steady_state_value"], abs=1e-5) == 1.0


def test_time_domain_unstable_and_improper():
    res_unst = compute_time_domain({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, -1.0]},
        "input_signal": {"type": "step", "amplitude": 1.0},
        "t_end": 3.0,
        "num_points": 100,
    })
    assert res_unst["results"]["is_stable"] is False
    assert res_unst["results"]["metrics"]["steady_state_value"] is None
    assert any(w["code"] == "SYSTEM_UNSTABLE" for w in res_unst["warnings"])

    res_imp = compute_time_domain({
        "system": {"type": "tf", "numerator": [1.0, 0.0, 1.0], "denominator": [1.0, 1.0]},
        "input_signal": {"type": "step", "amplitude": 1.0},
    })
    assert res_imp["plots"][0]["data"]["response"] == []
    assert any(w["code"] == "IMPROPER_TRANSFER_FUNCTION" for w in res_imp["warnings"])

