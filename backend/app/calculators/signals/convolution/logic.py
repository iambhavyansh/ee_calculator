import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from backend.app.core.errors import CalculatorException
from backend.app.core.expressions import (
    ExpressionValidationError,
    parse_discrete_expression,
    parse_time_expression,
)

MAX_TABLE_ROWS = 100


def _sanitize_float(val: Any) -> Optional[float]:
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _sanitize_array(arr: np.ndarray) -> List[float]:
    return [0.0 if (v is None) else v for v in (_sanitize_float(x) for x in arr)]


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.4g}"


def _format_shift_var(var: str, shift: float) -> Tuple[str, str]:
    if abs(shift) < 1e-12:
        return var, var
    if shift > 0:
        s = _fmt_num(shift)
        return f"({var} - {s})", f"({var} - {s})"
    s = _fmt_num(abs(shift))
    return f"({var} + {s})", f"({var} + {s})"


def _evaluate_continuous_signal(
    sig: Dict[str, Any],
    t_arr: np.ndarray,
    dt_step: float,
) -> Tuple[np.ndarray, str, str, bool]:
    """Evaluates a continuous signal specification (preset or SymPy expression) on t_arr."""
    kind = sig["kind"]
    if kind == "expression":
        expr_str = str(sig["expression"]).strip()
        try:
            parsed = parse_time_expression(expr_str)
            values = parsed.evaluator(t_arr, None, dt_step)
        except ExpressionValidationError as exc:
            raise CalculatorException(
                code="VALIDATION_ERROR",
                message=str(exc),
                status_code=422,
            ) from exc
        return values, parsed.text, parsed.latex, parsed.used_impulse

    preset = sig["preset"]
    amp = float(sig.get("amplitude", 1.0))
    shift = float(sig.get("shift", 0.0))
    width = float(sig.get("width", 1.0))
    decay = float(sig.get("decay", 1.0))
    freq = float(sig.get("frequency", 1.0))

    u = t_arr - shift
    shifted_text, shifted_latex = _format_shift_var("t", shift)
    amp_prefix = "" if abs(amp - 1.0) < 1e-12 else (f"- " if abs(amp + 1.0) < 1e-12 else f"{_fmt_num(amp)} * ")
    amp_latex = "" if abs(amp - 1.0) < 1e-12 else ("-" if abs(amp + 1.0) < 1e-12 else f"{_fmt_num(amp)} ")

    if preset == "rect":
        values = np.where((u >= -1e-12) & (u <= width + 1e-12), amp, 0.0)
        end_shifted_text, end_shifted_latex = _format_shift_var("t", shift + width)
        start_arg = shifted_text if shifted_text.startswith("(") else f"({shifted_text})"
        end_arg = end_shifted_text if end_shifted_text.startswith("(") else f"({end_shifted_text})"
        text = f"{amp_prefix}(u{start_arg} - u{end_arg})"
        latex = rf"{amp_latex}\left(u{start_arg} - u{end_arg}\right)"
    elif preset == "step":
        values = np.where(u >= -1e-12, amp, 0.0)
        arg = shifted_text if shifted_text.startswith("(") else f"({shifted_text})"
        text = f"{amp_prefix}u{arg}"
        latex = rf"{amp_latex}u{arg}"
    elif preset == "exp_decay":
        a_str = _fmt_num(decay)
        arg = shifted_text if shifted_text.startswith("(") else f"({shifted_text})"
        values = np.where(u >= -1e-12, amp * np.exp(-decay * np.maximum(u, 0.0)), 0.0)
        text = f"{amp_prefix}exp(-{a_str} * {shifted_text}) * u{arg}"
        latex = rf"{amp_latex}e^{{-{a_str}{shifted_latex}}}\,u{arg}"
    elif preset == "ramp":
        arg = shifted_text if shifted_text.startswith("(") else f"({shifted_text})"
        values = np.where(u >= 0.0, amp * u, 0.0)
        text = f"{amp_prefix}{shifted_text} * u{arg}"
        latex = rf"{amp_latex}{shifted_latex}\,u{arg}"
    elif preset == "triangle":
        half_w = width / 2.0
        center = u - half_w
        values = np.where((u >= -1e-12) & (u <= width + 1e-12), amp * np.maximum(0.0, 1.0 - np.abs(center) / half_w), 0.0)
        text = f"{amp_prefix}tri({shifted_text}, width={_fmt_num(width)})"
        latex = rf"{amp_latex}\operatorname{{tri}}_{{{_fmt_num(width)}}}{shifted_latex if shifted_latex.startswith('(') else '(' + shifted_latex + ')'}"
    elif preset == "sine_pulse":
        f_str = _fmt_num(freq)
        w_str = _fmt_num(width)
        values = np.where(
            (u >= -1e-12) & (u <= width + 1e-12),
            amp * np.sin(2.0 * np.pi * freq * np.maximum(u, 0.0)),
            0.0,
        )
        arg = shifted_text if shifted_text.startswith("(") else f"({shifted_text})"
        text = f"{amp_prefix}sin(2*pi*{f_str}*{shifted_text}) on [{_fmt_num(shift)}, {_fmt_num(shift + width)}]"
        latex = rf"{amp_latex}\sin(2\pi \cdot {f_str}{shifted_latex})\,\mathbf{{1}}_{{[{_fmt_num(shift)}, {_fmt_num(shift + width)}]}}(t)"
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported preset signal '{preset}'.",
            status_code=422,
        )

    if not np.all(np.isfinite(values)):
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message="Signal produced non-finite values over the time grid.",
            status_code=422,
        )
    return values, text, latex, False


