import math

from backend.app.calculators.signals.sampling.logic import compute_sampling


def test_reference_am_signal_nyquist_rate():
    """
    AM signal x(t) = (1 + 0.5*cos(2*pi*10*t)) * cos(2*pi*100*t)
    Spectrum has tones at 90 Hz, 100 Hz, 110 Hz -> f_max = 110 Hz, Nyquist = 220 Hz.
    """
    res = compute_sampling(
        {
            "signal": {
                "kind": "expression",
                "expression": "(1 + 0.5*cos(2*pi*10*t)) * cos(2*pi*100*t)",
            },
            "sampling_rate_hz": 500.0,
            "t_start": 0.0,
            "t_end": 0.1,
        }
    )
    r = res["results"]
    assert r["detected_frequencies_hz"] == [90.0, 100.0, 110.0]
    assert r["f_max_hz"] == 110.0
    assert r["nyquist_rate_hz"] == 220.0

    # Verify pointwise sample values exactly match analytical formula at t_samp
    plot = res["plots"][0]["data"]
    for t_val, y_val in zip(plot["t_sampled"], plot["sampled_values"]):
        expected = (1.0 + 0.5 * math.cos(2.0 * math.pi * 10.0 * t_val)) * math.cos(
            2.0 * math.pi * 100.0 * t_val
        )
        assert abs(y_val - expected) < 1e-12
