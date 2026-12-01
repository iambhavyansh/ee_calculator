import math
import control
import numpy as np
import pytest
from backend.app.calculators.control.time_domain.logic import compute_time_domain


def test_reference_underdamped_second_order_step():
    """
    Textbook standard 2nd-order underdamped system (Ogata / Nise):
    G(s) = wn^2 / (s^2 + 2*zeta*wn*s + wn^2)
    With wn = 5 rad/s, zeta = 0.4:
    G(s) = 25 / (s^2 + 4s + 25)
    - wd = wn * sqrt(1 - zeta^2) = 5 * sqrt(0.84) ~= 4.58258 rad/s
    - Peak time tp = pi / wd ~= 0.68555 s
    - Overshoot %Mp = 100 * exp(-pi*zeta / sqrt(1 - zeta^2)) ~= 25.383%
    - Settling time (2%): checked against python-control step_info (~1.6857 s)
    - Steady-state value: 1.0, Steady-state error: 0.0
    """
    wn = 5.0
    zeta = 0.4
    wd = wn * math.sqrt(1.0 - zeta ** 2)
    expected_tp = math.pi / wd
    expected_mp = 100.0 * math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta ** 2))
    info = control.step_info(
        control.tf([25.0], [1.0, 4.0, 25.0], dt=0),
        T=np.linspace(0.0, 4.0, 1000),
    )

    res = compute_time_domain({
        "system": {"type": "tf", "numerator": [25.0], "denominator": [1.0, 4.0, 25.0]},
        "input_signal": {"type": "step", "amplitude": 1.0},
        "t_start": 0.0,
        "t_end": 4.0,
        "num_points": 1000,
    })
    m = res["results"]["metrics"]

    assert pytest.approx(m["peak_time"], abs=0.02) == expected_tp
    assert pytest.approx(m["overshoot_pct"], abs=0.5) == expected_mp
    assert pytest.approx(m["settling_time"], abs=0.05) == info["SettlingTime"]
    assert pytest.approx(m["rise_time"], abs=0.02) == info["RiseTime"]
    assert pytest.approx(m["steady_state_value"], abs=1e-4) == 1.0
    assert pytest.approx(m["steady_state_error"], abs=1e-4) == 0.0


def test_reference_type1_unity_feedback_ramp_error():
    """
    Open-loop G(s) = 4 / (s(s + 2)) in unity_closed_loop:
    Kv = lim s->0 s*G(s) = 2 -> ramp steady-state error ess = 1 / Kv = 0.5.
    """
    res = compute_time_domain({
        "system": {"type": "tf", "numerator": [4.0], "denominator": [1.0, 2.0, 0.0]},
        "loop_mode": "unity_closed_loop",
        "input_signal": {"type": "ramp", "slope": 1.0},
        "t_start": 0.0,
        "t_end": 12.0,
        "num_points": 600,
    })
    m = res["results"]["metrics"]
    assert res["results"]["is_stable"] is True
    assert pytest.approx(m["steady_state_error"], abs=1e-3) == 0.5
