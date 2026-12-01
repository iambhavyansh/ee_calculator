import pytest
from backend.app.calculators.control.routh_hurwitz.logic import compute_routh_hurwitz


def test_routh_stable_third_order():
    """(s+1)(s+2)(s+3) = s^3 + 6s^2 + 11s + 6 -> stable, 0 sign changes."""
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 6.0, 11.0, 6.0]},
    })
    results = res["results"]
    assert results["stability_status"] == "stable"
    assert results["is_stable"] is True
    assert results["sign_changes"] == 0
    assert results["rhp_root_count"] == 0
    assert results["lhp_root_count"] == 3
    assert results["jw_root_count"] == 0
    assert results["special_cases"] == []
    assert res["plots"] == []
    assert len(res["tables"]) == 1
    assert res["tables"][0]["id"] == "routh-array"


def test_routh_special_case_1_zero_in_first_column():
    """
    s^5 + 2s^4 + 2s^3 + 4s^2 + 11s + 10
    Special Case 1 (zero in first column at s^3 row), 2 sign changes -> 2 RHP roots.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 2.0, 2.0, 4.0, 11.0, 10.0]},
    })
    results = res["results"]
    assert results["stability_status"] == "unstable"
    assert results["is_stable"] is False
    assert results["sign_changes"] == 2
    assert results["rhp_root_count"] == 2
    assert "zero_in_first_column" in results["special_cases"]
    assert any(w["code"] == "ROUTH_ZERO_IN_FIRST_COLUMN" for w in res["warnings"])

    rows = res["tables"][0]["rows"]
    s3_row = next(r for r in rows if r["row_label"] == "s^3")
    assert s3_row["c0"] == "ε"


def test_routh_special_case_2_row_of_zeros_marginal():
    """
    s^3 + 2s^2 + 3s + 6 = (s + 2)(s^2 + 3)
    Row of zeros at s^1 -> auxiliary 2s^2 + 6 -> 0 RHP roots, 2 jω roots -> marginally_stable.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 2.0, 3.0, 6.0]},
    })
    results = res["results"]
    assert results["stability_status"] == "marginally_stable"
    assert results["is_stable"] is False
    assert results["sign_changes"] == 0
    assert results["rhp_root_count"] == 0
    assert results["jw_root_count"] == 2
    assert results["lhp_root_count"] == 1
    assert "row_of_zeros" in results["special_cases"]
    assert len(results["auxiliary_polynomials"]) == 1
    assert any(w["code"] == "ROUTH_ROW_OF_ZEROS" for w in res["warnings"])


def test_routh_special_case_2_symmetric_real_roots():
    """
    s^4 - 1 = (s - 1)(s + 1)(s^2 + 1)
    Row of zeros at s^3 AND zero in first column at s^2 -> 1 RHP, 2 jω, 1 LHP -> unstable.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 0.0, 0.0, 0.0, -1.0]},
    })
    results = res["results"]
    assert results["stability_status"] == "unstable"
    assert results["sign_changes"] == 1
    assert results["rhp_root_count"] == 1
    assert results["jw_root_count"] == 2
    assert results["lhp_root_count"] == 1
    assert "row_of_zeros" in results["special_cases"]
    assert "zero_in_first_column" in results["special_cases"]


def test_routh_repeated_jw_roots_unstable():
    """
    (s^2 + 1)^2 = s^4 + 2s^2 + 1
    0 sign changes, but repeated jω roots -> unstable with REPEATED_BOUNDARY_POLE warning.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 0.0, 2.0, 0.0, 1.0]},
    })
    results = res["results"]
    assert results["stability_status"] == "unstable"
    assert results["is_stable"] is False
    assert results["sign_changes"] == 0
    assert results["jw_root_count"] == 4
    assert any(w["code"] == "REPEATED_BOUNDARY_POLE" for w in res["warnings"])


def test_routh_origin_root_marginally_stable():
    """
    s^3 + 3s^2 + 2s = s(s + 1)(s + 2)
    Root at s = 0 -> row of zeros at s^0 -> marginally_stable.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 3.0, 2.0, 0.0]},
    })
    results = res["results"]
    assert results["stability_status"] == "marginally_stable"
    assert results["jw_root_count"] == 1
    assert results["lhp_root_count"] == 2


def test_routh_closed_loop_target():
    """
    G(s) = 60 / (s^3 + 6s^2 + 11s + 6)
    Closed-loop char poly: s^3 + 6s^2 + 11s + 66 -> critical gain K=60 -> marginally_stable.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [60.0], "denominator": [1.0, 6.0, 11.0, 6.0]},
        "characteristic_target": "closed_loop",
    })
    results = res["results"]
    assert results["characteristic_target"] == "closed_loop"
    assert results["stability_status"] == "marginally_stable"
    assert results["jw_root_count"] == 2
    assert results["rhp_root_count"] == 0


def test_routh_state_space_hidden_modes():
    """State space with hidden mode at -2 emits HIDDEN_MODES_CANCELLED."""
    res = compute_routh_hurwitz({
        "system": {
            "type": "ss",
            "A": [[-1.0, 0.0], [0.0, -2.0]],
            "B": [[1.0], [0.0]],
            "C": [[1.0, 1.0]],
            "D": [[0.0]],
        }
    })
    results = res["results"]
    assert results["stability_status"] == "stable"
    assert results["lhp_root_count"] == 1
    hidden_warn = next((w for w in res["warnings"] if w["code"] == "HIDDEN_MODES_CANCELLED"), None)
    assert hidden_warn is not None
    assert "-2.000" in hidden_warn["message"]


def test_routh_constant_polynomial():
    """Degree 0 polynomial [5.0] -> stable with CONSTANT_POLYNOMIAL warning."""
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [5.0]},
    })
    assert res["results"]["stability_status"] == "stable"
    assert any(w["code"] == "CONSTANT_POLYNOMIAL" for w in res["warnings"])