def _evaluate_discrete_sequence(seq: Dict[str, Any]) -> Tuple[np.ndarray, int, str, str]:
    """Evaluates a discrete sequence input (list or finite-horizon SymPy expression in n)."""
    kind = seq["kind"]
    if kind == "sequence":
        vals = np.asarray(seq["values"], dtype=float)
        start_idx = int(seq.get("start_index", 0))
        preview = ", ".join(_fmt_num(v) for v in vals[:8])
        if len(vals) > 8:
            preview += ", ..."
        text = f"[{preview}] (n0 = {start_idx})"
        latex_vals = ", ".join(_fmt_num(v) for v in vals[:8])
        if len(vals) > 8:
            latex_vals += r", \dots"
        latex = rf"\left[{latex_vals}\right],\; n_0 = {start_idx}"
        return vals, start_idx, text, latex

    expr_str = str(seq["expression"]).strip()
    n_start = int(seq.get("n_start", 0))
    n_end = int(seq.get("n_end", 10))
    n_arr = np.arange(n_start, n_end + 1, dtype=float)
    try:
        parsed = parse_discrete_expression(expr_str, allow_k=True)
        vals = parsed.evaluator(n_arr, None, 1.0)
    except ExpressionValidationError as exc:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=str(exc),
            status_code=422,
        ) from exc
    return vals, n_start, f"{parsed.text} for {n_start} <= n <= {n_end}", rf"{parsed.latex},\; {n_start} \le n \le {n_end}"


def _boundary_active(arr: np.ndarray) -> bool:
    peak = float(np.max(np.abs(arr))) if len(arr) > 0 else 0.0
    if peak < 1e-12:
        return False
    thresh = 1e-3 * peak
    return bool(abs(arr[0]) > thresh or abs(arr[-1]) > thresh)


def _compute_continuous(payload: Dict[str, Any]) -> Dict[str, Any]:
    t_start = float(payload.get("t_start", -2.0))
    t_end = float(payload.get("t_end", 8.0))
    num_points = int(payload.get("num_points", 1000))

    t_grid = np.linspace(t_start, t_end, num_points)
    dt = float((t_end - t_start) / (num_points - 1))

    x_vals, x_text, x_latex, x_impulse = _evaluate_continuous_signal(payload["x_signal"], t_grid, dt)
    h_vals, h_text, h_latex, h_impulse = _evaluate_continuous_signal(payload["h_signal"], t_grid, dt)

    y_full = dt * np.convolve(x_vals, h_vals, mode="full")
    t_full = (2.0 * t_start) + np.arange(len(y_full), dtype=float) * dt
    y_vals = np.interp(t_grid, t_full, y_full, left=0.0, right=0.0)

    if not np.all(np.isfinite(y_vals)):
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message="Convolution output overflowed or produced non-finite values.",
            status_code=422,
        )

    abs_y = np.abs(y_vals)
    peak_idx = int(np.argmax(abs_y))
    peak_value = _sanitize_float(y_vals[peak_idx])
    peak_magnitude = _sanitize_float(abs_y[peak_idx])
    peak_at = _sanitize_float(t_grid[peak_idx])
    energy = _sanitize_float(np.trapezoid(y_vals * y_vals, t_grid) if hasattr(np, "trapezoid") else np.trapz(y_vals * y_vals, t_grid))
    area = _sanitize_float(np.trapezoid(y_vals, t_grid) if hasattr(np, "trapezoid") else np.trapz(y_vals, t_grid))

    warnings: List[Dict[str, str]] = [
        {
            "code": "CONTINUOUS_NUMERICAL_APPROXIMATION",
            "message": (
                f"Continuous convolution is computed numerically on [{_fmt_num(t_start)}, "
                f"{_fmt_num(t_end)}] with step dt = {dt:.4g} s ({num_points} samples)."
            ),
        }
    ]
    if _boundary_active(x_vals) or _boundary_active(h_vals):
        warnings.append(
            {
                "code": "BOUNDARY_TRUNCATION_WARNING",
                "message": (
                    "One or both signals remain non-zero near the boundaries of [t_start, t_end]; "
                    "widen the time window if edge truncation affects y(t)."
                ),
            }
        )
    if x_impulse or h_impulse:
        warnings.append(
            {
                "code": "IMPULSE_NUMERICAL_APPROXIMATION",
                "message": (
                    "Dirac impulses are approximated as narrow unit-area pulses of width dt; "
                    "increase num_points for sharper impulse localization."
                ),
            }
        )

    t_list = _sanitize_array(t_grid)
    results = {
        "mode": "continuous",
        "x_expression": x_text,
        "h_expression": h_text,
        "x_latex": x_latex,
        "h_latex": h_latex,
        "y_start": _sanitize_float(t_start) or 0.0,
        "y_end": _sanitize_float(t_end) or 0.0,
        "y_length": len(y_vals),
        "y_start_index": None,
        "dt": _sanitize_float(dt),
        "peak_value": peak_value,
        "peak_magnitude": peak_magnitude,
        "peak_at": peak_at,
        "energy": energy,
        "area_or_sum": area,
    }

    plots = [
        {
            "id": "convolution",
            "type": "convolution",
            "title": "Continuous-Time Convolution y(t) = (x * h)(t)",
            "data": {
                "mode": "continuous",
                "x": t_list,
                "x_values": _sanitize_array(x_vals),
                "h": t_list,
                "h_values": _sanitize_array(h_vals),
                "y": t_list,
                "y_values": _sanitize_array(y_vals),
                "x_label": "x(t)",
                "h_label": "h(t)",
                "y_label": "y(t) = (x * h)(t)",
            },
        }
    ]

    return {
        "results": results,
        "plots": plots,
        "tables": [],
        "warnings": warnings,
    }


