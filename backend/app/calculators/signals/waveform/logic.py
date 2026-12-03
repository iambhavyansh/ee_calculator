import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from backend.app.core.errors import CalculatorException

PERIODIC_TYPES = {
    "sine",
    "square",
    "triangle",
    "sawtooth",
    "pulse_train",
    "half_wave",
    "full_wave",
    "three_phase",
}


def _sanitize_float(val: Any) -> Optional[float]:
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.4g}"


def _trapz(y: np.ndarray, x: np.ndarray) -> float:
    if hasattr(np, "trapezoid"):
        return float(np.trapezoid(y, x))
    return float(np.trapz(y, x))


def _compute_metrics(t_grid: np.ndarray, values: np.ndarray) -> Dict[str, Optional[float]]:
    span = float(t_grid[-1] - t_grid[0])
    peak_pos = float(np.max(values))
    peak_neg = float(np.min(values))
    peak_to_peak = peak_pos - peak_neg
    mean_val = _trapz(values, t_grid) / span if span > 0 else float(np.mean(values))
    rms_val = math.sqrt(max(0.0, _trapz(values * values, t_grid) / span)) if span > 0 else float(np.sqrt(np.mean(values * values)))
    mean_abs = _trapz(np.abs(values), t_grid) / span if span > 0 else float(np.mean(np.abs(values)))
    max_abs = max(abs(peak_pos), abs(peak_neg))

    crest = (max_abs / rms_val) if rms_val > 1e-12 else None
    form = (rms_val / mean_abs) if mean_abs > 1e-12 else None

    return {
        "peak_positive": _sanitize_float(peak_pos) or 0.0,
        "peak_negative": _sanitize_float(peak_neg) or 0.0,
        "peak_to_peak": _sanitize_float(peak_to_peak) or 0.0,
        "mean_value": _sanitize_float(mean_val) or 0.0,
        "rms_value": _sanitize_float(rms_val) or 0.0,
        "crest_factor": _sanitize_float(crest) if crest is not None else None,
        "form_factor": _sanitize_float(form) if form is not None else None,
    }


