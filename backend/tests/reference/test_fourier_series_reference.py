import math

from backend.app.calculators.signals.fourier_series.logic import compute_fourier_series


def test_reference_sawtooth_analytical_coefficients():
    """
    x(t) = A * (2t/T - 1) on [0, T]:
    a0 = dc_offset, an = 0, bn = -2A / (n * pi).
    """
    amp = 3.0
    dc = 1.5
    payload = {
        "input": {
            "type": "preset",
            "preset": "sawtooth",
            "period": 5.0,
            "amplitude": amp,
            "duty_cycle": 0.5,
            "dc_offset": dc,
        },
        "num_harmonics": 15,
        "num_plot_points": 200,
    }
    res = compute_fourier_series(payload)
    r = res["results"]
    assert abs(r["a0"] - dc) < 1e-11
    for n in range(1, 16):
        assert abs(r["an"][n - 1]) < 1e-11
        assert abs(r["bn"][n - 1] - (-2.0 * amp / (math.pi * n))) < 1e-11


def test_reference_full_wave_rectified_sine():
    """
    Full-wave rectified sine on fundamental period [0, T]: A * sin(pi * t / T).
    a0 = 2A / pi, an = -4A / (pi * (4n^2 - 1)), bn = 0.
    """
    amp = 2.0
    payload = {
        "input": {
            "type": "preset",
            "preset": "full_wave",
            "period": 1.0,
            "amplitude": amp,
            "duty_cycle": 0.5,
            "dc_offset": 0.0,
        },
        "num_harmonics": 12,
        "num_plot_points": 200,
    }
    res = compute_fourier_series(payload)
    r = res["results"]
    assert abs(r["a0"] - 2.0 * amp / math.pi) < 1e-12
    assert r["symmetry"] == "even"
    for n in range(1, 13):
        expected_an = -4.0 * amp / (math.pi * (4 * n * n - 1))
        assert abs(r["an"][n - 1] - expected_an) < 1e-11
        assert abs(r["bn"][n - 1]) < 1e-11


def test_reference_piecewise_exponential_analytical():
    """
    x(t) = exp(-t) on [0, 1], T = 1 (omega0 = 2*pi):
    a0 = 1 - e^-1
    an = 2 * (1 - e^-1) / (1 + (2*pi*n)^2)
    bn = 2 * (2*pi*n) * (1 - e^-1) / (1 + (2*pi*n)^2)
    """
    payload = {
        "input": {
            "type": "piecewise",
            "period": 1.0,
            "t_start": 0.0,
            "segments": [{"start": 0.0, "end": 1.0, "expression": "exp(-t)"}],
        },
        "num_harmonics": 15,
        "num_plot_points": 200,
    }
    res = compute_fourier_series(payload)
    r = res["results"]

    c = 1.0 - math.exp(-1.0)
    assert abs(r["a0"] - c) < 1e-12
    for n in range(1, 16):
        wn = 2.0 * math.pi * n
        denom = 1.0 + wn * wn
        expected_an = 2.0 * c / denom
        expected_bn = 2.0 * wn * c / denom
        assert abs(r["an"][n - 1] - expected_an) < 1e-11
        assert abs(r["bn"][n - 1] - expected_bn) < 1e-11

