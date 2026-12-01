import math
import pytest
from backend.app.calculators.control.root_locus.logic import compute_root_locus


def test_root_locus_second_order_breakaway():
    """
    G(s) = 1 / (s(s + 2)) = 1 / (s^2 + 2s)
    - Poles at 0, -2
    - Asymptotes: 2, centroid = -1, angles = [90, 270]
    - Breakaway at s = -1, K = 1
    - No jw crossings for K > 0 (except origin at K=0)
    """
    res = compute_root_locus({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 2.0, 0.0]},
    })
    results = res["results"]

    assert results["domain"] == "continuous"
    assert results["num_branches"] == 2
    assert results["asymptotes"]["count"] == 2
    assert pytest.approx(results["asymptotes"]["centroid"], abs=1e-6) == -1.0
    assert results["asymptotes"]["angles_deg"] == [90.0, 270.0]

    assert len(results["breakaway_points"]) == 1
    bp = results["breakaway_points"][0]
    assert pytest.approx(bp["point"]["re"], abs=1e-5) == -1.0
    assert pytest.approx(bp["point"]["im"], abs=1e-5) == 0.0
    assert pytest.approx(bp["gain"], abs=1e-5) == 1.0


def test_root_locus_double_integrator():
    """G(s) = 1 / s^2 -> repeated pole at origin, breakaway at (0,0) with K=0."""
    res = compute_root_locus({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 0.0, 0.0]},
    })
    results = res["results"]
    assert results["num_branches"] == 2
    assert any(
        abs(bp["point"]["re"]) < 1e-5 and abs(bp["point"]["im"]) < 1e-5 and abs(bp["gain"]) < 1e-5
        for bp in results["breakaway_points"]
    )


def test_root_locus_equal_degree_no_asymptotes():
    """G(s) = (s + 2) / (s + 1) -> n - m = 0 -> 0 asymptotes."""
    res = compute_root_locus({
        "system": {"type": "tf", "numerator": [1.0, 2.0], "denominator": [1.0, 1.0]},
    })
    results = res["results"]
    assert results["num_branches"] == 1
    assert results["asymptotes"]["count"] == 0
    assert results["asymptotes"]["centroid"] is None
    assert results["asymptotes"]["angles_deg"] == []


def test_root_locus_discrete_unit_circle_crossing():
    """
    G(z) = 1 / ((z - 0.5)(z - 0.8)) = 1 / (z^2 - 1.3z + 0.4), dt = 0.1
    Unit circle crossings at z = 0.65 +/- j*sqrt(1 - 0.65^2) with K = 0.6.
    """
    res = compute_root_locus({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, -1.3, 0.4], "dt": 0.1},
    })
    results = res["results"]
    assert results["domain"] == "discrete"
    assert results["dt"] == 0.1

    crossings = results["stability_boundary_crossings"]
    assert len(crossings) == 2
    expected_im = math.sqrt(1.0 - 0.65 ** 2)
    for c in crossings:
        assert pytest.approx(c["point"]["re"], abs=1e-5) == 0.65
        assert pytest.approx(abs(c["point"]["im"]), abs=1e-5) == expected_im
        assert pytest.approx(c["gain"], abs=1e-5) == 0.6


def test_root_locus_improper_and_constant_warnings():
    res_imp = compute_root_locus({
        "system": {"type": "tf", "numerator": [1.0, 0.0, 1.0], "denominator": [1.0, 1.0]},
    })
    assert res_imp["results"]["num_branches"] == 0
    assert any(w["code"] == "IMPROPER_TRANSFER_FUNCTION" for w in res_imp["warnings"])

    res_const = compute_root_locus({
        "system": {"type": "tf", "numerator": [5.0], "denominator": [1.0]},
    })
    assert res_const["results"]["num_branches"] == 0
    assert any(w["code"] == "NO_OPEN_LOOP_POLES" for w in res_const["warnings"])


def test_root_locus_state_space_hidden_modes():
    res = compute_root_locus({
        "system": {
            "type": "ss",
            "A": [[-1.0, 0.0], [0.0, -2.0]],
            "B": [[1.0], [0.0]],
            "C": [[1.0, 1.0]],
            "D": [[0.0]],
        }
    })
    assert res["results"]["num_branches"] == 1
    hidden_warn = next((w for w in res["warnings"] if w["code"] == "HIDDEN_MODES_CANCELLED"), None)
    assert hidden_warn is not None
    assert "-2.000" in hidden_warn["message"]

