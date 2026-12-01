import math
from typing import Any, Callable, Dict, List, Optional, Tuple
import numpy as np

from backend.app.core.errors import CalculatorException
from backend.app.core.expressions import ExpressionValidationError, parse_time_expression


def _sanitize_float(val: Any) -> float:
    f = float(val)
    if math.isnan(f) or math.isinf(f):
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message="Signal produced non-finite values during Fourier analysis.",
            status_code=422,
        )
    return f


def _fmt_coeff(val: float) -> str:
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.4g}"


def _build_preset_segments(
    spec: Dict[str, Any],
) -> Tuple[float, float, List[Tuple[float, float, Callable[[np.ndarray], np.ndarray], bool]]]:
    """Converts a preset waveform specification into uniform (start, end, eval_fn, has_internal_step) segments."""
    preset = spec["preset"]
    period = float(spec.get("period", 2.0))
    amp = float(spec.get("amplitude", 1.0))
    duty = float(spec.get("duty_cycle", 0.5))
    dc = float(spec.get("dc_offset", 0.0))

    if preset == "square":
        t_split = duty * period
        return (
            period,
            0.0,
            [
                (0.0, t_split, lambda t: np.full_like(t, dc + amp, dtype=float), False),
                (t_split, period, lambda t: np.full_like(t, dc - amp, dtype=float), False),
            ],
        )

    if preset == "triangle":
        q1 = 0.25 * period
        q3 = 0.75 * period
        return (
            period,
            0.0,
            [
                (0.0, q1, lambda t: dc + (4.0 * amp / period) * t, False),
                (q1, q3, lambda t: dc + 2.0 * amp - (4.0 * amp / period) * t, False),
                (q3, period, lambda t: dc - 4.0 * amp + (4.0 * amp / period) * t, False),
            ],
        )

    if preset == "sawtooth":
        return (
            period,
            0.0,
            [
                (0.0, period, lambda t: dc + amp * (2.0 * t / period - 1.0), False),
            ],
        )

    if preset == "half_wave":
        half_p = 0.5 * period
        omega0 = 2.0 * np.pi / period
        return (
            period,
            0.0,
            [
                (0.0, half_p, lambda t: dc + amp * np.sin(omega0 * t), False),
                (half_p, period, lambda t: np.full_like(t, dc, dtype=float), False),
            ],
        )

    if preset == "full_wave":
        return (
            period,
            0.0,
            [
                (0.0, period, lambda t: dc + amp * np.sin(np.pi * t / period), False),
            ],
        )

    raise CalculatorException(
        code="VALIDATION_ERROR",
        message=f"Unsupported Fourier preset '{preset}'.",
        status_code=422,
    )


def _build_piecewise_segments(
    spec: Dict[str, Any],
) -> Tuple[float, float, List[Tuple[float, float, Callable[[np.ndarray], np.ndarray], bool]]]:
    period = float(spec["period"])
    t_start = float(spec.get("t_start", 0.0))
    raw_segments = sorted(spec["segments"], key=lambda s: float(s["start"]))

    compiled: List[Tuple[float, float, Callable[[np.ndarray], np.ndarray], bool]] = []
    for seg in raw_segments:
        s0 = float(seg["start"])
        s1 = float(seg["end"])
        expr_str = str(seg["expression"]).strip()
        try:
            parsed = parse_time_expression(expr_str)
        except ExpressionValidationError as exc:
            raise CalculatorException(
                code="VALIDATION_ERROR",
                message=str(exc),
                status_code=422,
            ) from exc

        has_step = any(
            fn in parsed.text for fn in ("Heaviside", "u(", "step(", "sign(")
        )

        def _make_eval(p=parsed):
            def _eval(t_arr: np.ndarray) -> np.ndarray:
                try:
                    return p.evaluator(t_arr, None, 1e-3)
                except ExpressionValidationError as exc:
                    raise CalculatorException(
                        code="VALIDATION_ERROR",
                        message=str(exc),
                        status_code=422,
                    ) from exc

            return _eval

        compiled.append((s0, s1, _make_eval(), has_step))

    return period, t_start, compiled


