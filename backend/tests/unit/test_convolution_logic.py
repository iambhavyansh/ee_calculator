import numpy as np
import pytest

from backend.app.calculators.signals.convolution.logic import compute_convolution
from backend.app.core.errors import CalculatorException


def test_discrete_convolution_exact_sequence_and_indices():
    payload = {
        "mode": "discrete",
        "x_sequence": {"kind": "sequence", "values": [1.0, 2.0, 3.0], "start_index": -2},
        "h_sequence": {"kind": "sequence", "values": [4.0, 5.0], "start_index": 3},
    }
    res = compute_convolution(payload)
    r = res["results"]
    data = res["plots"][0]["data"]

    assert r["mode"] == "discrete"
    assert r["y_start_index"] == 1
    assert r["y_start"] == 1.0
    assert r["y_end"] == 4.0
    assert r["y_length"] == 4
    assert data["x"] == [-2.0, -1.0, 0.0]
    assert data["h"] == [3.0, 4.0]
    assert data["y"] == [1.0, 2.0, 3.0, 4.0]
    assert data["y_values"] == [4.0, 13.0, 22.0, 15.0]
    assert r["peak_value"] == 22.0
    assert r["peak_at"] == 3.0
    assert r["area_or_sum"] == 54.0
    assert len(res["tables"]) == 1
    assert len(res["tables"][0]["rows"]) == 4


def test_discrete_convolution_expression_delta_shift_identity():
    payload = {
        "mode": "discrete",
        "x_sequence": {"kind": "sequence", "values": [2.0, -1.0, 4.0], "start_index": 0},
        "h_sequence": {"kind": "expression", "expression": "delta(n - 2)", "n_start": 0, "n_end": 4},
    }
    res = compute_convolution(payload)
    y_vals = res["plots"][0]["data"]["y_values"]
    ny = res["plots"][0]["data"]["y"]
    # x[n] * delta[n - 2] = x[n - 2]: non-zero at n = 2, 3, 4
    nonzero = {int(n): val for n, val in zip(ny, y_vals) if abs(val) > 1e-12}
    assert nonzero == {2: 2.0, 3: -1.0, 4: 4.0}


def test_discrete_convolution_table_truncation_warning():
    payload = {
        "mode": "discrete",
        "x_sequence": {"kind": "sequence", "values": [1.0] * 70, "start_index": 0},
        "h_sequence": {"kind": "sequence", "values": [1.0] * 70, "start_index": 0},
    }
    res = compute_convolution(payload)
    assert res["results"]["y_length"] == 139
    assert len(res["tables"][0]["rows"]) == 100
    assert any(w["code"] == "TRUNCATED_TABLE_SAMPLES" for w in res["warnings"])


def test_continuous_rect_convolution_forms_triangle():
    payload = {
        "mode": "continuous",
        "x_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
        "h_signal": {"kind": "preset", "preset": "rect", "amplitude": 1.0, "shift": 0.0, "width": 1.0},
        "t_start": -1.0,
        "t_end": 4.0,
        "num_points": 1001,
    }
    res = compute_convolution(payload)
    r = res["results"]
    data = res["plots"][0]["data"]

    t = np.asarray(data["y"])
    y = np.asarray(data["y_values"])

    # Peak near (t=1.0, y=1.0)
    assert abs(r["peak_at"] - 1.0) < 0.02
    assert abs(r["peak_value"] - 1.0) < 0.02
    assert np.all(np.abs(y[t < -0.02]) < 1e-6)
    assert np.all(np.abs(y[t > 2.02]) < 1e-6)
    codes = {w["code"] for w in res["warnings"]}
    assert "CONTINUOUS_NUMERICAL_APPROXIMATION" in codes
    assert "BOUNDARY_TRUNCATION_WARNING" not in codes


def test_continuous_boundary_truncation_and_impulse_warnings():
    payload = {
        "mode": "continuous",
        "x_signal": {"kind": "preset", "preset": "step", "amplitude": 1.0, "shift": 0.0},
        "h_signal": {"kind": "expression", "expression": "delta(t - 1) + exp(-2*t)*u(t)"},
        "t_start": -1.0,
        "t_end": 5.0,
        "num_points": 600,
    }
    res = compute_convolution(payload)
    codes = {w["code"] for w in res["warnings"]}
    assert "CONTINUOUS_NUMERICAL_APPROXIMATION" in codes
    assert "BOUNDARY_TRUNCATION_WARNING" in codes
    assert "IMPULSE_NUMERICAL_APPROXIMATION" in codes


def test_unsupported_mode_raises():
    with pytest.raises(CalculatorException):
        compute_convolution({"mode": "unknown"})

