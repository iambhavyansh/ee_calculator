import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import sympy as sp

from backend.app.core.errors import CalculatorException
from backend.app.core.expressions import ExpressionValidationError, parse_time_expression

MAX_TABLE_ROWS = 100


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


def _extract_linear_t_coeff(arg: sp.Expr, t_sym: sp.Symbol) -> Optional[float]:
    """Returns scalar |a| if arg = a*t + b (independent of non-constant t terms), else None."""
    if not arg.has(t_sym):
        return 0.0
    try:
        poly = sp.Poly(arg, t_sym)
    except Exception:
        return None
    if poly.degree() != 1:
        return None
    slope = poly.LC()
    if slope.has(t_sym):
        return None
    slope_c = complex(slope.evalf())
    if abs(slope_c.imag) > 1e-9:
        return None
    return abs(float(slope_c.real))


def _extract_bandwidth_frequencies(expr: sp.Expr, t_sym: sp.Symbol) -> Optional[List[float]]:
    """
    Determines exact frequency components (Hz) from finite sums/products of
    sin, cos, and sinc functions with linear arguments in t.
    Returns None if expression is non-bandlimited or frequency content cannot be determined.
    """
    if not expr.has(t_sym):
        return [0.0]

    # Reject generalized step/impulse/non-bandlimited functions cleanly
    forbidden_funcs = (
        sp.Heaviside,
        sp.DiracDelta,
        sp.exp,
        sp.log,
        sp.tan,
        sp.sinh,
        sp.cosh,
        sp.tanh,
        sp.asin,
        sp.acos,
        sp.atan,
        sp.Abs,
        sp.sign,
    )
    if any(expr.has(fn) for fn in forbidden_funcs):
        return None
    for fn_name in ("u", "step", "ramp", "impulse", "delta"):
        if expr.has(sp.Function(fn_name)):
            return None

    # Expand products of sin/cos via exp rewrite when no sinc; if sinc exists handle term-by-term
    try:
        if not expr.has(sp.sinc):
            # trigsimp/expand_trig reduces products & integer powers of sin/cos
            trig_expanded = sp.expand_mul(sp.expand(expr.rewrite(sp.exp)))
            terms = trig_expanded.as_ordered_terms() if isinstance(trig_expanded, sp.Add) else [trig_expanded]
            freqs: set[float] = set()
            for term in terms:
                if not term.has(t_sym):
                    freqs.add(0.0)
                    continue
                combined = sp.powsimp(term, force=True)
                factors = combined.as_ordered_factors() if isinstance(combined, sp.Mul) else [combined]
                net_omega = 0.0
                for fac in factors:
                    if not fac.has(t_sym):
                        continue
                    if isinstance(fac, sp.exp):
                        arg = fac.args[0]
                        # arg should be I*(w*t + phi) or w*t*I
                        arg_over_i = sp.expand(arg / sp.I)
                        try:
                            poly = sp.Poly(arg_over_i, t_sym)
                        except Exception:
                            return None
                        if poly.degree() != 1:
                            return None
                        slope_c = complex(poly.LC().evalf())
                        if abs(slope_c.imag) > 1e-9:
                            return None
                        net_omega += float(slope_c.real)
                    else:
                        return None
                f_hz = abs(net_omega) / (2.0 * math.pi)
                freqs.add(round(f_hz, 12) if f_hz > 1e-12 else 0.0)
            return sorted(freqs)

        # Handle expressions containing sinc (since np.sinc(B*t) = sin(pi*B*t)/(pi*B*t) has f_max = |B|/2)
        expanded = sp.expand_mul(expr)
        terms = expanded.as_ordered_terms() if isinstance(expanded, sp.Add) else [expanded]
        freqs = set()
        for term in terms:
            if not term.has(t_sym):
                freqs.add(0.0)
                continue
            factors = term.as_ordered_factors() if isinstance(term, sp.Mul) else [term]
            term_bw = 0.0
            for fac in factors:
                if not fac.has(t_sym):
                    continue
                if isinstance(fac, (sp.sin, sp.cos)):
                    slope = _extract_linear_t_coeff(fac.args[0], t_sym)
                    if slope is None:
                        return None
                    term_bw += slope / (2.0 * math.pi)
                elif isinstance(fac, sp.sinc):
                    slope = _extract_linear_t_coeff(fac.args[0], t_sym)
                    if slope is None:
                        return None
                    term_bw += slope / 2.0
                elif isinstance(fac, sp.Pow) and fac.exp.is_Integer and int(fac.exp) > 0:
                    base_bw_list = _extract_bandwidth_frequencies(fac.base, t_sym)
                    if base_bw_list is None:
                        return None
                    term_bw += int(fac.exp) * max(base_bw_list)
                else:
                    return None
            freqs.add(round(term_bw, 12) if term_bw > 1e-12 else 0.0)
        return sorted(freqs)
    except Exception:
        return None


