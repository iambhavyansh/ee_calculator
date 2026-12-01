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
        if abs(f) < 1e-15:
            return 0.0
        return f
    except (TypeError, ValueError):
        return None


def _effective_degree(coeffs: List[float]) -> int:
    """Returns effective polynomial degree ignoring leading near-zero coefficients."""
    for idx, c in enumerate(coeffs):
        if abs(float(c)) >= 1e-12:
            return len(coeffs) - 1 - idx
    return 0


def _group_roots(raw_roots: np.ndarray, tol: float = 1e-4) -> List[Tuple[complex, int]]:
    """
    Groups roots that are equal within `tol` and returns [(mean_root, multiplicity)].
    Preserves deterministic ordering by real part (descending), then imaginary part.
    """
    groups: List[List[complex]] = []
    for root in raw_roots:
        r = complex(root)
        placed = False
        for grp in groups:
            if abs(r - grp[0]) <= tol:
                grp.append(r)
                placed = True
                break
        if not placed:
            groups.append([r])

    summarized = [(complex(np.mean(grp)), len(grp)) for grp in groups]
    summarized.sort(key=lambda item: (-round(item[0].real, 6), -abs(round(item[0].imag, 6)), -round(item[0].imag, 6)))
    return summarized


def _pole_damping_and_freq(
    p: complex,
    is_discrete: bool,
    dt: Optional[float],
) -> Tuple[Optional[float], Optional[float]]:
    """
    Computes (damping_ratio, natural_freq) for a pole in s-plane or z-plane.
    Returns (None, None) when undefined (e.g. pole at origin s=0 or z=0).
    """
    if is_discrete:
        if dt is None or dt <= 0 or abs(p) < 1e-12:
            return None, None
        try:
            s_equiv = np.log(p) / dt
            wn = float(abs(s_equiv))
            if wn < 1e-12:
                return None, 0.0
            zeta = float(-np.real(s_equiv) / wn)
            return _sanitize_float(zeta), _sanitize_float(wn)
        except Exception:
            return None, None
    else:
        wn = float(abs(p))
        if wn < 1e-12:
            return None, 0.0
        zeta = float(-p.real / wn)
        return _sanitize_float(zeta), _sanitize_float(wn)


def _format_complex_str(re: float, im: float) -> str:
    if abs(im) < 1e-6:
        return f"{re:+.3f}"
    return f"{re:+.3f}{im:+.3f}j"


