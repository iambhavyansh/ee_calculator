import numpy as np

from backend.app.calculators.signals.differential_equation.logic import compute_differential_equation


def test_reference_numerical_vs_analytical_rlc_underdamped():
    """
    Compare numerical RK45 solution of y'' + 2*y' + 17*y = 17*u(t), y(0)=0, y'(0)=0
    against exact analytical step response:
      y(t) = 1 - exp(-t)*(cos(4t) + (1/4)*sin(4t))
    """
    res = compute_differential_equation(
        {
            "solution_type": "numerical",
            "ode": {
                "kind": "linear",
                "lhs_coefficients": [1.0, 2.0, 17.0],
                "forcing": {"kind": "preset", "preset": "step", "amplitude": 17.0},
                "initial_conditions": [0.0, 0.0],
            },
            "t_start": 0.0,
            "t_end": 5.0,
            "num_points": 501,
        }
    )
    t = np.asarray(res["plots"][0]["data"]["t"])
    y_num = np.asarray(res["plots"][0]["data"]["y"])
    y_exact = 1.0 - np.exp(-t) * (np.cos(4.0 * t) + 0.25 * np.sin(4.0 * t))
    assert float(np.max(np.abs(y_num - y_exact))) < 1e-5


def test_reference_text_first_order_riccati_analytical():
    """
    Separable first-order ODE: y' + 2*t*y = 0, y(0) = 3 => y(t) = 3*exp(-t^2)
    Verify both symbolic and numerical modes agree to high precision.
    """
    res_sym = compute_differential_equation(
        {
            "solution_type": "symbolic",
            "ode": {"kind": "text", "equation": "y' + 2*t*y = 0", "initial_conditions": [3.0]},
            "t_start": 0.0,
            "t_end": 2.5,
            "num_points": 200,
        }
    )
    res_num = compute_differential_equation(
        {
            "solution_type": "numerical",
            "ode": {"kind": "text", "equation": "y' + 2*t*y = 0", "initial_conditions": [3.0]},
            "t_start": 0.0,
            "t_end": 2.5,
            "num_points": 200,
        }
    )
    t = np.asarray(res_sym["plots"][0]["data"]["t"])
    y_exact = 3.0 * np.exp(-(t ** 2))
    assert float(np.max(np.abs(np.asarray(res_sym["plots"][0]["data"]["y"]) - y_exact))) < 1e-12
    assert float(np.max(np.abs(np.asarray(res_num["plots"][0]["data"]["y"]) - y_exact))) < 1e-5
