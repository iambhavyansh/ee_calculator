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


def _strip_leading_zeros(coeffs: List[float]) -> List[float]:
    for idx, c in enumerate(coeffs):
        if abs(float(c)) >= 1e-12:
            return [float(x) for x in coeffs[idx:]]
    return []


def _format_complex_str(re: float, im: float) -> str:
    if abs(im) < 1e-6:
        return f"{re:+.3f}"
    return f"{re:+.3f}{im:+.3f}j"


def _deduplicate_gain_points(
    items: List[Dict[str, Any]],
    tol: float = 1e-4,
) -> List[Dict[str, Any]]:
    unique: List[Dict[str, Any]] = []
    for item in items:
        p = item["point"]
        if not any(
            math.hypot(p["re"] - u["point"]["re"], p["im"] - u["point"]["im"]) <= tol
            and abs(item["gain"] - u["gain"]) <= max(tol, 1e-3 * max(1.0, abs(item["gain"])))
            for u in unique
        ):
            unique.append(item)
    unique.sort(key=lambda it: (round(it["gain"], 6), -round(it["point"]["im"], 6), round(it["point"]["re"], 6)))
    return unique


def _compute_breakaway_points(num: List[float], den: List[float]) -> List[Dict[str, Any]]:
    """
    Finds breakaway and break-in points by solving dK/ds = 0 -> N(s)D'(s) - D(s)N'(s) = 0
    and retaining roots where K = -D(s)/N(s) is real and K >= 0.
    """
    if not num or len(den) <= 1:
        return []

    n_arr = np.asarray(num, dtype=float)
    d_arr = np.asarray(den, dtype=float)
    dn_arr = np.polyder(n_arr)
    dd_arr = np.polyder(d_arr)

    char_break = np.polysub(np.polymul(n_arr, dd_arr), np.polymul(d_arr, dn_arr))
    char_break_clean = _strip_leading_zeros(char_break.tolist())
    if len(char_break_clean) <= 1:
        return []

    roots = np.roots(char_break_clean)
    points: List[Dict[str, Any]] = []
    for r in roots:
        n_val = np.polyval(n_arr, r)
        d_val = np.polyval(d_arr, r)
        if abs(n_val) < 1e-10:
            continue
        k_val = -d_val / n_val
        if abs(k_val.imag) <= 1e-4 and k_val.real >= -1e-6:
            re_val = _sanitize_float(r.real) or 0.0
            im_val = _sanitize_float(r.imag) or 0.0
            k_clean = max(0.0, _sanitize_float(k_val.real) or 0.0)
            points.append({
                "point": {"re": re_val, "im": im_val},
                "gain": k_clean,
            })

    return _deduplicate_gain_points(points)


def _split_jw_poly(coeffs: List[float]) -> Tuple[np.ndarray, np.ndarray]:
    """Splits P(j*w) = P_r(w) + j * P_i(w) returning descending-power arrays."""
    n = len(coeffs) - 1
    pr = [0.0] * (n + 1)
    pi = [0.0] * (n + 1)
    for idx, c in enumerate(coeffs):
        k = n - idx
        rem = k % 4
        if rem == 0:
            pr[k] += c
        elif rem == 1:
            pi[k] += c
        elif rem == 2:
            pr[k] -= c
        else:
            pi[k] -= c
    return np.asarray(pr[::-1], dtype=float), np.asarray(pi[::-1], dtype=float)


