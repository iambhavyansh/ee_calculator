import pytest
from backend.app.calculators.control.state_space_to_transfer_function.logic import compute_ss_to_tf


def test_ss_to_tf_continuous_canonical():
    """
    A = [[0, 1], [-2, -3]], B = [[0], [1]], C = [[1, 0]], D = [[0]]
    -> G(s) = 1 / (s^2 + 3s + 2), dc_gain = 0.5
    """
    res = compute_ss_to_tf({
        "system": {
            "type": "ss",
            "A": [[0.0, 1.0], [-2.0, -3.0]],
            "B": [[0.0], [1.0]],
            "C": [[1.0, 0.0]],
            "D": [[0.0]],
        }
    })
    results = res["results"]
    assert results["domain"] == "continuous"
    assert results["state_order"] == 2
    assert results["tf_order"] == 2
    assert results["numerator"] == [pytest.approx(1.0)]
    assert results["denominator"] == [pytest.approx(1.0), pytest.approx(3.0), pytest.approx(2.0)]
    assert pytest.approx(results["dc_gain"]) == 0.5
    assert "s^2 + 3s + 2" in results["expression"]["text"]
    assert "\\frac{" in results["expression"]["latex"]
    assert results["hidden_modes"] == []
    assert res["warnings"] == []


def test_ss_to_tf_discrete():
    """
    Discrete A = [[0, 1], [-0.2, 0.9]], B = [[0], [1]], C = [[1, 0]], D = [[0]], dt = 0.1
    -> G(z) = 1 / (z^2 - 0.9z + 0.2), dc_gain = 1 / (1 - 0.9 + 0.2) = 10/3
    """
    res = compute_ss_to_tf({
        "system": {
            "type": "ss",
            "A": [[0.0, 1.0], [-0.2, 0.9]],
            "B": [[0.0], [1.0]],
            "C": [[1.0, 0.0]],
            "D": [[0.0]],
            "dt": 0.1,
        }
    })
    results = res["results"]
    assert results["domain"] == "discrete"
    assert results["dt"] == 0.1
    assert "G(z)" in results["expression"]["text"]
    assert pytest.approx(results["dc_gain"], rel=1e-5) == 1.0 / 0.3


def test_ss_to_tf_hidden_mode_cancellation():
    """
    Uncontrollable mode at -2 is cancelled -> state_order=2, tf_order=1, HIDDEN_MODES_CANCELLED.
    """
    res = compute_ss_to_tf({
        "system": {
            "type": "ss",
            "A": [[-1.0, 0.0], [0.0, -2.0]],
            "B": [[1.0], [0.0]],
            "C": [[1.0, 1.0]],
            "D": [[0.0]],
        }
    })
    results = res["results"]
    assert results["state_order"] == 2
    assert results["tf_order"] == 1
    assert len(results["hidden_modes"]) == 1
    assert pytest.approx(results["hidden_modes"][0]["re"], abs=1e-5) == -2.0
    assert any(w["code"] == "HIDDEN_MODES_CANCELLED" for w in res["warnings"])


def test_ss_to_tf_direct_feedthrough_and_static():
    """
    A = [[-2]], B = [[1]], C = [[2]], D = [[1]] -> G(s) = 1 + 2/(s+2) = (s + 4)/(s + 2).
    """
    res = compute_ss_to_tf({
        "system": {
            "type": "ss",
            "A": [[-2.0]],
            "B": [[1.0]],
            "C": [[2.0]],
            "D": [[1.0]],
        }
    })
    results = res["results"]
    assert results["numerator"] == [pytest.approx(1.0), pytest.approx(4.0)]
    assert results["denominator"] == [pytest.approx(1.0), pytest.approx(2.0)]
    assert pytest.approx(results["dc_gain"]) == 2.0


def test_ss_to_tf_integrator_infinite_dc_gain():
    """Double integrator -> pole at s = 0 -> dc_gain is None with INFINITE_DC_GAIN warning."""
    res = compute_ss_to_tf({
        "system": {
            "type": "ss",
            "A": [[0.0, 1.0], [0.0, 0.0]],
            "B": [[0.0], [1.0]],
            "C": [[1.0, 0.0]],
            "D": [[0.0]],
        }
    })
    assert res["results"]["dc_gain"] is None
    assert any(w["code"] == "INFINITE_DC_GAIN" for w in res["warnings"])


def test_ss_to_tf_zero_coupling():
    """Zero B and D -> G(s) = 0 with ZERO_TRANSFER_FUNCTION warning."""
    res = compute_ss_to_tf({
        "system": {
            "type": "ss",
            "A": [[-1.0]],
            "B": [[0.0]],
            "C": [[1.0]],
            "D": [[0.0]],
        }
    })
    assert res["results"]["numerator"] == [0.0]
    assert res["results"]["denominator"] == [1.0]
    assert res["results"]["expression"]["text"] == "G(s) = 0"
    assert any(w["code"] == "ZERO_TRANSFER_FUNCTION" for w in res["warnings"])

