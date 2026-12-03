import math
import pytest

from backend.app.calculators.signals.z_transform.logic import compute_z_transform
from backend.app.core.errors import CalculatorException


def test_z_transform_forward_damped_cosine_preset():
    res = compute_z_transform(
        {
            "operation": "forward",
            "input": {
                "kind": "preset",
                "preset": "damped_cosine",
                "amplitude": 1.0,
                "base": 0.5,
                "omega": math.pi / 3.0,
                "shift": 0,
            },
            "n_end": 15,
        }
    )
    r = res["results"]
    assert r["operation"] == "forward"
    assert r["output_expression"] is not None
    assert r["is_bibo_stable"] is True
    assert abs(r["roc"]["radius_min"] - 0.5) < 1e-6
    assert abs(r["initial_value"] - 1.0) < 1e-9
    assert abs(r["final_value"]) < 1e-9
    assert len(res["plots"]) == 2
    assert res["plots"][0]["type"] == "z_sequence"
    assert res["plots"][1]["type"] == "z_pole_zero"


def test_z_transform_forward_sequence_and_negative_index_warning():
    res = compute_z_transform(
        {
            "operation": "forward",
            "input": {"kind": "sequence", "values": [9.0, 2.0, -3.0, 4.0], "start_index": -1},
            "n_end": 10,
        }
    )
    r = res["results"]
    assert any(w["code"] == "UNILATERAL_NEGATIVE_INDICES_IGNORED" for w in res["warnings"])
    # n = -1 dropped -> [2, -3, 4] at n = 0, 1, 2
    seq = res["plots"][0]["data"]["values"]
    assert seq[:4] == [2.0, -3.0, 4.0, 0.0]
    assert abs(r["initial_value"] - 2.0) < 1e-9


def test_z_transform_inverse_step_and_repeated_pole():
    # Step with pole on unit circle -> unstable/marginal -> FVT valid (1/(1-z^-1) -> 1), is_bibo_stable = False
    res_step = compute_z_transform(
        {
            "operation": "inverse",
            "input": {"kind": "rational", "numerator": [1.0], "denominator": [1.0, -1.0], "convention": "z_inv"},
            "n_end": 8,
        }
    )
    assert res_step["results"]["is_bibo_stable"] is False
    assert abs(res_step["results"]["final_value"] - 1.0) < 1e-9
    assert all(abs(v - 1.0) < 1e-9 for v in res_step["plots"][0]["data"]["values"])

    # Repeated pole z / (z - 0.5)^2 -> n * 0.5^(n-1)
    res_rep = compute_z_transform(
        {
            "operation": "inverse",
            "input": {"kind": "expression", "expression": "z / (z - 0.5)**2"},
            "n_end": 10,
        }
    )
    vals = res_rep["plots"][0]["data"]["values"]
    for n in range(6):
        expected = 0.0 if n == 0 else n * (0.5 ** (n - 1))
        assert abs(vals[n] - expected) < 1e-9


def test_z_transform_improper_noncausal_warning():
    res = compute_z_transform(
        {
            "operation": "inverse",
            "input": {"kind": "expression", "expression": "z**2 / (z - 0.5)"},
            "n_end": 10,
        }
    )
    assert any(w["code"] == "IMPROPER_NONCAUSAL_WARNING" for w in res["warnings"])


def test_unsupported_operation_raises():
    with pytest.raises(CalculatorException):
        compute_z_transform({"operation": "invalid", "input": {"kind": "expression", "expression": "1"}})
