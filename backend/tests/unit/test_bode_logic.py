import pytest
from backend.app.calculators.control.bode.logic import compute_bode


def test_bode_first_order_lag():
    """
    G(s) = 1 / (s + 1)
    - DC gain (w=0): 0 dB, Phase: 0 deg
    - Corner freq (w=1): -3.01 dB, Phase: -45 deg
    - High freq (w=100): approx -40 dB, Phase: -90 deg
    - Gain margin: infinite (phase never crosses -180 deg)
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
        "omega_start": 0.01,
        "omega_end": 100.0,
        "num_points": 500,
    }
    result = compute_bode(payload)
    results = result["results"]

    assert results["is_stable"] is True
    assert len(results["poles"]) == 1
    assert pytest.approx(results["poles"][0]["re"]) == -1.0
    assert results["gain_margin_db"] is None  # Infinite gain margin
    assert any(w["code"] == "INFINITE_GAIN_MARGIN" for w in result["warnings"])

    # Check bandwidth approx 2.0 rad/s for closed loop 1 / (s + 2)
    assert results["bandwidth_freq"] is not None
    assert pytest.approx(results["bandwidth_freq"], abs=0.1) == 2.0

    plot_data = result["plots"][0]["data"]
    w = plot_data["frequency"]
    mag = plot_data["magnitude_db"]
    phase = plot_data["phase_deg"]

    assert len(w) == 500
    # First point near DC
    assert pytest.approx(mag[0], abs=0.1) == 0.0
    assert pytest.approx(phase[0], abs=1.0) == 0.0

    # Find point closest to corner frequency w = 1.0
    idx_corner = min(range(len(w)), key=lambda i: abs(w[i] - 1.0))
    assert pytest.approx(mag[idx_corner], abs=0.2) == -3.01
    assert pytest.approx(phase[idx_corner], abs=1.5) == -45.0


def test_bode_second_order_resonance():
    """
    Underdamped 2nd order: G(s) = 100 / (s^2 + 2s + 100)
    wn = 10, zeta = 0.1
    Resonance peak at wr = wn * sqrt(1 - 2*zeta^2) ~= 9.899
    Peak magnitude: 1 / (2*zeta*sqrt(1 - zeta^2)) ~= 5.025 ~= 14.02 dB
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [100.0],
            "denominator": [1.0, 2.0, 100.0],
        },
        "omega_start": 1.0,
        "omega_end": 100.0,
        "num_points": 1000,
    }
    result = compute_bode(payload)
    plot_data = result["plots"][0]["data"]
    w = plot_data["frequency"]
    mag = plot_data["magnitude_db"]

    peak_mag = max(mag)
    assert pytest.approx(peak_mag, abs=0.5) == 14.0

    peak_idx = mag.index(peak_mag)
    assert pytest.approx(w[peak_idx], abs=0.5) == 9.9


def test_bode_discrete_system():
    """
    Discrete system: G(z) = 0.2 / (z - 0.8), dt = 0.1
    DC gain: 0.2 / (1 - 0.8) = 1.0 (0 dB)
    Frequency grid must not exceed Nyquist frequency pi / dt ~= 31.4 rad/s
    """
    payload = {
        "system": {
            "type": "tf",
            "numerator": [0.2],
            "denominator": [1.0, -0.8],
            "dt": 0.1,
        },
        "num_points": 200,
    }
    result = compute_bode(payload)
    plot_data = result["plots"][0]["data"]
    w = plot_data["frequency"]
    mag = plot_data["magnitude_db"]

    assert w[-1] < (3.14159 / 0.1)
    assert pytest.approx(mag[0], abs=0.2) == 0.0


def test_bode_state_space_hidden_modes():
    """
    State space with uncontrollable hidden mode:
    A = [[-1, 0], [0, -2]], B = [[1], [0]], C = [[1, 1]], D = [[0]]
    Mode at -2 is uncontrollable and cancelled.
    Should issue HIDDEN_MODES_CANCELLED warning.
    """
    payload = {
        "system": {
            "type": "ss",
            "A": [[-1.0, 0.0], [0.0, -2.0]],
            "B": [[1.0], [0.0]],
            "C": [[1.0, 1.0]],
            "D": [[0.0]],
        },
    }
    result = compute_bode(payload)
    warnings = result["warnings"]

    hidden_warn = next((w for w in warnings if w["code"] == "HIDDEN_MODES_CANCELLED"), None)
    assert hidden_warn is not None
    assert "-2.0" in hidden_warn["message"]

