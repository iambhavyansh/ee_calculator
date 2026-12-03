import math
import numpy as np

from backend.app.calculators.signals.z_transform.logic import compute_z_transform


def test_reference_forward_cosine_closed_form():
    """
    x[n] = (0.5)^n * cos(pi*n/3) * u[n]
    X(z) = (1 - 0.25*z^-1) / (1 - 0.5*z^-1 + 0.25*z^-2) = z*(z - 0.25)/(z^2 - 0.5*z + 0.25)
    """
    res = compute_z_transform(
        {
            "operation": "forward",
            "input": {"kind": "expression", "expression": "(1/2)**n * cos(pi*n/3) * u(n)"},
            "n_end": 12,
        }
    )
    r = res["results"]
    assert len(r["poles"]) == 2
    for p in r["poles"]:
        assert abs(math.hypot(p["re"], p["im"]) - 0.5) < 1e-9
    seq = res["plots"][0]["data"]["values"]
    for n in range(13):
        expected = (0.5 ** n) * math.cos(math.pi * n / 3.0)
        assert abs(seq[n] - expected) < 1e-12


def test_reference_inverse_second_order_oscillatory_z_inv():
    """
    X(z) = (1 - 0.5*z^-1) / (1 - 1.0*z^-1 + 0.5*z^-2)
    Check exact numerical response at n=0..15 against difference equation recursion:
      y[n] = x[n] - 0.5*x[n-1] + y[n-1] - 0.5*y[n-2].
    """
    res = compute_z_transform(
        {
            "operation": "inverse",
            "input": {
                "kind": "rational",
                "numerator": [1.0, -0.5],
                "denominator": [1.0, -1.0, 0.5],
                "convention": "z_inv",
            },
            "n_end": 15,
        }
    )
    vals = res["plots"][0]["data"]["values"]
    y = np.zeros(16)
    for n in range(16):
        rhs = 1.0 if n == 0 else (-0.5 if n == 1 else 0.0)
        y1 = y[n - 1] if n >= 1 else 0.0
        y2 = y[n - 2] if n >= 2 else 0.0
        y[n] = rhs + y1 - 0.5 * y2
        assert abs(vals[n] - y[n]) < 1e-11


def test_reference_forward_power_ramp():
    """n * (0.5)^n * u[n] -> 0.5*z / (z - 0.5)^2"""
    res = compute_z_transform(
        {
            "operation": "forward",
            "input": {"kind": "expression", "expression": "n * (0.5)**n * u(n)"},
            "n_end": 10,
        }
    )
    r = res["results"]
    assert abs(r["initial_value"]) < 1e-9
    assert abs(r["final_value"]) < 1e-9
    assert r["is_bibo_stable"] is True
    assert len(r["poles"]) == 2
    assert all(abs(p["re"] - 0.5) < 1e-7 and abs(p["im"]) < 1e-7 for p in r["poles"])
