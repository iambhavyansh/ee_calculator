import numpy as np

from backend.app.calculators.signals.convolution.logic import compute_convolution


def test_reference_continuous_exponential_pair():
    """
    Analytical reference:
    u(t)*exp(-2t) * u(t)*exp(-3t) = (exp(-2t) - exp(-3t)) * u(t)
    """
    payload = {
        "mode": "continuous",
        "x_signal": {"kind": "preset", "preset": "exp_decay", "amplitude": 1.0, "shift": 0.0, "decay": 2.0},
        "h_signal": {"kind": "preset", "preset": "exp_decay", "amplitude": 1.0, "shift": 0.0, "decay": 3.0},
        "t_start": -1.0,
        "t_end": 6.0,
        "num_points": 2001,
    }
    res = compute_convolution(payload)
    data = res["plots"][0]["data"]
    t = np.asarray(data["y"])
    y_num = np.asarray(data["y_values"])

    y_exact = np.where(t >= 0.0, np.exp(-2.0 * np.maximum(t, 0.0)) - np.exp(-3.0 * np.maximum(t, 0.0)), 0.0)
    max_err = float(np.max(np.abs(y_num - y_exact)))
    assert max_err < 0.01


def test_reference_continuous_shifted_gaussians():
    """
    Analytical reference:
    exp(-(t-1)^2) * exp(-(t-2)^2) = sqrt(pi/2) * exp(-(t-3)^2 / 2)
    """
    payload = {
        "mode": "continuous",
        "x_signal": {"kind": "expression", "expression": "exp(-(t - 1)^2)"},
        "h_signal": {"kind": "expression", "expression": "exp(-(t - 2)^2)"},
        "t_start": -6.0,
        "t_end": 12.0,
        "num_points": 2001,
    }
    res = compute_convolution(payload)
    data = res["plots"][0]["data"]
    t = np.asarray(data["y"])
    y_num = np.asarray(data["y_values"])

    y_exact = np.sqrt(np.pi / 2.0) * np.exp(-((t - 3.0) ** 2) / 2.0)
    max_err = float(np.max(np.abs(y_num - y_exact)))
    assert max_err < 1e-3


def test_reference_discrete_geometric_convolution():
    """
    Analytical reference:
    x[n] = (0.5)^n for 0 <= n <= 5, h[n] = (0.25)^n for 0 <= n <= 5.
    For 0 <= n <= 5, y[n] = sum_{k=0}^n 0.5^k * 0.25^(n-k) = (0.5^(n+1) - 0.25^(n+1)) / (0.5 - 0.25).
    """
    payload = {
        "mode": "discrete",
        "x_sequence": {"kind": "expression", "expression": "(1/2)**n", "n_start": 0, "n_end": 5},
        "h_sequence": {"kind": "expression", "expression": "(1/4)**n", "n_start": 0, "n_end": 5},
    }
    res = compute_convolution(payload)
    y_vals = res["plots"][0]["data"]["y_values"]

    for n in range(6):
        expected = (0.5 ** (n + 1) - 0.25 ** (n + 1)) / (0.5 - 0.25)
        assert abs(y_vals[n] - expected) < 1e-12