def _evaluate_periodic_signal(
    t_vals: np.ndarray,
    t_start: float,
    period: float,
    segments: List[Tuple[float, float, Callable[[np.ndarray], np.ndarray], bool]],
) -> np.ndarray:
    """Evaluates piecewise periodic signal on arbitrary times by folding into [t_start, t_start + period)."""
    t_rel = np.mod(t_vals - t_start, period) + t_start
    out = np.zeros_like(t_rel, dtype=float)
    for idx, (s0, s1, eval_fn, _) in enumerate(segments):
        if idx == len(segments) - 1:
            mask = (t_rel >= s0 - 1e-12) & (t_rel <= s1 + 1e-12)
        else:
            mask = (t_rel >= s0 - 1e-12) & (t_rel < s1)
        if np.any(mask):
            out[mask] = eval_fn(t_rel[mask])
    return out


def _detect_discontinuity(
    t_start: float,
    period: float,
    segments: List[Tuple[float, float, Callable[[np.ndarray], np.ndarray], bool]],
    peak_scale: float,
) -> bool:
    """Checks left/right endpoint jumps across segment boundaries and periodic wrap-around."""
    if any(has_step for _, _, _, has_step in segments):
        return True

    t_end = t_start + period
    thresh = 1e-4 * max(1.0, peak_scale)
    eps = min(1e-7 * period, 1e-6)

    # Check gap edges & segment boundaries in order
    cursor = t_start
    prev_right_val: Optional[float] = None
    first_left_val: Optional[float] = None

    for s0, s1, eval_fn, _ in segments:
        left_pt = float(eval_fn(np.array([min(s1, s0 + eps)]))[0])
        right_pt = float(eval_fn(np.array([max(s0, s1 - eps)]))[0])

        if first_left_val is None:
            if s0 - t_start > 1e-9:
                first_left_val = 0.0
                if abs(left_pt) > thresh:
                    return True
            else:
                first_left_val = left_pt

        if prev_right_val is not None:
            if s0 - cursor > 1e-9:
                if abs(prev_right_val) > thresh or abs(left_pt) > thresh:
                    return True
            elif abs(left_pt - prev_right_val) > thresh:
                return True

        prev_right_val = right_pt
        cursor = s1

    assert first_left_val is not None and prev_right_val is not None
    if t_end - cursor > 1e-9:
        if abs(prev_right_val) > thresh or abs(first_left_val) > thresh:
            return True
    elif abs(first_left_val - prev_right_val) > thresh:
        return True

    return False


def _format_series_latex(a0: float, an: List[float], bn: List[float], omega0: float) -> str:
    tol = 1e-9 * max(1.0, abs(a0), *(abs(v) for v in an), *(abs(v) for v in bn))
    terms: List[str] = []

    if abs(a0) > tol:
        terms.append(_fmt_coeff(a0))

    omega_str = r"\omega_0" if abs(omega0 - 1.0) > 1e-9 else ""
    max_preview_terms = 6
    truncated = False

    for idx, (a_val, b_val) in enumerate(zip(an, bn), start=1):
        freq_arg = "t" if idx == 1 and not omega_str else (f"{idx} t" if not omega_str else (rf"\omega_0 t" if idx == 1 else rf"{idx}\omega_0 t"))

        for coeff, trig in ((a_val, rf"\cos({freq_arg})"), (b_val, rf"\sin({freq_arg})")):
            if abs(coeff) <= tol:
                continue
            if len(terms) >= max_preview_terms:
                truncated = True
                break
            mag = _fmt_coeff(abs(coeff))
            coeff_part = "" if mag == "1" else rf"{mag}\,"
            sign = "-" if coeff < 0 else ("+" if terms else "")
            if not terms and coeff < 0:
                terms.append(rf"-{coeff_part}{trig}")
            elif sign == "+":
                terms.append(rf"+ {coeff_part}{trig}")
            elif sign == "-":
                terms.append(rf"- {coeff_part}{trig}")
            else:
                terms.append(rf"{coeff_part}{trig}")
        if truncated:
            break

    if not terms:
        return "0"
    preview = " ".join(terms)
    return rf"{preview} + \dots" if truncated else preview


