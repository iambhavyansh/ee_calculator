import math
import pytest
from backend.app.calculators.control.root_locus.logic import compute_root_locus


def test_reference_third_order_root_locus():
    """
    Textbook 3rd-order system:
    G(s) = 1 / ((s+1)(s+2)(s+3)) = 1 / (s^3 + 6s^2 + 11s + 6)
    - Asymptotes: 3, centroid = -2.0, angles = [60, 180, 300] deg
    - Breakaway point: -2 + sqrt(3)/3 ~= -1.42265, K = 2/(3*sqrt(3)) ~= 0.3849
    - Imaginary-axis crossings: s = +/- j*sqrt(11) ~= +/- 3.31662j, K = 60.0
    """
    res = compute_root_locus({
        "system": {"type": "tf", "numerator": [1.0], "denominator": [1.0, 6.0, 11.0, 6.0]},
    })
    results = res["results"]

    assert results["asymptotes"]["count"] == 3
    assert pytest.approx(results["asymptotes"]["centroid"], abs=1e-6) == -2.0
    assert results["asymptotes"]["angles_deg"] == [60.0, 180.0, 300.0]

    assert len(results["breakaway_points"]) == 1
    bp = results["breakaway_points"][0]
    assert pytest.approx(bp["point"]["re"], abs=1e-4) == -2.0 + math.sqrt(3.0) / 3.0
    assert pytest.approx(bp["point"]["im"], abs=1e-6) == 0.0
    assert pytest.approx(bp["gain"], abs=1e-4) == 2.0 / (3.0 * math.sqrt(3.0))

    jw = results["imaginary_axis_crossings"]
    assert len(jw) == 2
    for c in jw:
        assert pytest.approx(c["point"]["re"], abs=1e-6) == 0.0
        assert pytest.approx(abs(c["point"]["im"]), abs=1e-4) == math.sqrt(11.0)
        assert pytest.approx(c["gain"], abs=1e-4) == 60.0


def test_reference_breakaway_and_breakin():
    """
    Textbook system (Nise): G(s) = (s + 3) / (s(s + 1)) = (s + 3) / (s^2 + s)
    dK/ds = 0 -> s^2 + 6s + 3 = 0 -> s = -3 +/- sqrt(6)
    - Breakaway at -3 + sqrt(6) ~= -0.55051, K ~= 0.10102
    - Break-in at -3 - sqrt(6) ~= -5.44949, K ~= 9.89898
    """
    res = compute_root_locus({
        "system": {"type": "tf", "numerator": [1.0, 3.0], "denominator": [1.0, 1.0, 0.0]},
    })
    bps = sorted(res["results"]["breakaway_points"], key=lambda x: x["point"]["re"], reverse=True)
    assert len(bps) == 2
    assert pytest.approx(bps[0]["point"]["re"], abs=1e-4) == -3.0 + math.sqrt(6.0)
    assert pytest.approx(bps[1]["point"]["re"], abs=1e-4) == -3.0 - math.sqrt(6.0)

