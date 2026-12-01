import pytest
from backend.app.calculators.control.bode.logic import compute_bode


def test_reference_third_order_margins():
    """
    Textbook 3rd order system:
    G(s) = 10 / ((s + 1)(s + 2)(s + 3)) = 10 / (s^3 + 6s^2 + 11s + 6)
    Critical gain Kcrit = 60.
    With K = 10:
    - Phase crossover frequency w_pc = sqrt(11) ~= 3.3166 rad/s
    - Gain margin = 60 / 10 = 6.0 ~= 15.563 dB
    - Gain crossover frequency w_cp ~= 1.0 rad/s
    - Phase margin ~= 90.0 deg (closed-loop stable)
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [10.0],
            "denominator": [1.0, 6.0, 11.0, 6.0],
        },
        "omega_start": 0.1,
        "omega_end": 10.0,
        "num_points": 500,
    }
    result = compute_bode(payload)
    results = result["results"]

    assert results["is_stable"] is True
    assert results["gain_margin_db"] is not None
    assert pytest.approx(results["gain_margin_db"], abs=0.2) == 15.56
    assert results["gain_margin_freq"] is not None
    assert pytest.approx(results["gain_margin_freq"], abs=0.1) == 3.32
    assert results["phase_margin_deg"] is not None
    assert pytest.approx(results["phase_margin_deg"], abs=1.0) == 90.0
    assert results["phase_margin_freq"] is not None
    assert pytest.approx(results["phase_margin_freq"], abs=0.1) == 1.0


def test_reference_integrator_system():
    """
    G(s) = 1 / s
    - Magnitude slope: -20 dB/decade exactly
    - Phase: -90 deg across all frequencies
    - Gain crossover at w = 1.0 rad/s
    - Phase margin: 180 - 90 = 90 deg
    - Imaginary axis pole at s = 0 -> IMAGINARY_AXIS_POLE warning
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 0.0],
        },
        "omega_start": 0.1,
        "omega_end": 10.0,
        "num_points": 100,
    }
    result = compute_bode(payload)
    results = result["results"]
    warnings = result["warnings"]

    assert any(w["code"] == "IMAGINARY_AXIS_POLE" for w in warnings)
    assert results["phase_margin_deg"] is not None
    assert pytest.approx(results["phase_margin_deg"], abs=1.0) == 90.0
    assert pytest.approx(results["phase_margin_freq"], abs=0.1) == 1.0

    plot_data = result["plots"][0]["data"]
    w = plot_data["frequency"]
    mag = plot_data["magnitude_db"]
    phase = plot_data["phase_deg"]

    # At w=0.1: mag = 20 dB
    assert pytest.approx(mag[0], abs=0.5) == 20.0
    # At w=1.0: mag = 0 dB
    idx_1 = min(range(len(w)), key=lambda i: abs(w[i] - 1.0))
    assert pytest.approx(mag[idx_1], abs=0.5) == 0.0
    # At w=10.0: mag = -20 dB
    assert pytest.approx(mag[-1], abs=0.5) == -20.0

    # Phase is -90 deg everywhere
    for p in phase:
        assert pytest.approx(p, abs=1.0) == -90.0