def compute_sampling(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Worker entry point for signals.sampling."""
    sig = payload["signal"]
    fs = float(payload["sampling_rate_hz"])
    t_start = float(payload.get("t_start", 0.0))
    t_end_opt = payload.get("t_end")
    num_cont = int(payload.get("num_continuous_points", 600))

    t_sym = sp.Symbol("t", real=True)
    detected_freqs: List[float] = []
    f_max_hz: Optional[float] = None

    if sig["kind"] == "tones":
        components = sig["components"]
        dc = float(sig.get("dc_offset", 0.0))
        expr_parts_text: List[str] = []
        expr_parts_latex: List[str] = []

        if abs(dc) > 1e-15:
            detected_freqs.append(0.0)
            expr_parts_text.append(_fmt_num(dc))
            expr_parts_latex.append(_fmt_num(dc))

        for comp in components:
            amp = float(comp.get("amplitude", 1.0))
            freq = float(comp.get("freq_hz", 50.0))
            phase = float(comp.get("phase_deg", 0.0))
            if abs(amp) > 1e-15:
                detected_freqs.append(freq)
            amp_s = _fmt_num(amp)
            freq_s = _fmt_num(freq)
            if freq == 0.0:
                val = amp * math.cos(math.radians(phase))
                expr_parts_text.append(_fmt_num(val))
                expr_parts_latex.append(_fmt_num(val))
            elif abs(phase) < 1e-9:
                expr_parts_text.append(f"{amp_s}*sin(2*pi*{freq_s}*t)")
                expr_parts_latex.append(rf"{amp_s}\sin(2\pi \cdot {freq_s} t)")
            else:
                ph_s = _fmt_num(phase)
                expr_parts_text.append(f"{amp_s}*sin(2*pi*{freq_s}*t + {ph_s}*deg)")
                expr_parts_latex.append(rf"{amp_s}\sin(2\pi \cdot {freq_s} t + {ph_s}^\circ)")

        detected_freqs = sorted({round(f, 12) for f in detected_freqs})
        f_max_hz = max(detected_freqs) if detected_freqs else 0.0
        expr_text = " + ".join(expr_parts_text) if expr_parts_text else "0"
        expr_latex = " + ".join(expr_parts_latex) if expr_parts_latex else "0"

        def _eval_fn(t_arr: np.ndarray) -> np.ndarray:
            out = np.full_like(t_arr, dc, dtype=float)
            for comp in components:
                amp = float(comp.get("amplitude", 1.0))
                freq = float(comp.get("freq_hz", 50.0))
                phase_rad = math.radians(float(comp.get("phase_deg", 0.0)))
                out = out + amp * np.sin(2.0 * np.pi * freq * t_arr + phase_rad)
            return out

    elif sig["kind"] == "expression":
        parsed = parse_time_expression(str(sig["expression"]).strip())
        expr_text = parsed.text
        expr_latex = parsed.latex
        extracted = _extract_bandwidth_frequencies(parsed.sympy_expr, t_sym)
        if extracted is not None:
            detected_freqs = extracted
            f_max_hz = max(extracted) if extracted else 0.0

        def _eval_fn(t_arr: np.ndarray) -> np.ndarray:
            dt_step = (t_arr[-1] - t_arr[0]) / max(1, len(t_arr) - 1) if len(t_arr) > 1 else 1e-3
            try:
                return parsed.evaluator(t_arr, None, dt_step)
            except ExpressionValidationError as exc:
                raise CalculatorException(
                    code="VALIDATION_ERROR",
                    message=str(exc),
                    status_code=422,
                ) from exc
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported signal input kind '{sig['kind']}'.",
            status_code=422,
        )

    # Determine window [t_start, t_end]
    if t_end_opt is not None:
        t_end = float(t_end_opt)
    else:
        nonzero_f = [f for f in detected_freqs if f > 1e-9]
        if nonzero_f:
            f_low = min(nonzero_f)
            span = max(3.0 / f_low, 12.0 / fs)
            # Cap auto span to <= 400 samples so default view stays crisp
            span = min(span, 400.0 / fs)
        else:
            span = 16.0 / fs
        t_end = t_start + span

    t_cont = np.linspace(t_start, t_end, num_cont)
    ts = 1.0 / fs
    num_samples = int(math.floor((t_end - t_start) * fs + 1e-12)) + 1
    num_samples = max(1, min(num_samples, 2000))
    t_samp = t_start + np.arange(num_samples, dtype=float) * ts

    y_cont = _eval_fn(t_cont)
    y_samp = _eval_fn(t_samp)

    if not np.all(np.isfinite(y_cont)) or not np.all(np.isfinite(y_samp)):
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message="Signal produced non-finite values over the sampling window.",
            status_code=422,
        )

    warnings: List[Dict[str, str]] = []
    nyquist_rate_hz: Optional[float] = None
    min_sampling_freq_hz: Optional[float] = None
    oversampling_ratio: Optional[float] = None

    if f_max_hz is None:
        rate_status = "indeterminate"
        warnings.append(
            {
                "code": "FREQUENCY_CONTENT_INDETERMINATE",
                "message": (
                    "Exact bandwidth f_max cannot be determined symbolically for this signal; "
                    "Nyquist rate is omitted."
                ),
            }
        )
    else:
        nyquist_rate_hz = _sanitize_float(2.0 * f_max_hz)
        min_sampling_freq_hz = nyquist_rate_hz
        oversampling_ratio = (
            _sanitize_float(fs / nyquist_rate_hz) if nyquist_rate_hz and nyquist_rate_hz > 0 else None
        )
        tol = 1e-9 * max(1.0, nyquist_rate_hz or 1.0)
        if f_max_hz == 0.0 or fs > (nyquist_rate_hz + tol):
            rate_status = "adequate"
        elif abs(fs - nyquist_rate_hz) <= tol:
            rate_status = "critical"
            warnings.append(
                {
                    "code": "CRITICAL_SAMPLING_BOUNDARY",
                    "message": (
                        f"Sampling rate f_s = {_fmt_num(fs)} Hz equals the exact Nyquist boundary "
                        f"2*f_max = {_fmt_num(nyquist_rate_hz)} Hz; phase-aligned sampling (e.g. zeros of sine) requires f_s > 2*f_max."
                    ),
                }
            )
        else:
            rate_status = "undersampled"
            warnings.append(
                {
                    "code": "UNDERSAMPLED_ALIASING_RISK",
                    "message": (
                        f"Sampling rate f_s = {_fmt_num(fs)} Hz is below the Nyquist rate "
                        f"({_fmt_num(nyquist_rate_hz)} Hz); spectral aliasing will occur."
                    ),
                }
            )

    if num_samples > MAX_TABLE_ROWS:
        warnings.append(
            {
                "code": "TRUNCATED_TABLE_SAMPLES",
                "message": f"Table displays the first {MAX_TABLE_ROWS} of {num_samples} sampled points.",
            }
        )

    results = {
        "expression": {"text": expr_text, "latex": expr_latex},
        "f_max_hz": _sanitize_float(f_max_hz) if f_max_hz is not None else None,
        "nyquist_rate_hz": nyquist_rate_hz,
        "min_sampling_freq_hz": min_sampling_freq_hz,
        "sampling_rate_hz": _sanitize_float(fs),
        "sampling_period_s": _sanitize_float(ts),
        "oversampling_ratio": oversampling_ratio,
        "rate_status": rate_status,
        "detected_frequencies_hz": detected_freqs,
        "num_samples": num_samples,
    }

    plots = [
        {
            "id": "sampling-comparison",
            "type": "sampling_comparison",
            "title": "Original Continuous Signal vs Sampled Points",
            "data": {
                "t_continuous": [float(v) for v in t_cont],
                "continuous_values": [float(v) for v in y_cont],
                "t_sampled": [float(v) for v in t_samp],
                "sampled_values": [float(v) for v in y_samp],
                "sampling_rate_hz": _sanitize_float(fs),
                "nyquist_rate_hz": nyquist_rate_hz,
            },
        }
    ]

    tables = [
        {
            "id": "sampled-values",
            "title": "Sampled Signal Values x[n] = x(nT_s)",
            "columns": [
                {"key": "n", "label": "Sample n"},
                {"key": "t_s", "label": "Time t (s)"},
                {"key": "value", "label": "x[n]"},
            ],
            "rows": [
                {
                    "n": int(idx),
                    "t_s": _sanitize_float(t_samp[idx]),
                    "value": _sanitize_float(y_samp[idx]),
                }
                for idx in range(min(num_samples, MAX_TABLE_ROWS))
            ],
        }
    ]

    return {
        "results": results,
        "plots": plots,
        "tables": tables,
        "warnings": warnings,
    }
