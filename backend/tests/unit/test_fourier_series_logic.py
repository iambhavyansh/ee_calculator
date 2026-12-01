import math
import pytest

from backend.app.calculators.signals.fourier_series.logic import compute_fourier_series
from backend.app.core.errors import CalculatorException


def test_square_wave_fourier_coefficients_and_symmetry():
    payload = {
        "input": {
            "type": "preset",
            "preset": "square",
            "period": 2.0,
            "amplitude": 1.0,
            "duty_cycle": 0.5,
            "dc_offset": 0.0,
        },
        "num_harmonics": 7,
        "num_plot_points": 400,
    }
    res = compute_fourier_series(payload)
    r = res["results"]

    assert abs(r["a0"]) < 1e-12
    assert r["symmetry"] == "odd"
    assert abs(r["rms_value"] - 1.0) < 1e-6
    for n_idx in range(7):
        n = n_idx + 1
        assert abs(r["an"][n_idx]) < 1e-12
        expected_bn = (4.0 / (math.pi * n)) if n % 2 == 1 else 0.0
        assert abs(r["bn"][n_idx] - expected_bn) < 1e-11

    codes = {w["code"] for w in res["warnings"]}
    assert "GIBBS_DISCONTINUITY_WARNING" in codes
    assert len(res["plots"]) == 2
    assert res["plots"][0]["type"] == "fourier_reconstruction"
    assert len(res["plots"][0]["data"]["t"]) == 400
    assert res["plots"][1]["type"] == "fourier_spectrum"
    assert len(res["tables"][0]["rows"]) == 8  # n = 0..7


def test_triangle_wave_no_discontinuity_warning():
    payload = {
        "input": {
            "type": "preset",
            "preset": "triangle",
            "period": 4.0,
            "amplitude": 2.0,
            "duty_cycle": 0.5,
            "dc_offset": 0.0,
        },
        "num_harmonics": 5,
        "num_plot_points": 200,
    }
    res = compute_fourier_series(payload)
    r = res["results"]

    assert abs(r["a0"]) < 1e-12
    assert r["symmetry"] == "odd"
    for n in range(1, 6):
        assert abs(r["an"][n - 1]) < 1e-12
        expected_bn = (8.0 * 2.0 / ((math.pi ** 2) * (n ** 2))) * math.sin(n * math.pi / 2.0)
        assert abs(r["bn"][n - 1] - expected_bn) < 1e-10

    assert res["warnings"] == []


def test_piecewise_cosine_even_and_parseval_unity():
    payload = {
        "input": {
            "type": "piecewise",
            "period": 2.0,
            "t_start": -1.0,
            "segments": [
                {"start": -1.0, "end": 1.0, "expression": "3 * cos(pi * t)"}
            ],
        },
        "num_harmonics": 6,
        "num_plot_points": 200,
    }
    res = compute_fourier_series(payload)
    r = res["results"]

    assert r["symmetry"] == "even"
    assert abs(r["a0"]) < 1e-12
    assert abs(r["an"][0] - 3.0) < 1e-12
    assert all(abs(v) < 1e-12 for v in r["an"][1:])
    assert all(abs(v) < 1e-12 for v in r["bn"])
    assert abs(r["parseval_energy_ratio"] - 1.0) < 1e-12
    assert res["warnings"] == []


def test_piecewise_with_gap_emits_zero_filled_and_gibbs_warnings():
    payload = {
        "input": {
            "type": "piecewise",
            "period": 2.0,
            "t_start": 0.0,
            "segments": [
                {"start": 0.0, "end": 1.0, "expression": "t"}
            ],
        },
        "num_harmonics": 10,
        "num_plot_points": 200,
    }
    res = compute_fourier_series(payload)
    r = res["results"]

    # DC average of t on [0, 1] over period 2 is 0.5 / 2 = 0.25
    assert abs(r["a0"] - 0.25) < 1e-12
    codes = {w["code"] for w in res["warnings"]}
    assert "PIECEWISE_GAP_ZERO_FILLED" in codes
    assert "GIBBS_DISCONTINUITY_WARNING" in codes


def test_unsupported_preset_raises():
    with pytest.raises(CalculatorException):
        compute_fourier_series(
            {
                "input": {"type": "preset", "preset": "invalid", "period": 1.0},
                "num_harmonics": 5,
            }
        )