def compute_waveform(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Worker entry point for signals.waveform."""
    wtype = payload["waveform_type"]
    amp = float(payload.get("amplitude", 5.0))
    freq = float(payload.get("frequency_hz", 50.0))
    phase_deg = float(payload.get("phase_deg", 0.0))
    dc = float(payload.get("dc_offset", 0.0))
    duty = float(payload.get("duty_cycle", 0.5))
    delay_s = float(payload.get("delay_s", 0.0))
    pulse_w = float(payload.get("pulse_width_s", 0.005))
    phase_seq = payload.get("phase_sequence", "ABC")
    t_start = float(payload.get("t_start", 0.0))
    t_end_opt = payload.get("t_end")
    num_points = int(payload.get("num_points", 800))

    if t_end_opt is not None:
        t_end = float(t_end_opt)
    elif wtype in PERIODIC_TYPES:
        t_end = t_start + 3.0 / freq
    elif wtype == "single_pulse":
        t_end = max(t_start + 5.0 * pulse_w, delay_s + 3.0 * pulse_w)
    else:
        t_end = max(t_start + 5.0, delay_s + 4.0)

    t_grid = np.linspace(t_start, t_end, num_points)
    dt = float((t_end - t_start) / max(1, num_points - 1))
    period_s: Optional[float] = (1.0 / freq) if wtype in PERIODIC_TYPES else None

    phase_rad = math.radians(phase_deg)
    theta = 2.0 * math.pi * freq * t_grid + phase_rad
    cycle_u = np.mod(freq * t_grid + phase_deg / 360.0, 1.0)

    amp_s = _fmt_num(amp)
    freq_s = _fmt_num(freq)
    dc_suffix_text = f" + {_fmt_num(dc)}" if abs(dc) > 1e-12 else ""
    dc_suffix_latex = (
        f" + {_fmt_num(dc)}" if dc > 1e-12 else (f" - {_fmt_num(abs(dc))}" if dc < -1e-12 else "")
    )
    phase_latex = (
        f" + {_fmt_num(phase_deg)}^\\circ"
        if phase_deg > 1e-12
        else (f" - {_fmt_num(abs(phase_deg))}^\\circ" if phase_deg < -1e-12 else "")
    )

    warnings: List[Dict[str, str]] = []
    series: List[Dict[str, Any]] = []

    if wtype == "sine":
        vals = dc + amp * np.sin(theta)
        text = f"{amp_s}*sin(2*pi*{freq_s}*t){dc_suffix_text}"
        latex = rf"{amp_s}\sin(2\pi \cdot {freq_s} t{phase_latex}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "square":
        vals = dc + np.where(cycle_u < duty, amp, -amp)
        text = f"{amp_s}*square(2*pi*{freq_s}*t, duty={_fmt_num(duty)}){dc_suffix_text}"
        latex = rf"{amp_s}\operatorname{{sq}}(2\pi \cdot {freq_s} t,\; D={_fmt_num(duty)}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "triangle":
        vals = dc + amp * (4.0 * np.abs(np.mod(cycle_u + 0.75, 1.0) - 0.5) - 1.0)
        text = f"{amp_s}*triangle(2*pi*{freq_s}*t){dc_suffix_text}"
        latex = rf"{amp_s}\operatorname{{tri}}(2\pi \cdot {freq_s} t{phase_latex}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "sawtooth":
        vals = dc + amp * (2.0 * cycle_u - 1.0)
        text = f"{amp_s}*sawtooth(2*pi*{freq_s}*t){dc_suffix_text}"
        latex = rf"{amp_s}\operatorname{{saw}}(2\pi \cdot {freq_s} t{phase_latex}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "pulse_train":
        vals = dc + np.where(cycle_u < duty, amp, 0.0)
        text = f"{amp_s}*pulse_train(f={freq_s}, duty={_fmt_num(duty)}){dc_suffix_text}"
        latex = rf"{amp_s}\operatorname{{pulsetrain}}(f={freq_s}\,\text{{Hz}},\; D={_fmt_num(duty)}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "single_pulse":
        vals = dc + np.where(
            (t_grid >= delay_s - 1e-12) & (t_grid <= delay_s + pulse_w + 1e-12),
            amp,
            0.0,
        )
        d_s = _fmt_num(delay_s)
        w_s = _fmt_num(delay_s + pulse_w)
        text = f"{amp_s}*(u(t - {d_s}) - u(t - {w_s})){dc_suffix_text}"
        latex = rf"{amp_s}\left(u(t - {d_s}) - u(t - {w_s})\right){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "step":
        vals = dc + np.where(t_grid >= delay_s - 1e-12, amp, 0.0)
        d_s = _fmt_num(delay_s)
        arg = "t" if abs(delay_s) < 1e-12 else f"t - {d_s}"
        text = f"{amp_s}*u({arg}){dc_suffix_text}"
        latex = rf"{amp_s} u({arg}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "ramp":
        vals = dc + np.where(t_grid >= delay_s, amp * (t_grid - delay_s), 0.0)
        d_s = _fmt_num(delay_s)
        arg = "t" if abs(delay_s) < 1e-12 else f"(t - {d_s})"
        text = f"{amp_s}*{arg}*u({arg}){dc_suffix_text}"
        latex = rf"{amp_s}{arg}\,u({arg}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "impulse":
        eff_w = max(dt, 1e-9)
        vals = np.full_like(t_grid, dc, dtype=float)
        idx_min = int(np.argmin(np.abs(t_grid - delay_s)))
        if abs(t_grid[idx_min] - delay_s) <= eff_w * 0.5 + 1e-12:
            vals[idx_min] += amp / eff_w
        d_s = _fmt_num(delay_s)
        arg = "t" if abs(delay_s) < 1e-12 else f"t - {d_s}"
        text = f"{amp_s}*delta({arg}){dc_suffix_text}"
        latex = rf"{amp_s}\delta({arg}){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})
        warnings.append(
            {
                "code": "IMPULSE_NUMERICAL_APPROXIMATION",
                "message": (
                    f"Ideal Dirac impulse delta({arg}) is approximated by a narrow pulse of "
                    f"width dt = {dt:.4g} s and height {amp / eff_w:.4g} so total area equals {amp_s}."
                ),
            }
        )

    elif wtype == "half_wave":
        vals = dc + amp * np.maximum(0.0, np.sin(theta))
        text = f"{amp_s}*max(0, sin(2*pi*{freq_s}*t)){dc_suffix_text}"
        latex = rf"{amp_s}\max\!\left(0, \sin(2\pi \cdot {freq_s} t{phase_latex})\right){dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "full_wave":
        vals = dc + amp * np.abs(np.sin(theta))
        text = f"{amp_s}*abs(sin(2*pi*{freq_s}*t)){dc_suffix_text}"
        latex = rf"{amp_s}\left|\sin(2\pi \cdot {freq_s} t{phase_latex})\right|{dc_suffix_latex}"
        series.append({"name": "x(t)", "values": [float(v) for v in vals]})

    elif wtype == "three_phase":
        offsets = [0.0, -120.0, 120.0] if phase_seq == "ABC" else [0.0, 120.0, -120.0]
        labels = ["Phase A", "Phase B", "Phase C"]
        for lbl, deg_off in zip(labels, offsets):
            p_vals = dc + amp * np.sin(theta + math.radians(deg_off))
            series.append({"name": lbl, "values": [float(v) for v in p_vals]})
        text = f"3-Phase ({phase_seq}): Vp={amp_s}, f={freq_s} Hz{dc_suffix_text}"
        latex = rf"v_{{abc}}(t) = {amp_s}\sin(2\pi \cdot {freq_s} t{phase_latex} + \phi_{{abc}})\; (\text{{{phase_seq}}})"
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported waveform_type '{wtype}'.",
            status_code=422,
        )

    primary_vals = np.asarray(series[0]["values"], dtype=float)
    primary_metrics = _compute_metrics(t_grid, primary_vals)
    line_to_line_rms = (
        _sanitize_float(math.sqrt(3.0) * (primary_metrics["rms_value"] or 0.0))
        if wtype == "three_phase"
        else None
    )

    rows = []
    for s_item in series:
        s_metrics = _compute_metrics(t_grid, np.asarray(s_item["values"], dtype=float))
        rows.append({"series": s_item["name"], **s_metrics})

    results = {
        "waveform_type": wtype,
        "expression": {"text": text, "latex": latex},
        "period_s": _sanitize_float(period_s) if period_s is not None else None,
        "t_start": _sanitize_float(t_start) or 0.0,
        "t_end": _sanitize_float(t_end) or 0.0,
        "dt": _sanitize_float(dt) or 0.0,
        **primary_metrics,
        "line_to_line_rms": line_to_line_rms,
    }

    plots = [
        {
            "id": "waveform",
            "type": "waveform",
            "title": f"Generated Waveform ({wtype.replace('_', ' ').title()})",
            "data": {
                "t": [float(v) for v in t_grid],
                "series": series,
            },
        }
    ]

    tables = [
        {
            "id": "waveform-metrics",
            "title": "Waveform Measurements",
            "columns": [
                {"key": "series", "label": "Channel"},
                {"key": "peak_positive", "label": "Max"},
                {"key": "peak_negative", "label": "Min"},
                {"key": "peak_to_peak", "label": "Peak-to-Peak"},
                {"key": "mean_value", "label": "Mean"},
                {"key": "rms_value", "label": "RMS"},
            ],
            "rows": rows,
        }
    ]

    return {
        "results": results,
        "plots": plots,
        "tables": tables,
        "warnings": warnings,
    }