def _compute_discrete(payload: Dict[str, Any]) -> Dict[str, Any]:
    x_vals, x_start, x_text, x_latex = _evaluate_discrete_sequence(payload["x_sequence"])
    h_vals, h_start, h_text, h_latex = _evaluate_discrete_sequence(payload["h_sequence"])

    y_vals = np.convolve(x_vals, h_vals, mode="full")
    if not np.all(np.isfinite(y_vals)):
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message="Discrete convolution output overflowed or produced non-finite values.",
            status_code=422,
        )

    y_start = x_start + h_start
    y_len = len(y_vals)
    y_end = y_start + y_len - 1

    nx = np.arange(x_start, x_start + len(x_vals), dtype=float)
    nh = np.arange(h_start, h_start + len(h_vals), dtype=float)
    ny = np.arange(y_start, y_end + 1, dtype=float)

    abs_y = np.abs(y_vals)
    peak_idx = int(np.argmax(abs_y))
    peak_value = _sanitize_float(y_vals[peak_idx])
    peak_magnitude = _sanitize_float(abs_y[peak_idx])
    peak_at = _sanitize_float(ny[peak_idx])
    energy = _sanitize_float(np.sum(y_vals * y_vals))
    total_sum = _sanitize_float(np.sum(y_vals))

    warnings: List[Dict[str, str]] = []
    if y_len > MAX_TABLE_ROWS:
        warnings.append(
            {
                "code": "TRUNCATED_TABLE_SAMPLES",
                "message": f"Output table displays the first {MAX_TABLE_ROWS} of {y_len} discrete samples.",
            }
        )

    rows = [
        {"n": int(ny[i]), "y": _sanitize_float(y_vals[i])}
        for i in range(min(y_len, MAX_TABLE_ROWS))
    ]

    results = {
        "mode": "discrete",
        "x_expression": x_text,
        "h_expression": h_text,
        "x_latex": x_latex,
        "h_latex": h_latex,
        "y_start": float(y_start),
        "y_end": float(y_end),
        "y_length": y_len,
        "y_start_index": y_start,
        "dt": None,
        "peak_value": peak_value,
        "peak_magnitude": peak_magnitude,
        "peak_at": peak_at,
        "energy": energy,
        "area_or_sum": total_sum,
    }

    plots = [
        {
            "id": "convolution",
            "type": "convolution",
            "title": "Discrete-Time Convolution y[n] = (x * h)[n]",
            "data": {
                "mode": "discrete",
                "x": _sanitize_array(nx),
                "x_values": _sanitize_array(x_vals),
                "h": _sanitize_array(nh),
                "h_values": _sanitize_array(h_vals),
                "y": _sanitize_array(ny),
                "y_values": _sanitize_array(y_vals),
                "x_label": "x[n]",
                "h_label": "h[n]",
                "y_label": "y[n] = (x * h)[n]",
            },
        }
    ]

    tables = [
        {
            "id": "convolution-samples",
            "title": "Discrete Output Sequence y[n]",
            "columns": [
                {"key": "n", "label": "Index n"},
                {"key": "y", "label": "y[n]"},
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


def compute_convolution(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Worker entry point for signals.convolution (continuous & discrete modes)."""
    mode = payload.get("mode", "continuous")
    if mode == "continuous":
        return _compute_continuous(payload)
    if mode == "discrete":
        return _compute_discrete(payload)
    raise CalculatorException(
        code="VALIDATION_ERROR",
        message=f"Unsupported convolution mode '{mode}'.",
        status_code=422,
    )
