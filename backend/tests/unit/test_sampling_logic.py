import pytest

from backend.app.calculators.signals.sampling.logic import compute_sampling
from backend.app.core.errors import CalculatorException


def test_sampling_tones_adequate_critical_undersampled():
    base_sig = {
        "kind": "tones",
        "components": [
            {"amplitude": 1.0, "freq_hz": 50.0, "phase_deg": 0.0},
            {"amplitude": 0.5, "freq_hz": 120.0, "phase_deg": 30.0},
        ],
        "dc_offset": 0.0,
    }

    # Adequate (300 > 240)
    res_ok = compute_sampling({"signal": base_sig, "sampling_rate_hz": 300.0})
    r_ok = res_ok["results"]
    assert r_ok["f_max_hz"] == 120.0
    assert r_ok["nyquist_rate_hz"] == 240.0
    assert r_ok["min_sampling_freq_hz"] == 240.0
    assert r_ok["rate_status"] == "adequate"
    assert abs(r_ok["oversampling_ratio"] - 1.25) < 1e-9
    assert res_ok["warnings"] == []

    # Critical (fs == 240)
    res_crit = compute_sampling({"signal": base_sig, "sampling_rate_hz": 240.0})
    assert res_crit["results"]["rate_status"] == "critical"
    assert any(w["code"] == "CRITICAL_SAMPLING_BOUNDARY" for w in res_crit["warnings"])

    # Undersampled (fs < 240)
    res_under = compute_sampling({"signal": base_sig, "sampling_rate_hz": 200.0})
    assert res_under["results"]["rate_status"] == "undersampled"
    assert any(w["code"] == "UNDERSAMPLED_ALIASING_RISK" for w in res_under["warnings"])


def test_sampling_expression_trig_products_powers_and_sinc():
    # sin(2*pi*50*t) * cos(2*pi*120*t) => sidebands 70 Hz and 170 Hz
    res_prod = compute_sampling(
        {
            "signal": {"kind": "expression", "expression": "sin(2*pi*50*t) * cos(2*pi*120*t)"},
            "sampling_rate_hz": 400.0,
        }
    )
    assert res_prod["results"]["f_max_hz"] == 170.0
    assert res_prod["results"]["nyquist_rate_hz"] == 340.0
    assert res_prod["results"]["detected_frequencies_hz"] == [70.0, 170.0]

    # sin(2*pi*25*t)^2 => 0 Hz & 50 Hz
    res_sq = compute_sampling(
        {
            "signal": {"kind": "expression", "expression": "sin(2*pi*25*t)**2"},
            "sampling_rate_hz": 120.0,
        }
    )
    assert res_sq["results"]["f_max_hz"] == 50.0
    assert res_sq["results"]["nyquist_rate_hz"] == 100.0

    # np.sinc(100*t) => bandwidth 50 Hz => Nyquist rate 100 Hz
    res_sinc = compute_sampling(
        {
            "signal": {"kind": "expression", "expression": "sinc(100*t)"},
            "sampling_rate_hz": 150.0,
            "t_start": -0.05,
            "t_end": 0.05,
        }
    )
    assert res_sinc["results"]["f_max_hz"] == 50.0
    assert res_sinc["results"]["nyquist_rate_hz"] == 100.0
    assert res_sinc["results"]["rate_status"] == "adequate"


def test_sampling_indeterminate_frequency_content_returns_plot_and_omits_nyquist():
    for expr in ("exp(-t**2)", "sin(t**2)", "u(t)"):
        res = compute_sampling(
            {
                "signal": {"kind": "expression", "expression": expr},
                "sampling_rate_hz": 20.0,
                "t_start": 0.0,
                "t_end": 2.0,
            }
        )
        r = res["results"]
        assert r["f_max_hz"] is None
        assert r["nyquist_rate_hz"] is None
        assert r["min_sampling_freq_hz"] is None
        assert r["rate_status"] == "indeterminate"
        assert len(res["plots"]) == 1
        assert len(res["plots"][0]["data"]["t_sampled"]) == 41
        assert any(w["code"] == "FREQUENCY_CONTENT_INDETERMINATE" for w in res["warnings"])


def test_unsupported_signal_kind_raises():
    with pytest.raises(CalculatorException):
        compute_sampling({"signal": {"kind": "unknown"}, "sampling_rate_hz": 100.0})
