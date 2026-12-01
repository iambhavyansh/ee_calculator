import pytest
from backend.app.calculators.control.pole_zero.logic import compute_pole_zero


def test_pole_zero_stable_continuous():
    """
    G(s) = (s + 3) / ((s + 1)(s + 2)) = (s + 3) / (s^2 + 3s + 2)
    Poles at -1, -2; zero at -3 -> strictly stable.
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0, 3.0],
            "denominator": [1.0, 3.0, 2.0],
        }
    }
    res = compute_pole_zero(payload)
    results = res["results"]

    assert results["domain"] == "continuous"
    assert results["stability_status"] == "stable"
    assert results["is_stable"] is True
    assert results["num_poles"] == 2
    assert results["num_zeros"] == 1
    assert results["unstable_pole_count"] == 0
    assert results["boundary_pole_count"] == 0
    assert res["warnings"] == []


def test_pole_zero_pure_integrator_marginally_stable():
    """
    G(s) = 1 / s -> simple pole at origin -> marginally_stable.
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 0.0],
        }
    }
    res = compute_pole_zero(payload)
    results = res["results"]

    assert results["stability_status"] == "marginally_stable"
    assert results["is_stable"] is False
    assert results["boundary_pole_count"] == 1
    assert any(w["code"] == "IMAGINARY_AXIS_POLE" for w in res["warnings"])


def test_pole_zero_double_integrator_unstable():
    """
    G(s) = 1 / s^2 -> repeated pole at origin (multiplicity 2) -> unstable.
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 0.0, 0.0],
        }
    }
    res = compute_pole_zero(payload)
    results = res["results"]

    assert results["stability_status"] == "unstable"
    assert results["is_stable"] is False
    assert results["boundary_pole_count"] == 2
    assert any(w["code"] == "REPEATED_BOUNDARY_POLE" for w in res["warnings"])

    pole_rows = [r for r in res["tables"][0]["rows"] if r["kind"] == "pole"]
    assert len(pole_rows) == 1
    assert pole_rows[0]["multiplicity"] == 2


def test_pole_zero_rhp_unstable():
    """
    G(s) = 1 / (s - 2) -> RHP pole -> unstable.
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, -2.0],
        }
    }
    res = compute_pole_zero(payload)
    results = res["results"]

    assert results["stability_status"] == "unstable"
    assert results["is_stable"] is False
    assert results["unstable_pole_count"] == 1
    assert any(w["code"] == "OPEN_LOOP_UNSTABLE" for w in res["warnings"])


def test_pole_zero_improper_transfer_function():
    """
    G(s) = (s^2 + 1) / (s + 1) -> improper TF -> 200 OK with warning.
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0, 0.0, 1.0],
            "denominator": [1.0, 1.0],
        }
    }
    res = compute_pole_zero(payload)
    assert res["results"]["num_poles"] == 1
    assert res["results"]["num_zeros"] == 2
    assert any(w["code"] == "IMPROPER_TRANSFER_FUNCTION" for w in res["warnings"])


def test_pole_zero_tf_explicit_cancellation_preserved():
    """
    For TF inputs, explicit pole-zero cancellation (s+2)/((s+1)(s+2)) stays visible
    on the pole-zero map and issues a POLE_ZERO_CANCELLATION warning.
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0, 2.0],
            "denominator": [1.0, 3.0, 2.0],
        }
    }
    res = compute_pole_zero(payload)
    assert res["results"]["num_poles"] == 2
    assert res["results"]["num_zeros"] == 1
    assert any(w["code"] == "POLE_ZERO_CANCELLATION" for w in res["warnings"])


def test_pole_zero_ss_hidden_modes_cancelled():
    """
    State-space with uncontrollable mode at -2:
    A = [[-1, 0], [0, -2]], B = [[1], [0]], C = [[1, 1]], D = [[0]]
    Minimal realization cancels -2 and emits HIDDEN_MODES_CANCELLED warning.
    """
    payload = {
        "system": {
            "type": "ss",
            "A": [[-1.0, 0.0], [0.0, -2.0]],
            "B": [[1.0], [0.0]],
            "C": [[1.0, 1.0]],
            "D": [[0.0]],
        }
    }
    res = compute_pole_zero(payload)
    results = res["results"]

    assert results["num_poles"] == 1
    assert pytest.approx(results["poles"][0]["re"], abs=1e-6) == -1.0
    hidden_warn = next((w for w in res["warnings"] if w["code"] == "HIDDEN_MODES_CANCELLED"), None)
    assert hidden_warn is not None
    assert "-2.000" in hidden_warn["message"]


def test_pole_zero_discrete_unit_circle():
    """
    Discrete systems:
    1) Pole at z = 0.5 -> stable
    2) Simple pole at z = -1 -> marginally_stable
    3) Repeated pole at z = 1 -> unstable
    4) Pole at z = 1.2 -> unstable
    """
    res_stable = compute_pole_zero({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, -0.5], "dt": 0.1}
    })
    assert res_stable["results"]["domain"] == "discrete"
    assert res_stable["results"]["stability_status"] == "stable"

    res_marginal = compute_pole_zero({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 1.0], "dt": 0.1}
    })
    assert res_marginal["results"]["stability_status"] == "marginally_stable"

    res_rep = compute_pole_zero({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, -2.0, 1.0], "dt": 0.1}
    })
    assert res_rep["results"]["stability_status"] == "unstable"
    assert any(w["code"] == "REPEATED_BOUNDARY_POLE" for w in res_rep["warnings"])

    res_out = compute_pole_zero({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, -1.2], "dt": 0.1}
    })
    assert res_out["results"]["stability_status"] == "unstable"
    assert any(w["code"] == "OPEN_LOOP_UNSTABLE" for w in res_out["warnings"])


def test_pole_zero_static_gain():
    """G(s) = 5 -> no poles, no zeros -> stable with NO_POLES_OR_ZEROS warning."""
    res = compute_pole_zero({
        "system": {"type": "tf", "numerator": [5.0], "denominator": [1.0]}
    })
    assert res["results"]["stability_status"] == "stable"
    assert res["results"]["num_poles"] == 0
    assert res["results"]["num_zeros"] == 0
    assert any(w["code"] == "NO_POLES_OR_ZEROS" for w in res["warnings"])

