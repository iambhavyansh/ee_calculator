import math
import numpy as np

from backend.app.calculators.signals.waveform.logic import compute_waveform


def test_reference_half_and_full_wave_rectifier_rms_and_dc():
    """
    Analytical rectifier formulas (exact over integer number of cycles):
    Half-wave: V_dc = V_p / pi, V_rms = V_p / 2
    Full-wave: V_dc = 2*V_p / pi, V_rms = V_p / sqrt(2)
    """
    vp = 12.0
    res_hw = compute_waveform(
        {"waveform_type": "half_wave", "amplitude": vp, "frequency_hz": 50.0, "num_points": 3001}
    )
    assert abs(res_hw["results"]["mean_value"] - vp / math.pi) < 0.02
    assert abs(res_hw["results"]["rms_value"] - vp / 2.0) < 0.02

    res_fw = compute_waveform(
        {"waveform_type": "full_wave", "amplitude": vp, "frequency_hz": 50.0, "num_points": 3001}
    )
    assert abs(res_fw["results"]["mean_value"] - 2.0 * vp / math.pi) < 0.02
    assert abs(res_fw["results"]["rms_value"] - vp / math.sqrt(2.0)) < 0.02


def test_reference_impulse_unit_area_integral():
    """Integral of numerical impulse approximation over [t_start, t_end] equals amplitude."""
    amp = 5.0
    res = compute_waveform(
        {
            "waveform_type": "impulse",
            "amplitude": amp,
            "delay_s": 2.0,
            "t_start": 0.0,
            "t_end": 4.0,
            "num_points": 401,
        }
    )
    t = np.asarray(res["plots"][0]["data"]["t"])
    y = np.asarray(res["plots"][0]["data"]["series"][0]["values"])
    area = float(np.trapezoid(y, t) if hasattr(np, "trapezoid") else np.trapz(y, t))
    assert abs(area - amp) < 1e-6
