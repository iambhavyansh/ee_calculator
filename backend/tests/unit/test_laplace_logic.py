import math
import pytest

from backend.app.calculators.signals.laplace.logic import compute_laplace
from backend.app.core.errors import CalculatorException


def test_laplace_forward_damped_cosine_preset():
    payload = {
        "operation": "forward",
        "input": {
            "kind": "preset",
            "preset": "damped_cosine",
            "amplitude": 1.0,
            "decay": 2.0,
            "omega": 4.0,
            "shift": 0.0,
        },
        "t_start": 0.0,
        "t_end": 4.0,
        "num_points": 100,
    }
    res = compute_laplace(payload)
    r = res["results"]

    assert r["operation"] == "forward"
    assert r["output_expression"] is not None
    assert len(r["poles"]) == 2
    assert all(abs(p["re"] - (-2.0)) < 1e-9 for p in r["poles"])
    assert sorted(abs(p["im"]) for p in r["poles"]) == [4.0, 4.0]
    assert r["roc"]["sigma_min"] == -2.0
    assert abs(r["initial_value"] - 1.0) < 1e-9
    assert abs(r["final_value"]) < 1e-9
    # Complex conjugate poles expand into two first-order complex terms
    assert r["partial_fraction_latex"] is not None
    assert "+" in r["partial_fraction_latex"]
    assert "4 i" in r["partial_fraction_latex"]
    assert len(res["plots"]) == 1
    assert res["plots"][0]["type"] == "laplace_waveform"


def test_laplace_forward_impulse_and_causal_warning():
    res_imp = compute_laplace(
        {
            "operation": "forward",
            "input": {"kind": "expression", "expression": "delta(t - 2)"},
            "t_start": 0.0,
            "t_end": 4.0,
            "num_points": 100,
        }
    )
    assert "exp(-2*s)" in res_imp["results"]["output_expression"]["text"]
    assert res_imp["results"]["roc"]["sigma_min"] is None
    assert "All s" in res_imp["results"]["roc"]["condition"]
    assert any(w["code"] == "IMPULSE_NUMERICAL_APPROXIMATION" for w in res_imp["warnings"])

    res_no_u = compute_laplace(
        {
            "operation": "forward",
            "input": {"kind": "expression", "expression": "t**2 * exp(-3*t)"},
            "t_start": 0.0,
            "t_end": 4.0,
            "num_points": 100,
        }
    )
    assert res_no_u["results"]["roc"]["sigma_min"] == -3.0
    assert any(w["code"] == "CAUSAL_UNILATERAL_ASSUMPTION" for w in res_no_u["warnings"])


def test_laplace_inverse_repeated_poles_and_final_value():
    payload = {
        "operation": "inverse",
        "input": {"kind": "expression", "expression": "(s + 1) / (s * (s + 2)**2)"},
        "t_start": 0.0,
        "t_end": 5.0,
        "num_points": 100,
    }
    res = compute_laplace(payload)
    r = res["results"]

    assert r["partial_fraction_latex"] is not None
    assert abs(r["initial_value"]) < 1e-9
    assert abs(r["final_value"] - 0.25) < 1e-9
    assert len(r["poles"]) == 3
    assert len(res["tables"]) == 1


def test_laplace_inverse_delayed_rational_and_marginal_final_value():
    res_delay = compute_laplace(
        {
            "operation": "inverse",
            "input": {"kind": "rational", "numerator": [1.0], "denominator": [1.0, 0.0], "delay": 2.0},
            "t_start": 0.0,
            "t_end": 5.0,
            "num_points": 100,
        }
    )
    assert "Heaviside(t - 2)" in res_delay["results"]["output_expression"]["text"]

    # Marginal cosine -> poles on jw axis -> FVT must be None
    res_cos = compute_laplace(
        {
            "operation": "inverse",
            "input": {"kind": "rational", "numerator": [1.0, 0.0], "denominator": [1.0, 0.0, 4.0]},
            "t_start": 0.0,
            "t_end": 5.0,
            "num_points": 100,
        }
    )
    assert res_cos["results"]["final_value"] is None


def test_unsupported_operation_raises():
    with pytest.raises(CalculatorException):
        compute_laplace({"operation": "invalid", "input": {"kind": "expression", "expression": "1"}})