def _find_imaginary_axis_crossings(num: List[float], den: List[float]) -> List[Dict[str, Any]]:
    """Finds exact points on the imaginary axis s = j*w where D(jw) + K*N(jw) = 0 for K >= 0."""
    if not num or not den:
        return []

    nr, ni = _split_jw_poly(num)
    dr, di = _split_jw_poly(den)
    elim = np.polysub(np.polymul(dr, ni), np.polymul(di, nr))
    elim_clean = _strip_leading_zeros(elim.tolist())

    crossings: List[Dict[str, Any]] = []
    if len(elim_clean) <= 1:
        # Degenerate case where Dr*Ni - Di*Nr is identically zero; check w=0 only if nonzero
        candidate_omegas = [0.0]
    else:
        roots = np.roots(elim_clean)
        candidate_omegas = [float(r.real) for r in roots if abs(r.imag) <= 1e-5]

    for w in candidate_omegas:
        s = 1j * w
        n_val = np.polyval(num, s)
        d_val = np.polyval(den, s)
        if abs(n_val) < 1e-10:
            continue
        k_val = -d_val / n_val
        if abs(k_val.imag) <= 1e-4 and k_val.real >= -1e-6:
            k_clean = max(0.0, _sanitize_float(k_val.real) or 0.0)
            # Confirm residual is small
            if abs(d_val + k_clean * n_val) <= 1e-4 * (1.0 + k_clean + abs(d_val)):
                crossings.append({
                    "point": {"re": 0.0, "im": _sanitize_float(w) or 0.0},
                    "gain": k_clean,
                })

    return _deduplicate_gain_points(crossings)


def _find_unit_circle_crossings(num: List[float], den: List[float]) -> List[Dict[str, Any]]:
    """
    Finds exact points on the unit circle |z| = 1 where D(z) + K*N(z) = 0 for K >= 0,
    using Möbius substitution z = (1 + ju)/(1 - ju) plus explicit z = -1 check.
    """
    if not num or not den:
        return []

    max_len = max(len(num), len(den))
    num_pad = [0.0] * (max_len - len(num)) + list(num)
    den_pad = [0.0] * (max_len - len(den)) + list(den)
    deg = max_len - 1

    def to_ju_poly(coeffs: List[float]) -> List[float]:
        res = np.array([0.0])
        for idx, c in enumerate(coeffs):
            if abs(c) < 1e-14:
                continue
            k = deg - idx
            p1 = np.array([1.0])
            for _ in range(k):
                p1 = np.polymul(p1, [1.0, 1.0])  # (1 + ju)
            p2 = np.array([1.0])
            for _ in range(deg - k):
                p2 = np.polymul(p2, [-1.0, 1.0])  # (1 - ju)
            res = np.polyadd(res, c * np.polymul(p1, p2))
        return res.tolist()

    nu = to_ju_poly(num_pad)
    du = to_ju_poly(den_pad)
    nr, ni = _split_jw_poly(nu)
    dr, di = _split_jw_poly(du)
    elim = np.polysub(np.polymul(dr, ni), np.polymul(di, nr))
    elim_clean = _strip_leading_zeros(elim.tolist())

    crossings: List[Dict[str, Any]] = []
    if len(elim_clean) > 1:
        roots = np.roots(elim_clean)
        for r in roots:
            if abs(r.imag) <= 1e-5:
                u = float(r.real)
                z = (1.0 + 1j * u) / (1.0 - 1j * u)
                n_val = np.polyval(num, z)
                d_val = np.polyval(den, z)
                if abs(n_val) < 1e-10:
                    continue
                k_val = -d_val / n_val
                if abs(k_val.imag) <= 1e-4 and k_val.real >= -1e-6:
                    k_clean = max(0.0, _sanitize_float(k_val.real) or 0.0)
                    if abs(d_val + k_clean * n_val) <= 1e-4 * (1.0 + k_clean + abs(d_val)):
                        crossings.append({
                            "point": {
                                "re": _sanitize_float(z.real) or 0.0,
                                "im": _sanitize_float(z.imag) or 0.0,
                            },
                            "gain": k_clean,
                        })

    # Explicit check for z = -1 (excluded by z = (1+ju)/(1-ju) at infinity)
    n_m1 = np.polyval(num, -1.0)
    d_m1 = np.polyval(den, -1.0)
    if abs(n_m1) >= 1e-10:
        k_m1 = -d_m1 / n_m1
        if abs(np.imag(k_m1)) <= 1e-6 and float(np.real(k_m1)) >= -1e-6:
            crossings.append({
                "point": {"re": -1.0, "im": 0.0},
                "gain": max(0.0, _sanitize_float(np.real(k_m1)) or 0.0),
            })

    return _deduplicate_gain_points(crossings)


