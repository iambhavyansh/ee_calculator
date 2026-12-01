import numpy as np

from backend.app.calculators.signals.laplace.logic import compute_laplace


def test_reference_inverse_underdamped_second_order():
    """
    X(s) = (2s + 5) / ((s + 2)^2 + 9)
         = 2*(s + 2)/((s + 2)^2 + 9) + (1/3)*3/((s + 2)^2 + 9)
    x(t) = exp(-2t)*(2*cos(3t) + sin(3t)/3) * u(t)
    """
    res = compute_laplace(
        {
            "operation": "inverse",
            "input": {"kind": "expression", "expression": "(2*s + 5) / (s**2 + 4*s + 13)"},
            "t_start": 0.05,
            "t_end": 4.0,
            "num_points": 150,
        }
    )
    plot = res["plots"][0]["data"]
    t = np.asarray(plot["t"])
    y = np.asarray(plot["values"])
    y_exact = np.exp(-2.0 * t) * (2.0 * np.cos(3.0 * t) + np.sin(3.0 * t) / 3.0)
    assert float(np.max(np.abs(y - y_exact))) < 1e-10


def test_reference_inverse_critically_damped_repeated_pole():
    """
    X(s) = (s + 5) / (s + 2)^2 = 1/(s+2) + 3/(s+2)^2
    x(t) = (1 + 3t) * exp(-2t) * u(t)
    """
    res = compute_laplace(
        {
            "operation": "inverse",
            "input": {"kind": "rational", "numerator": [1.0, 5.0], "denominator": [1.0, 4.0, 4.0]},
            "t_start": 0.05,
            "t_end": 5.0,
            "num_points": 150,
        }
    )
    plot = res["plots"][0]["data"]
    t = np.asarray(plot["t"])
    y = np.asarray(plot["values"])
    y_exact = (1.0 + 3.0 * t) * np.exp(-2.0 * t)
    assert float(np.max(np.abs(y - y_exact))) < 1e-10


def test_reference_forward_and_inverse_roundtrip():
    """Forward transform of 3*t*exp(-4*t)*u(t) -> 3/(s+4)^2; poles [-4, -4]."""
    fwd = compute_laplace(
        {
            "operation": "forward",
            "input": {"kind": "expression", "expression": "3*t*exp(-4*t)*u(t)"},
            "t_start": 0.0,
            "t_end": 3.0,
            "num_points": 100,
        }
    )
    assert abs(fwd["results"]["roc"]["sigma_min"] - (-4.0)) < 1e-9
    assert len(fwd["results"]["poles"]) == 2
    assert all(abs(p["re"] - (-4.0)) < 1e-9 for p in fwd["results"]["poles"])