def compute_pole_zero(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core mathematical logic for Pole-Zero Plot calculation.
    Runs inside the worker process.
    """
    sys_input = payload.get("system")
    tf_raw = create_control_system(sys_input)

    is_ss = (
        sys_input.get("type") == "ss"
        if isinstance(sys_input, dict)
        else getattr(sys_input, "type", "tf") == "ss"
    )

    hidden_modes: List[Dict[str, float]] = []
    if is_ss:
        hidden_modes = detect_ss_hidden_modes(sys_input, tf_raw)
        tf_eval = control.minreal(tf_raw, verbose=False)
    else:
        tf_eval = tf_raw

    is_discrete = tf_eval.dt is not None and tf_eval.dt > 0
    dt = float(tf_eval.dt) if is_discrete else None
    domain = "discrete" if is_discrete else "continuous"

    raw_poles = np.asarray(tf_eval.poles(), dtype=complex)
    raw_zeros = np.asarray(tf_eval.zeros(), dtype=complex)

    poles_list, zeros_list = extract_poles_and_zeros(tf_eval)
    poles = [
        {"re": _sanitize_float(p["re"]) or 0.0, "im": _sanitize_float(p["im"]) or 0.0}
        for p in poles_list
    ]
    zeros = [
        {"re": _sanitize_float(z["re"]) or 0.0, "im": _sanitize_float(z["im"]) or 0.0}
        for z in zeros_list
    ]

    grouped_poles = _group_roots(raw_poles)
    grouped_zeros = _group_roots(raw_zeros)

    # Stability classification
    tol = 1e-6
    unstable_pole_count = 0
    boundary_pole_count = 0
    has_repeated_boundary_pole = False

    for root, mult in grouped_poles:
        if is_discrete:
            mag = abs(root)
            if mag > 1.0 + tol:
                unstable_pole_count += mult
            elif abs(mag - 1.0) <= tol:
                boundary_pole_count += mult
                if mult >= 2:
                    has_repeated_boundary_pole = True
        else:
            if root.real > tol:
                unstable_pole_count += mult
            elif abs(root.real) <= tol:
                boundary_pole_count += mult
                if mult >= 2:
                    has_repeated_boundary_pole = True

    if unstable_pole_count > 0 or has_repeated_boundary_pole:
        stability_status = "unstable"
        is_stable = False
    elif boundary_pole_count > 0:
        stability_status = "marginally_stable"
        is_stable = False
    else:
        stability_status = "stable"
        is_stable = True

    # Build warnings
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

    if unstable_pole_count > 0:
        region = "outside the unit circle" if is_discrete else "in the right-half plane"
        warnings.append({
            "code": "OPEN_LOOP_UNSTABLE",
            "message": f"System has {unstable_pole_count} pole(s) {region}.",
        })

    if has_repeated_boundary_pole:
        boundary_name = "unit circle" if is_discrete else "imaginary axis"
        warnings.append({
            "code": "REPEATED_BOUNDARY_POLE",
            "message": f"System has repeated pole(s) on the {boundary_name}, making it unstable.",
        })
    elif boundary_pole_count > 0:
        boundary_name = "unit circle" if is_discrete else "imaginary axis"
        warnings.append({
            "code": "IMAGINARY_AXIS_POLE",
            "message": f"System has {boundary_pole_count} simple pole(s) on the {boundary_name} (marginally stable).",
        })

    if not is_ss:
        if isinstance(sys_input, dict):
            num_coeffs = sys_input.get("numerator", [])
            den_coeffs = sys_input.get("denominator", [])
        else:
            num_coeffs = sys_input.numerator
            den_coeffs = sys_input.denominator
        if _effective_degree(num_coeffs) > _effective_degree(den_coeffs):
            warnings.append({
                "code": "IMPROPER_TRANSFER_FUNCTION",
                "message": "Transfer function is improper (numerator degree exceeds denominator degree); system has excess zeros at infinity.",
            })

        # Check explicit pole-zero overlap on TF inputs
        cancelled_pairs = [
            p for p, _ in grouped_poles if any(abs(p - z) <= 1e-4 for z, _ in grouped_zeros)
        ]
        if cancelled_pairs:
            formatted_c = [_format_complex_str(c.real, c.imag) for c in cancelled_pairs]
            warnings.append({
                "code": "POLE_ZERO_CANCELLATION",
                "message": f"Transfer function contains overlapping pole-zero pair(s) near: {', '.join(formatted_c)}.",
            })

    if len(poles) == 0 and len(zeros) == 0:
        warnings.append({
            "code": "NO_POLES_OR_ZEROS",
            "message": "System is a pure static gain with no finite poles or zeros.",
        })

    # Build summary table rows
    table_rows: List[Dict[str, Any]] = []
    for root, mult in grouped_poles:
        re_val = _sanitize_float(root.real) or 0.0
        im_val = _sanitize_float(root.imag) or 0.0
        mag_val = _sanitize_float(abs(root)) or 0.0
        angle_deg = _sanitize_float(math.degrees(math.atan2(im_val, re_val))) or 0.0
        zeta, wn = _pole_damping_and_freq(root, is_discrete=is_discrete, dt=dt)
        table_rows.append({
            "kind": "pole",
            "re": re_val,
            "im": im_val,
            "magnitude": mag_val,
            "angle_deg": angle_deg,
            "multiplicity": mult,
            "damping_ratio": zeta,
            "natural_freq": wn,
        })

    for root, mult in grouped_zeros:
        re_val = _sanitize_float(root.real) or 0.0
        im_val = _sanitize_float(root.imag) or 0.0
        mag_val = _sanitize_float(abs(root)) or 0.0
        angle_deg = _sanitize_float(math.degrees(math.atan2(im_val, re_val))) or 0.0
        table_rows.append({
            "kind": "zero",
            "re": re_val,
            "im": im_val,
            "magnitude": mag_val,
            "angle_deg": angle_deg,
            "multiplicity": mult,
            "damping_ratio": None,
            "natural_freq": None,
        })

    results = {
        "domain": domain,
        "dt": dt,
        "stability_status": stability_status,
        "is_stable": is_stable,
        "poles": poles,
        "zeros": zeros,
        "num_poles": len(poles),
        "num_zeros": len(zeros),
        "unstable_pole_count": unstable_pole_count,
        "boundary_pole_count": boundary_pole_count,
    }

    plot_data = {
        "domain": domain,
        "dt": dt,
        "poles": poles,
        "zeros": zeros,
    }

    table = {
        "id": "pole-zero-summary",
        "title": "Poles & Zeros Summary",
        "columns": [
            {"key": "kind", "label": "Type"},
            {"key": "re", "label": "Real"},
            {"key": "im", "label": "Imaginary"},
            {"key": "magnitude", "label": "Magnitude"},
            {"key": "angle_deg", "label": "Angle", "unit": "deg"},
            {"key": "multiplicity", "label": "Multiplicity"},
            {"key": "damping_ratio", "label": "Damping Ratio (ζ)"},
            {"key": "natural_freq", "label": "Natural Freq (ωn)", "unit": "rad/s"},
        ],
        "rows": table_rows,
    }

    return {
        "results": results,
        "plots": [
            {
                "id": "pole-zero",
                "type": "pole_zero",
                "title": "Pole-Zero Map",
                "data": plot_data,
            }
        ],
        "tables": [table],
        "warnings": warnings,
    }

