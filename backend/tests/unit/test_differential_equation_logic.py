import math
import numpy as np
import pytest

from backend.app.calculators.signals.differential_equation.logic import compute_differential_equation
from backend.app.core.errors import CalculatorException


def test_linear_second_order_symbolic_with_time_constant_estimate():
    res = compute_differential_equation(
        {
            "solution_type": "symbolic",
            "ode": {
                "kind": "linear",
                "lhs_coefficients": [1.0, 3.0, 2.0],
                "forcing": {"kind": "expression", "expression": "exp(-t)"},
                "initial_conditions": [1.0, 0.0],
            },
            "t_start": 0.0,
            "t_end": None,
            "num_points": 200,
        }
    )
    r = res["results"]
    assert r["solution_type_actual"] == "symbolic"
    assert r["order"] == 2
    assert r["range_source"] == "time_constant_estimate"
    assert r["symbolic_solution"] is not None
    # Characteristic roots -1 and -2 -> slowest decay = 1 -> t_end = 5.0
    assert abs(r["t_end"] - 5.0) < 1e-6
    roots_re = sorted(rt["re"] for rt in r["characteristic_roots"])
    assert roots_re == [-2.0, -1.0]

    # Exact formula y(t) = (t + 1)*exp(-t)
    t_arr = np.asarray(res["plots"][0]["data"]["t"])
    y_arr = np.asarray(res["plots"][0]["data"]["y"])
    y_exact = (t_arr + 1.0) * np.exp(-t_arr)
    assert float(np.max(np.abs(y_arr - y_exact))) < 1e-10


def test_nonlinear_text_ode_symbolic_fallback_to_numerical():
    res = compute_differential_equation(
        {
            "solution_type": "symbolic",
            "ode": {
                "kind": "text",
                "equation": "y'' + 0.5*y' + sin(y) = cos(t)",
                "initial_conditions": [0.5, 0.0],
            },
            "t_start": 0.0,
            "t_end": None,
            "num_points": 200,
        }
    )
    r = res["results"]
    assert r["solution_type_requested"] == "symbolic"
    assert r["solution_type_actual"] == "numerical"
    assert r["symbolic_solution"] is None
    assert r["order"] == 2
    assert r["range_source"] == "default_fixed"
    assert r["t_end"] == 10.0

    codes = {w["code"] for w in res["warnings"]}
    assert "SYMBOLIC_FALLBACK_TO_NUMERICAL" in codes
    assert "NUMERICAL_APPROXIMATION_WARNING" in codes
    assert "DEFAULT_HORIZON_USED" in codes
    assert len(res["plots"][0]["data"]["y"]) == 200
    assert len(res["plots"][0]["data"]["dy_dt"]) == 200


def test_linear_third_order_numerical_and_impulse_warning():
    # (s+1)(s+2)(s+3) = s^3 + 6s^2 + 11s + 6
    res = compute_differential_equation(
        {
            "solution_type": "numerical",
            "ode": {
                "kind": "linear",
                "lhs_coefficients": [1.0, 6.0, 11.0, 6.0],
                "forcing": {"kind": "preset", "preset": "impulse", "amplitude": 1.0},
                "initial_conditions": [0.0, 0.0, 0.0],
            },
            "t_start": 0.0,
            "t_end": 6.0,
            "num_points": 300,
        }
    )
    assert res["results"]["order"] == 3
    assert res["results"]["solution_type_actual"] == "numerical"
    assert any(w["code"] == "IMPULSE_NUMERICAL_APPROXIMATION" for w in res["warnings"])
    assert abs(res["results"]["peak_magnitude"] - (1.0 / 27.0)) < 1e-3


def test_unsupported_ode_kind_raises():
    with pytest.raises(CalculatorException):
        compute_differential_equation({"solution_type": "symbolic", "ode": {"kind": "system"}})
