import math
import pytest

from backend.app.calculators.signals.waveform.logic import compute_waveform
from backend.app.core.errors import CalculatorException


def test_waveform_periodic_types_and_metrics():
    # Sine wave: A=10, RMS=10/sqrt(2), crest_factor=sqrt(2), form_factor=pi/(2*sqrt(2))
    res_sine = compute_waveform(
        {"waveform_type": "sine", "amplitude": 10.0, "frequency_hz": 50.0, "num_points": 2001}
    )
    r = res_sine["results"]
    assert abs(r["rms_value"] - 10.0 / math.sqrt(2.0)) < 1e-3
    assert abs(r["crest_factor"] - math.sqrt(2.0)) < 1e-3
    assert abs(r["mean_value"]) < 1e-3
    assert abs(r["period_s"] - 0.02) < 1e-9

    # Square wave 50% duty -> RMS == |amplitude|
    res_sq = compute_waveform(
        {"waveform_type": "square", "amplitude": 4.0, "frequency_hz": 10.0, "duty_cycle": 0.5, "num_points": 2001}
    )
    assert abs(res_sq["results"]["rms_value"] - 4.0) < 0.02
    assert abs(res_sq["results"]["peak_to_peak"] - 8.0) < 1e-9

    # Triangle wave -> RMS == A / sqrt(3)
    res_tri = compute_waveform(
        {"waveform_type": "triangle", "amplitude": 6.0, "frequency_hz": 10.0, "num_points": 2001}
    )
    assert abs(res_tri["results"]["rms_value"] - 6.0 / math.sqrt(3.0)) < 0.02

    # Pulse train 25% duty unipolar (0..8) -> mean = 2, RMS = 8 * sqrt(0.25) = 4
    res_pt = compute_waveform(
        {"waveform_type": "pulse_train", "amplitude": 8.0, "frequency_hz": 10.0, "duty_cycle": 0.25, "num_points": 2401}
    )
    assert abs(res_pt["results"]["mean_value"] - 2.0) < 0.05
    assert abs(res_pt["results"]["rms_value"] - 4.0) < 0.08


def test_waveform_impulse_warning_and_three_phase():
    res_imp = compute_waveform(
        {"waveform_type": "impulse", "amplitude": 3.0, "delay_s": 1.0, "t_start": 0.0, "t_end": 2.0, "num_points": 201}
    )
    assert any(w["code"] == "IMPULSE_NUMERICAL_APPROXIMATION" for w in res_imp["warnings"])
    assert res_imp["results"]["peak_positive"] > 100.0

    # Three-phase balanced 230Vrms peak (~325V) ABC vs ACB
    res_3p = compute_waveform(
        {"waveform_type": "three_phase", "amplitude": 100.0, "frequency_hz": 50.0, "phase_sequence": "ABC", "num_points": 1201}
    )
    series = res_3p["plots"][0]["data"]["series"]
    assert len(series) == 3
    assert [s["name"] for s in series] == ["Phase A", "Phase B", "Phase C"]
    assert len(res_3p["tables"][0]["rows"]) == 3
    # Sum of balanced 3 phases is identically zero at every instant
    for a, b, c in zip(series[0]["values"], series[1]["values"], series[2]["values"]):
        assert abs(a + b + c) < 1e-9
    assert abs(res_3p["results"]["line_to_line_rms"] - math.sqrt(3.0) * res_3p["results"]["rms_value"]) < 1e-6


def test_unsupported_waveform_raises():
    with pytest.raises(CalculatorException):
        compute_waveform({"waveform_type": "pwm"})
