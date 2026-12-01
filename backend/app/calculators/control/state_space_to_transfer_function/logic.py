import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import control

from backend.app.core.control_engine import (
    create_control_system,
    detect_ss_hidden_modes,
    extract_poles_and_zeros,
)


def _sanitize_float(val: Any) -> Optional[float]:
    """Sanitizes floats, replacing nan/inf with None and -0.0 with 0.0."""
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        if abs(f) < 1e-12:
            return 0.0
        if abs(f - round(f)) < 1e-11 and abs(f) < 1e9:
            return float(round(f))
        return f
    except (TypeError, ValueError):
        return None


def _clean_poly_coeffs(coeffs: List[float], tol: float = 1e-11) -> List[float]:
    """Snaps near-zero terms to 0.0 and strips leading zeros (keeping [0.0] if all zero)."""
    cleaned = [0.0 if abs(float(c)) < tol else float(c) for c in coeffs]
    for idx, c in enumerate(cleaned):
        if c != 0.0:
            return cleaned[idx:]
    return [0.0]


def _format_coeff(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.6g}"


def _format_polynomial(coeffs: List[float], var: str = "s") -> Tuple[str, str]:
    n = len(coeffs) - 1
    text_terms: List[str] = []
    latex_terms: List[str] = []

    for idx, c in enumerate(coeffs):
        if abs(c) < 1e-12:
            continue
        pwr = n - idx
        sign = "-" if c < 0 else "+"
        mag = abs(c)
        mag_str = _format_coeff(mag)
        show_coeff = not (pwr > 0 and abs(mag - 1.0) < 1e-9)

        if pwr == 0:
            t_term = mag_str
            l_term = mag_str
        elif pwr == 1:
            t_term = f"{mag_str}{var}" if show_coeff else var
            l_term = f"{mag_str}{var}" if show_coeff else var
        else:
            t_term = f"{mag_str}{var}^{pwr}" if show_coeff else f"{var}^{pwr}"
            l_term = f"{mag_str}{var}^{{{pwr}}}" if show_coeff else f"{var}^{{{pwr}}}"

        if not text_terms:
            text_terms.append(f"-{t_term}" if sign == "-" else t_term)
            latex_terms.append(f"-{l_term}" if sign == "-" else l_term)
        else:
            text_terms.append(f" {sign} {t_term}")
            latex_terms.append(f" {sign} {l_term}")

    if not text_terms:
        return "0", "0"
    return "".join(text_terms), "".join(latex_terms)


def _format_complex_str(re: float, im: float) -> str:
    if abs(im) < 1e-6:
        return f"{re:+.3f}"
    return f"{re:+.3f}{im:+.3f}j"


def compute_ss_to_tf(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converts a SISO state-space model (A, B, C, D) into a minimal transfer function
    with text/LaTeX forms and hidden-mode cancellation warnings.
    Runs inside the worker process.
    """
    sys_input = payload.get("system")
    a_mat = sys_input["A"] if isinstance(sys_input, dict) else sys_input.A
    state_order = len(a_mat)

    tf_raw = create_control_system(sys_input)
    hidden_modes_raw = detect_ss_hidden_modes(sys_input, tf_raw)
    tf_min = control.minreal(tf_raw, verbose=False)

    is_discrete = tf_min.dt is not None and tf_min.dt > 0
    dt = float(tf_min.dt) if is_discrete else None
    domain = "discrete" if is_discrete else "continuous"
    var = "z" if is_discrete else "s"

    raw_num = [float(x) for x in np.asarray(tf_min.num[0][0], dtype=float)]
    raw_den = [float(x) for x in np.asarray(tf_min.den[0][0], dtype=float)]

    den_coeffs = _clean_poly_coeffs(raw_den)
    num_coeffs = _clean_poly_coeffs(raw_num)

    # Normalize denominator to be monic (leading coefficient = 1.0)
    if den_coeffs and den_coeffs[0] != 0.0 and abs(den_coeffs[0] - 1.0) > 1e-12:
        lead = den_coeffs[0]
        den_coeffs = [_sanitize_float(c / lead) or 0.0 for c in den_coeffs]
        num_coeffs = [_sanitize_float(c / lead) or 0.0 for c in num_coeffs]
    else:
        den_coeffs = [_sanitize_float(c) or 0.0 for c in den_coeffs]
        num_coeffs = [_sanitize_float(c) or 0.0 for c in num_coeffs]

    tf_order = max(0, len(den_coeffs) - 1)

    num_text, num_latex = _format_polynomial(num_coeffs, var=var)
    den_text, den_latex = _format_polynomial(den_coeffs, var=var)

    if tf_order == 0 and abs(den_coeffs[0] - 1.0) < 1e-9:
        expr_text = f"G({var}) = {num_text}"
        expr_latex = f"G({var}) = {num_latex}"
    else:
        expr_text = f"G({var}) = ({num_text}) / ({den_text})"
        expr_latex = f"G({var}) = \\frac{{{num_latex}}}{{{den_latex}}}"

    poles_list, zeros_list = extract_poles_and_zeros(tf_min)
    poles = [
        {"re": _sanitize_float(p["re"]) or 0.0, "im": _sanitize_float(p["im"]) or 0.0}
        for p in poles_list
    ]
    zeros = [
        {"re": _sanitize_float(z["re"]) or 0.0, "im": _sanitize_float(z["im"]) or 0.0}
        for z in zeros_list
    ]
    hidden_modes = [
        {"re": _sanitize_float(m["re"]) or 0.0, "im": _sanitize_float(m["im"]) or 0.0}
        for m in hidden_modes_raw
    ]

    warnings: List[Dict[str, str]] = []

    if hidden_modes:
        formatted_modes = [_format_complex_str(m["re"], m["im"]) for m in hidden_modes]
        warnings.append({
            "code": "HIDDEN_MODES_CANCELLED",
            "message": (
                f"State-space system contains {len(hidden_modes)} hidden mode(s) "
                f"cancelled in transfer function: {', '.join(formatted_modes)}."
            ),
        })

    is_zero_tf = len(num_coeffs) == 1 and num_coeffs[0] == 0.0
    if is_zero_tf:
        warnings.append({
            "code": "ZERO_TRANSFER_FUNCTION",
            "message": "Converted transfer function is identically zero (no input-output coupling).",
        })

    # Compute DC gain: G(0) for continuous, G(1) for discrete
    eval_pt = 1.0 if is_discrete else 0.0
    den_at_dc = float(np.polyval(den_coeffs, eval_pt))
    num_at_dc = float(np.polyval(num_coeffs, eval_pt))
    dc_gain: Optional[float] = None
    if abs(den_at_dc) < 1e-10:
        if not is_zero_tf:
            warnings.append({
                "code": "INFINITE_DC_GAIN",
                "message": (
                    f"System has a pole at {'z = 1' if is_discrete else 's = 0'}; "
                    "DC gain is infinite."
                ),
            })
    else:
        dc_gain = _sanitize_float(num_at_dc / den_at_dc)

    results = {
        "domain": domain,
        "dt": dt,
        "state_order": state_order,
        "tf_order": tf_order,
        "numerator": num_coeffs,
        "denominator": den_coeffs,
        "expression": {
            "text": expr_text,
            "latex": expr_latex,
        },
        "poles": poles,
        "zeros": zeros,
        "hidden_modes": hidden_modes,
        "dc_gain": dc_gain,
    }

    return {
        "results": results,
        "plots": [],
        "tables": [],
        "warnings": warnings,
    }
