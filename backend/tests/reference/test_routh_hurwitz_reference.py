import pytest
from backend.app.calculators.control.routh_hurwitz.logic import compute_routh_hurwitz


def test_reference_nise_unstable_fourth_order():
    """
    Textbook example (Nise, Control Systems Engineering):
    P(s) = s^4 + s^3 + 2s^2 + 2s + 3
    Row s^4: 1, 2, 3
    Row s^3: 1, 2
    Row s^2: 0 (replaced by eps), 3
    Row s^1: (2*eps - 3)/eps -> negative as eps -> 0+
    Row s^0: 3 -> positive
    First column signs: +, +, +, -, + -> 2 sign changes -> 2 RHP roots, 2 LHP roots.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 1.0, 2.0, 2.0, 3.0]},
    })
    results = res["results"]

    assert results["stability_status"] == "unstable"
    assert results["sign_changes"] == 2
    assert results["rhp_root_count"] == 2
    assert results["lhp_root_count"] == 2
    assert results["jw_root_count"] == 0
    assert results["special_cases"] == ["zero_in_first_column"]

    rows = res["tables"][0]["rows"]
    assert rows[0]["c0"] == pytest.approx(1.0)
    assert rows[0]["c1"] == pytest.approx(2.0)
    assert rows[0]["c2"] == pytest.approx(3.0)
    assert rows[1]["c0"] == pytest.approx(1.0)
    assert rows[1]["c1"] == pytest.approx(2.0)
    assert rows[2]["c0"] == "ε"
    assert rows[2]["c1"] == pytest.approx(3.0)
    assert rows[3]["c0"] < 0
    assert rows[4]["c0"] == pytest.approx(3.0)


def test_reference_nise_fifth_order_row_of_zeros():
    """
    Textbook example (Nise Ch. 6):
    P(s) = s^5 + 7s^4 + 6s^3 + 42s^2 + 8s + 56
    = (s + 7)(s^2 + 2)(s^2 + 4)
    Row s^5: 1, 6, 8
    Row s^4: 7, 42, 56
    Row s^3: 0, 0 -> Row of zeros! Auxiliary A(s) = 7s^4 + 42s^2 + 56
    dA/ds = 28s^3 + 84s -> Row s^3: 28, 84
    Row s^2: 21, 56
    Row s^1: (21*84 - 28*56)/21 = 9.333...
    Row s^0: 56
    0 sign changes -> 0 RHP, 4 jω roots, 1 LHP root -> marginally_stable.
    """
    res = compute_routh_hurwitz({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 7.0, 6.0, 42.0, 8.0, 56.0]},
    })
    results = res["results"]

    assert results["stability_status"] == "marginally_stable"
    assert results["sign_changes"] == 0
    assert results["rhp_root_count"] == 0
    assert results["jw_root_count"] == 4
    assert results["lhp_root_count"] == 1
    assert results["special_cases"] == ["row_of_zeros"]
    assert results["auxiliary_polynomials"][0]["row_label"] == "s^4"