def compute_root_locus(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core mathematical logic for Root Locus calculation.
    Runs inside the worker process.
    """
    sys_input = payload.get("system")
    gain_start = payload.get("gain_start")
    gain_end = payload.get("gain_end")
    num_points = payload.get("num_points")

    tf_raw = create_control_system(sys_input)
    is_ss = (
        sys_input.get("type") == "ss"
        if isinstance(sys_input, dict)
        else getattr(sys_input, "type", "tf") == "ss"
    )

    warnings: List[Dict[str, str]] = []
    hidden_modes: List[Dict[str, float]] = []

    if is_ss:
        hidden_modes = detect_ss_hidden_modes(sys_input, tf_raw)
        tf_eval = control.minreal(tf_raw, verbose=False)
    else:
        tf_eval = tf_raw

    if hidden_modes:
        formatted_modes = [_format_complex_str(m["re"], m["im"]) for m in hidden_modes]
        warnings.append({
            "code": "HIDDEN_MODES_CANCELLED",
            "message": (
                f"State-space system contains {len(hidden_modes)} hidden mode(s) "
                f"cancelled in transfer function: {', '.join(formatted_modes)}."
            ),
        })

    is_discrete = tf_eval.dt is not None and tf_eval.dt > 0
    dt = float(tf_eval.dt) if is_discrete else None
    domain = "discrete" if is_discrete else "continuous"

    poles_list, zeros_list = extract_poles_and_zeros(tf_eval)
    open_loop_poles = [
        {"re": _sanitize_float(p["re"]) or 0.0, "im": _sanitize_float(p["im"]) or 0.0}
        for p in poles_list
    ]
    open_loop_zeros = [
        {"re": _sanitize_float(z["re"]) or 0.0, "im": _sanitize_float(z["im"]) or 0.0}
        for z in zeros_list
    ]

    num_coeffs = _strip_leading_zeros([float(x) for x in np.asarray(tf_eval.num[0][0], dtype=float)])
    den_coeffs = _strip_leading_zeros([float(x) for x in np.asarray(tf_eval.den[0][0], dtype=float)])

    deg_num = max(0, len(num_coeffs) - 1) if num_coeffs else 0
    deg_den = max(0, len(den_coeffs) - 1) if den_coeffs else 0

    def _empty_response(warn_code: str, warn_msg: str) -> Dict[str, Any]:
        warnings.append({"code": warn_code, "message": warn_msg})
        asymptotes = {"count": 0, "centroid": None, "angles_deg": []}
        return {
            "results": {
                "domain": domain,
                "dt": dt,
                "open_loop_poles": open_loop_poles,
                "open_loop_zeros": open_loop_zeros,
                "num_branches": 0,
                "asymptotes": asymptotes,
                "breakaway_points": [],
                "imaginary_axis_crossings": [],
                "stability_boundary_crossings": [],
                "gain_range": {"min": None, "max": None, "num_points": 0},
            },
            "plots": [
                {
                    "id": "root-locus",
                    "type": "root_locus",
                    "title": "Root Locus Plot",
                    "data": {
                        "domain": domain,
                        "dt": dt,
                        "gains": [],
                        "branches": [],
                        "open_loop_poles": open_loop_poles,
                        "open_loop_zeros": open_loop_zeros,
                        "asymptotes": asymptotes,
                        "breakaway_points": [],
                        "stability_boundary_crossings": [],
                    },
                }
            ],
            "tables": [],
            "warnings": warnings,
        }

    if not num_coeffs:
        return _empty_response(
            "ZERO_NUMERATOR",
            "Transfer function numerator is identically zero; closed-loop poles remain fixed at open-loop poles.",
        )

    if deg_num > deg_den:
        return _empty_response(
            "IMPROPER_TRANSFER_FUNCTION",
            "Root locus requires a proper transfer function (numerator degree <= denominator degree); improper systems have poles originating at infinity.",
        )

    if deg_den == 0:
        return _empty_response(
            "NO_OPEN_LOOP_POLES",
            "System is a static gain with no open-loop poles; no root locus branches exist.",
        )

    # 1. Determine gain vector and compute root locus map
    gains_custom = None
    if gain_start is not None or gain_end is not None:
        g_min = float(gain_start) if gain_start is not None else 0.0
        g_max = (
            float(gain_end)
            if gain_end is not None
            else max(g_min * 10.0, g_min + 100.0)
        )
        n_pts = int(num_points) if num_points is not None else 200
        gains_custom = np.linspace(g_min, g_max, n_pts)
    elif num_points is not None:
        rl_auto = control.root_locus_map(tf_eval)
        g_min = float(rl_auto.gains[0])
        g_max = float(rl_auto.gains[-1]) if float(rl_auto.gains[-1]) > g_min else g_min + 10.0
        gains_custom = np.linspace(g_min, g_max, int(num_points))

    if gains_custom is not None:
        rl_data = control.root_locus_map(tf_eval, gains=gains_custom)
    else:
        rl_data = control.root_locus_map(tf_eval)

    gains_arr = np.asarray(rl_data.gains, dtype=float)
    loci_arr = np.asarray(rl_data.loci, dtype=complex)
    if loci_arr.ndim == 1:
        loci_arr = loci_arr[:, np.newaxis]

    gains_out = [_sanitize_float(g) for g in gains_arr]
    num_branches = loci_arr.shape[1]
    branches: List[Dict[str, Any]] = []
    for b_idx in range(num_branches):
        branches.append({
            "branch_index": b_idx,
            "real": [_sanitize_float(np.real(pt)) for pt in loci_arr[:, b_idx]],
            "imag": [_sanitize_float(np.imag(pt)) for pt in loci_arr[:, b_idx]],
        })

    # 2. Asymptotes
    excess = deg_den - deg_num
    if excess > 0:
        sum_p = sum(p["re"] for p in open_loop_poles)
        sum_z = sum(z["re"] for z in open_loop_zeros)
        centroid = _sanitize_float((sum_p - sum_z) / excess)
        # Positive high-frequency gain uses odd multiples of 180/(n-m); negative uses even multiples
        hf_gain_sign = (num_coeffs[0] / den_coeffs[0]) >= 0
        if hf_gain_sign:
            angles = [float(((2 * k + 1) * 180.0) / excess) for k in range(excess)]
        else:
            angles = [float((2 * k * 180.0) / excess) for k in range(excess)]
        asymptotes = {
            "count": excess,
            "centroid": centroid,
            "angles_deg": angles,
        }
    else:
        asymptotes = {
            "count": 0,
            "centroid": None,
            "angles_deg": [],
        }

    # 3. Breakaway / break-in points
    breakaway_points = _compute_breakaway_points(num_coeffs, den_coeffs)

    # 4. Crossings
    imaginary_axis_crossings = _find_imaginary_axis_crossings(num_coeffs, den_coeffs)
    if is_discrete:
        stability_boundary_crossings = _find_unit_circle_crossings(num_coeffs, den_coeffs)
    else:
        stability_boundary_crossings = list(imaginary_axis_crossings)

    gain_range = {
        "min": _sanitize_float(np.min(gains_arr)) if len(gains_arr) > 0 else None,
        "max": _sanitize_float(np.max(gains_arr)) if len(gains_arr) > 0 else None,
        "num_points": int(len(gains_arr)),
    }

    results = {
        "domain": domain,
        "dt": dt,
        "open_loop_poles": open_loop_poles,
        "open_loop_zeros": open_loop_zeros,
        "num_branches": num_branches,
        "asymptotes": asymptotes,
        "breakaway_points": breakaway_points,
        "imaginary_axis_crossings": imaginary_axis_crossings,
        "stability_boundary_crossings": stability_boundary_crossings,
        "gain_range": gain_range,
    }

    plot_data = {
        "domain": domain,
        "dt": dt,
        "gains": gains_out,
        "branches": branches,
        "open_loop_poles": open_loop_poles,
        "open_loop_zeros": open_loop_zeros,
        "asymptotes": asymptotes,
        "breakaway_points": breakaway_points,
        "stability_boundary_crossings": stability_boundary_crossings,
    }

    return {
        "results": results,
        "plots": [
            {
                "id": "root-locus",
                "type": "root_locus",
                "title": "Root Locus Plot",
                "data": plot_data,
            }
        ],
        "tables": [],
        "warnings": warnings,
    }