def compute_fourier_series(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Worker entry point for signals.fourier-series."""
    input_spec = payload["input"]
    num_harmonics = int(payload.get("num_harmonics", 10))
    num_plot_points = int(payload.get("num_plot_points", 800))

    if input_spec["type"] == "preset":
        period, t_start, segments = _build_preset_segments(input_spec)
    else:
        period, t_start, segments = _build_piecewise_segments(input_spec)

    # Check segment coverage for gaps
    covered_len = sum(s1 - s0 for s0, s1, _, _ in segments)
    has_gap = (period - covered_len) > 1e-6

    # Composite Gauss-Legendre quadrature strictly within each smooth segment
    panels_per_seg = max(32, 4 * num_harmonics)
    gl_nodes, gl_weights = np.polynomial.legendre.leggauss(16)

    all_t_list: List[np.ndarray] = []
    all_w_list: List[np.ndarray] = []
    all_x_list: List[np.ndarray] = []

    for s0, s1, eval_fn, _ in segments:
        edges = np.linspace(s0, s1, panels_per_seg + 1)
        lefts = edges[:-1, None]
        rights = edges[1:, None]
        half_w = 0.5 * (rights - lefts)
        mids = 0.5 * (rights + lefts)
        pts = (mids + half_w * gl_nodes[None, :]).ravel()
        wts = (half_w * gl_weights[None, :]).ravel()
        vals = eval_fn(pts)
        if not np.all(np.isfinite(vals)):
            raise CalculatorException(
                code="VALIDATION_ERROR",
                message="Fourier input produced non-finite values over a segment.",
                status_code=422,
            )
        all_t_list.append(pts)
        all_w_list.append(wts)
        all_x_list.append(vals)

    q_t = np.concatenate(all_t_list)
    q_w = np.concatenate(all_w_list)
    q_x = np.concatenate(all_x_list)

    omega0 = 2.0 * np.pi / period
    f0 = 1.0 / period
    weighted_x = q_x * q_w

    a0_raw = float(np.sum(weighted_x) / period)
    n_vec = np.arange(1, num_harmonics + 1, dtype=float)[:, None]
    angles = n_vec * (omega0 * q_t[None, :])

    an_raw = (2.0 / period) * (np.cos(angles) @ weighted_x)
    bn_raw = (2.0 / period) * (np.sin(angles) @ weighted_x)

    # Parseval energy checks
    total_power = float(np.sum((q_x ** 2) * q_w) / period)
    peak_scale = float(np.max(np.abs(q_x))) if len(q_x) > 0 else 0.0
    zero_tol = 1e-12 * max(1.0, peak_scale)

    a0 = 0.0 if abs(a0_raw) < zero_tol else _sanitize_float(a0_raw)
    an = [0.0 if abs(v) < zero_tol else _sanitize_float(v) for v in an_raw]
    bn = [0.0 if abs(v) < zero_tol else _sanitize_float(v) for v in bn_raw]

    harmonics: List[Dict[str, Any]] = []
    for idx, (a_v, b_v) in enumerate(zip(an, bn), start=1):
        mag = math.hypot(a_v, b_v)
        if mag < zero_tol:
            mag = 0.0
            phase = 0.0
        else:
            phase = math.degrees(math.atan2(-b_v, a_v))
        harmonics.append(
            {
                "n": idx,
                "freq_hz": _sanitize_float(idx * f0),
                "omega": _sanitize_float(idx * omega0),
                "an": a_v,
                "bn": b_v,
                "magnitude": _sanitize_float(mag),
                "phase_deg": _sanitize_float(phase),
            }
        )

    ac_power = 0.5 * sum(a_v * a_v + b_v * b_v for a_v, b_v in zip(an, bn))
    dc_power = a0 * a0
    truncated_power = dc_power + ac_power
    rms_value = math.sqrt(max(0.0, total_power))
    truncated_rms = math.sqrt(max(0.0, truncated_power))
    parseval_ratio = (
        min(1.0, truncated_power / total_power) if total_power > 1e-15 else 1.0
    )

    # Symmetry detection
    ac_norm = max([0.0] + [abs(h["magnitude"]) for h in harmonics])
    sym_tol = 1e-7 * max(1.0, ac_norm, abs(a0))
    max_an = max([0.0] + [abs(v) for v in an])
    max_bn = max([0.0] + [abs(v) for v in bn])
    even_n_max = max([0.0] + [abs(harmonics[i]["magnitude"]) for i in range(1, len(harmonics), 2)])
    odd_n_max = max([0.0] + [abs(harmonics[i]["magnitude"]) for i in range(0, len(harmonics), 2)])

    if max_bn <= sym_tol and max_an > sym_tol:
        symmetry = "even"
    elif abs(a0) <= sym_tol and max_an <= sym_tol and max_bn > sym_tol:
        symmetry = "odd"
    elif even_n_max <= sym_tol and odd_n_max > sym_tol:
        symmetry = "half_wave"
    else:
        symmetry = "none"

    # Evaluate original & reconstructed over 2 periods
    t_plot = np.linspace(t_start, t_start + 2.0 * period, num_plot_points)
    x_orig_plot = _evaluate_periodic_signal(t_plot, t_start, period, segments)
    plot_angles = n_vec * (omega0 * t_plot[None, :])
    reconstructed_plot = a0 + (np.asarray(an) @ np.cos(plot_angles)) + (
        np.asarray(bn) @ np.sin(plot_angles)
    )

    warnings: List[Dict[str, str]] = []
    if has_gap:
        warnings.append(
            {
                "code": "PIECEWISE_GAP_ZERO_FILLED",
                "message": (
                    "Piecewise segments do not cover the entire period; "
                    "uncovered intervals default to 0."
                ),
            }
        )
    if _detect_discontinuity(t_start, period, segments, peak_scale):
        warnings.append(
            {
                "code": "GIBBS_DISCONTINUITY_WARNING",
                "message": (
                    "Signal contains step or periodic boundary discontinuities; "
                    "partial-sum reconstruction exhibits Gibbs overshoot near jumps."
                ),
            }
        )

    series_latex = _format_series_latex(a0, an, bn, omega0)

    n_spec = [0] + [h["n"] for h in harmonics]
    freq_spec = [0.0] + [h["freq_hz"] for h in harmonics]
    mag_spec = [abs(a0)] + [h["magnitude"] for h in harmonics]
    phase_spec = [0.0 if a0 >= 0 else 180.0] + [h["phase_deg"] for h in harmonics]
    an_spec = [a0] + an
    bn_spec = [0.0] + bn

    rows = [
        {
            "n": 0,
            "freq_hz": 0.0,
            "a_n": a0,
            "b_n": 0.0,
            "magnitude": _sanitize_float(abs(a0)),
            "phase_deg": 0.0 if a0 >= 0 else 180.0,
        }
    ] + [
        {
            "n": h["n"],
            "freq_hz": h["freq_hz"],
            "a_n": h["an"],
            "b_n": h["bn"],
            "magnitude": h["magnitude"],
            "phase_deg": h["phase_deg"],
        }
        for h in harmonics
    ]

    results = {
        "period": _sanitize_float(period),
        "t_start": _sanitize_float(t_start),
        "fundamental_freq_hz": _sanitize_float(f0),
        "fundamental_omega": _sanitize_float(omega0),
        "num_harmonics": num_harmonics,
        "a0": a0,
        "an": an,
        "bn": bn,
        "harmonics": harmonics,
        "dc_power": _sanitize_float(dc_power),
        "rms_value": _sanitize_float(rms_value),
        "truncated_rms_value": _sanitize_float(truncated_rms),
        "parseval_energy_ratio": _sanitize_float(parseval_ratio),
        "series_latex": series_latex,
        "symmetry": symmetry,
    }

    plots = [
        {
            "id": "reconstruction",
            "type": "fourier_reconstruction",
            "title": f"Periodic Signal vs {num_harmonics}-Harmonic Fourier Partial Sum",
            "data": {
                "t": [_sanitize_float(v) for v in t_plot],
                "original": [_sanitize_float(v) for v in x_orig_plot],
                "reconstructed": [_sanitize_float(v) for v in reconstructed_plot],
                "period": _sanitize_float(period),
                "t_start": _sanitize_float(t_start),
                "num_harmonics": num_harmonics,
            },
        },
        {
            "id": "spectrum",
            "type": "fourier_spectrum",
            "title": "Harmonic Magnitude & Phase Spectrum",
            "data": {
                "n": n_spec,
                "freq_hz": freq_spec,
                "magnitude": mag_spec,
                "phase_deg": phase_spec,
                "an": an_spec,
                "bn": bn_spec,
            },
        },
    ]

    tables = [
        {
            "id": "fourier-coefficients",
            "title": "Trigonometric Fourier Series Coefficients",
            "columns": [
                {"key": "n", "label": "Harmonic n"},
                {"key": "freq_hz", "label": "Frequency", "unit": "Hz"},
                {"key": "a_n", "label": "a_n"},
                {"key": "b_n", "label": "b_n"},
                {"key": "magnitude", "label": "|c_n|"},
                {"key": "phase_deg", "label": "Phase", "unit": "deg"},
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

