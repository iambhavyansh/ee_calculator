import math
import pytest
from backend.app.calculators.control.pole_zero.logic import compute_pole_zero


def test_reference_second_order_underdamped():
    """
    Textbook 2nd-order system:
    G(s) = 25 / (s^2 + 6s + 25)
    wn = 5 rad/s, zeta = 0.6
    Poles at s = -3 +/- 4j
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [25.0],
            "denominator": [1.0, 6.0, 25.0],
        }
    }
    res = compute_pole_zero(payload)
    results = res["results"]

    assert results["stability_status"] == "stable"
    assert results["num_poles"] == 2
    assert results["num_zeros"] == 0

    poles = sorted(results["poles"], key=lambda p: p["im"], reverse=True)
    assert pytest.approx(poles[0]["re"], abs=1e-6) == -3.0
    assert pytest.approx(poles[0]["im"], abs=1e-6) == 4.0
    assert pytest.approx(poles[1]["re"], abs=1e-6) == -3.0
    assert pytest.approx(poles[1]["im"], abs=1e-6) == -4.0

    rows = res["tables"][0]["rows"]
    assert len(rows) == 2
    for row in rows:
        assert row["kind"] == "pole"
        assert pytest.approx(row["damping_ratio"], abs=1e-6) == 0.6
        assert pytest.approx(row["natural_freq"], abs=1e-6) == 5.0
        assert pytest.approx(row["magnitude"], abs=1e-6) == 5.0


def test_reference_discrete_mapped_from_continuous():
    """
    Continuous pole s = -2 with dt = 0.1 maps to z = exp(-0.2) ~= 0.81873075.
    Recovered damping_ratio = 1.0, natural_freq = 2.0 rad/s.
    """
    z_pole = math.exp(-0.2)
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, -z_pole],
            "dt": 0.1,
        }
    }
    res = compute_pole_zero(payload)
    results = res["results"]

    assert results["domain"] == "discrete"
    assert results["dt"] == 0.1
    assert results["stability_status"] == "stable"
    assert pytest.approx(results["poles"][0]["re"], abs=1e-6) == z_pole

    row = res["tables"][0]["rows"][0]
    assert pytest.approx(row["damping_ratio"], abs=1e-5) == 1.0
    assert pytest.approx(row["natural_freq"], abs=1e-5) == 2.0

