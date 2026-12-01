import math
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import control

from backend.app.core.control_engine import create_control_system, detect_ss_hidden_modes
from backend.app.core.errors import CalculatorException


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


def _format_coeff(val: float) -> str:
    """Formats a coefficient cleanly without trailing .0 when integer-like."""
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.6g}"


def _format_polynomial(coeffs: List[float], var: str = "s") -> Tuple[str, str]:
    """Formats descending-power polynomial coefficients into readable text and LaTeX."""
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


class _EpsPoly:
    """Polynomial in ascending powers of ε: c[0] + c[1]*ε + c[2]*ε^2 + ..."""

    def __init__(self, coeffs: List[float], scale_ref: float = 1.0) -> None:
        tol = max(1e-12, 1e-11 * scale_ref)
        cleaned = [0.0 if abs(x) <= tol else float(x) for x in coeffs]
        while len(cleaned) > 1 and cleaned[-1] == 0.0:
            cleaned.pop()
        self.c = cleaned if cleaned else [0.0]

    def is_zero(self) -> bool:
        return all(x == 0.0 for x in self.c)

    def max_abs(self) -> float:
        return max((abs(x) for x in self.c), default=0.0)

    def __add__(self, other: "_EpsPoly") -> "_EpsPoly":
        n = max(len(self.c), len(other.c))
        scale = max(self.max_abs(), other.max_abs(), 1.0)
        res = [
            (self.c[i] if i < len(self.c) else 0.0) + (other.c[i] if i < len(other.c) else 0.0)
            for i in range(n)
        ]
        return _EpsPoly(res, scale_ref=scale)

    def __sub__(self, other: "_EpsPoly") -> "_EpsPoly":
        n = max(len(self.c), len(other.c))
        scale = max(self.max_abs(), other.max_abs(), 1.0)
        res = [
            (self.c[i] if i < len(self.c) else 0.0) - (other.c[i] if i < len(other.c) else 0.0)
            for i in range(n)
        ]
        return _EpsPoly(res, scale_ref=scale)

    def __mul__(self, other: "_EpsPoly") -> "_EpsPoly":
        res = [0.0] * (len(self.c) + len(other.c) - 1)
        for i, a in enumerate(self.c):
            if a == 0.0:
                continue
            for j, b in enumerate(other.c):
                if b == 0.0:
                    continue
                res[i + j] += a * b
        scale = max(self.max_abs() * other.max_abs(), 1.0)
        return _EpsPoly(res, scale_ref=scale)

    def eval(self, eps: float = 1e-6) -> float:
        total = 0.0
        for i, c in enumerate(self.c):
            if c != 0.0:
                total += c * (eps ** i)
        return total


class _EpsRat:
    """Rational function of ε = num(ε) / den(ε) for exact ε -> 0+ sign tracking."""

    def __init__(self, num: Union[_EpsPoly, List[float]], den: Optional[Union[_EpsPoly, List[float]]] = None) -> None:
        self.num = num if isinstance(num, _EpsPoly) else _EpsPoly(num)
        self.den = den if isinstance(den, _EpsPoly) else _EpsPoly(den if den is not None else [1.0])
        self._normalize()

    def _normalize(self) -> None:
        if self.num.is_zero():
            self.num = _EpsPoly([0.0])
            self.den = _EpsPoly([1.0])
            return
        # Factor out common powers of ε
        kn = next((i for i, v in enumerate(self.num.c) if v != 0.0), 0)
        kd = next((i for i, v in enumerate(self.den.c) if v != 0.0), 0)
        common_eps = min(kn, kd)
        if common_eps > 0:
            self.num = _EpsPoly(self.num.c[common_eps:])
            self.den = _EpsPoly(self.den.c[common_eps:])
        # Rescale magnitudes to prevent overflow/underflow
        scale = max(self.num.max_abs(), self.den.max_abs())
        if scale > 0 and (scale > 1e6 or scale < 1e-6):
            self.num = _EpsPoly([x / scale for x in self.num.c], scale_ref=1.0)
            self.den = _EpsPoly([x / scale for x in self.den.c], scale_ref=1.0)

    def is_zero(self) -> bool:
        return self.num.is_zero()

    def is_pure_eps(self) -> bool:
        return (
            len(self.num.c) == 2
            and self.num.c[0] == 0.0
            and abs(self.num.c[1] - 1.0) < 1e-12
            and len(self.den.c) == 1
            and abs(self.den.c[0] - 1.0) < 1e-12
        )

    def sign_eps_plus(self) -> int:
        if self.is_zero():
            return 0
        kn = next(i for i, v in enumerate(self.num.c) if v != 0.0)
        kd = next(i for i, v in enumerate(self.den.c) if v != 0.0)
        ratio = self.num.c[kn] / self.den.c[kd]
        return 1 if ratio > 0 else -1

    def __sub__(self, other: "_EpsRat") -> "_EpsRat":
        return _EpsRat(self.num * other.den - other.num * self.den, self.den * other.den)

    def __mul__(self, other: "_EpsRat") -> "_EpsRat":
        return _EpsRat(self.num * other.num, self.den * other.den)

    def __truediv__(self, other: "_EpsRat") -> "_EpsRat":
        return _EpsRat(self.num * other.den, self.den * other.num)

    def eval(self, eps: float = 1e-6) -> Optional[float]:
        d = self.den.eval(eps)
        if abs(d) < 1e-30:
            return None
        return _sanitize_float(self.num.eval(eps) / d)


def _strip_leading_zeros(coeffs: List[float]) -> List[float]:
    for idx, c in enumerate(coeffs):
        if abs(c) >= 1e-12:
            return [float(x) for x in coeffs[idx:]]
    return []


def _format_complex_str(re: float, im: float) -> str:
    if abs(im) < 1e-6:
        return f"{re:+.3f}"
    return f"{re:+.3f}{im:+.3f}j"


def _analyze_jw_roots(poly_coeffs: List[float]) -> Tuple[int, bool]:
    """
    Counts jω-axis roots and checks if any jω-axis root is repeated (multiplicity >= 2).
    """
    if len(poly_coeffs) <= 1:
        return 0, False

    roots = np.roots(poly_coeffs)
    jw_roots = [complex(r) for r in roots if abs(r.real) <= 1e-4]
    jw_count = len(jw_roots)
    if jw_count <= 1:
        return jw_count, False

    # Group jw roots to detect multiplicity >= 2
    groups: List[List[complex]] = []
    for r in jw_roots:
        placed = False
        for grp in groups:
            if abs(r - grp[0]) <= 1e-3:
                grp.append(r)
                placed = True
                break
        if not placed:
            groups.append([r])

    has_repeated = any(len(grp) >= 2 for grp in groups)
    return jw_count, has_repeated


def compute_routh_hurwitz(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core mathematical logic for Routh-Hurwitz stability analysis.
    Runs inside the worker process.
    """
    sys_input = payload.get("system")
    characteristic_target = payload.get("characteristic_target", "denominator")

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
        num_coeffs = [float(x) for x in np.asarray(tf_eval.num[0][0], dtype=float)]
        den_coeffs = [float(x) for x in np.asarray(tf_eval.den[0][0], dtype=float)]
    else:
        num_coeffs = [float(x) for x in (sys_input["numerator"] if isinstance(sys_input, dict) else sys_input.numerator)]
        den_coeffs = [float(x) for x in (sys_input["denominator"] if isinstance(sys_input, dict) else sys_input.denominator)]

    if hidden_modes:
        formatted_modes = [_format_complex_str(m["re"], m["im"]) for m in hidden_modes]
        warnings.append({
            "code": "HIDDEN_MODES_CANCELLED",
            "message": (
                f"State-space system contains {len(hidden_modes)} hidden mode(s) "
                f"cancelled in transfer function: {', '.join(formatted_modes)}."
            ),
        })

    if characteristic_target == "closed_loop":
        max_len = max(len(num_coeffs), len(den_coeffs))
        num_pad = [0.0] * (max_len - len(num_coeffs)) + num_coeffs
        den_pad = [0.0] * (max_len - len(den_coeffs)) + den_coeffs
        raw_char = [d + n for d, n in zip(den_pad, num_pad)]
        char_coeffs = _strip_leading_zeros(raw_char)
        if not char_coeffs:
            raise CalculatorException(
                code="VALIDATION_ERROR",
                message="Closed-loop characteristic polynomial D(s) + N(s) cannot be identically zero.",
                status_code=422,
            )
    else:
        char_coeffs = _strip_leading_zeros(den_coeffs)

    degree = len(char_coeffs) - 1
    poly_text, poly_latex = _format_polynomial(char_coeffs, var="s")

    # Build Routh array
    cols = (degree // 2) + 1
    row_eps_flags: List[bool] = []
    row_notes: List[Optional[str]] = []
    special_cases_set: List[str] = []
    auxiliary_polynomials: List[Dict[str, Any]] = []

    if degree == 0:
        rows: List[List[_EpsRat]] = [[_EpsRat([char_coeffs[0]])]]
        row_eps_flags = [False]
        row_notes = [None]
        warnings.append({
            "code": "CONSTANT_POLYNOMIAL",
            "message": "Characteristic polynomial is constant (degree 0); system has no poles.",
        })
    else:
        row0 = [_EpsRat([c]) for c in char_coeffs[0::2]]
        row1 = [_EpsRat([c]) for c in char_coeffs[1::2]]
        row0 += [_EpsRat([0.0])] * (cols - len(row0))
        row1 += [_EpsRat([0.0])] * (cols - len(row1))

        rows = [row0, row1]
        row_eps_flags = [False, False]
        row_notes = [None, None]

        def _handle_row_of_zeros(target_idx: int) -> None:
            power_above = degree - (target_idx - 1)
            prev_row = rows[target_idx - 1]
            # Build auxiliary polynomial coefficients in descending powers from s^(power_above) down to 0
            aux_coeffs = [0.0] * (power_above + 1)
            deriv_row: List[_EpsRat] = []
            for j, entry in enumerate(prev_row):
                pwr = power_above - 2 * j
                if pwr < 0:
                    continue
                val = entry.eval(1e-6)
                aux_coeffs[power_above - pwr] = val if val is not None else 0.0
                if pwr > 0:
                    deriv_row.append(entry * _EpsRat([float(pwr)]))
            deriv_row += [_EpsRat([0.0])] * (cols - len(deriv_row))
            rows[target_idx] = deriv_row

            aux_text, aux_latex = _format_polynomial(aux_coeffs, var="s")
            power_label = f"s^{power_above}"
            auxiliary_polynomials.append({
                "row_label": power_label,
                "coefficients": [float(x) for x in aux_coeffs],
                "text": aux_text,
                "latex": aux_latex,
            })

            if "row_of_zeros" not in special_cases_set:
                special_cases_set.append("row_of_zeros")

            target_power = degree - target_idx
            note = f"row_of_zeros (from dA/ds of {power_label})"
            row_notes[target_idx] = f"{row_notes[target_idx]}; {note}" if row_notes[target_idx] else note

            warnings.append({
                "code": "ROUTH_ROW_OF_ZEROS",
                "message": (
                    f"Special Case 2 (row of zeros) occurred at s^{target_power}; "
                    f"replaced using derivative of auxiliary polynomial {aux_text}."
                ),
            })

        def _handle_zero_first_col(target_idx: int) -> None:
            rows[target_idx][0] = _EpsRat([0.0, 1.0])  # ε
            row_eps_flags[target_idx] = True
            if "zero_in_first_column" not in special_cases_set:
                special_cases_set.append("zero_in_first_column")

            target_power = degree - target_idx
            note = "zero_in_first_column (ε)"
            row_notes[target_idx] = f"{row_notes[target_idx]}; {note}" if row_notes[target_idx] else note

            warnings.append({
                "code": "ROUTH_ZERO_IN_FIRST_COLUMN",
                "message": (
                    f"Special Case 1 (zero in first column) occurred at s^{target_power}; "
                    f"substituted ε -> 0+ to determine exact sign changes."
                ),
            })

        # Check row 1 (s^(n-1)) before main loop
        if all(x.is_zero() for x in rows[1]):
            _handle_row_of_zeros(1)
        if rows[1][0].is_zero():
            _handle_zero_first_col(1)

        for k in range(2, degree + 1):
            prev2 = rows[k - 2]
            prev1 = rows[k - 1]
            pivot = prev1[0]

            new_row: List[_EpsRat] = []
            for j in range(cols - 1):
                val = (pivot * prev2[j + 1] - prev2[0] * prev1[j + 1]) / pivot
                new_row.append(val)
            new_row.append(_EpsRat([0.0]))

            rows.append(new_row)
            row_eps_flags.append(False)
            row_notes.append(None)

            if all(x.is_zero() for x in rows[k]):
                _handle_row_of_zeros(k)
            if k < degree and rows[k][0].is_zero():
                _handle_zero_first_col(k)
            elif k == degree and rows[k][0].is_zero():
                # Fallback if auxiliary derivative was somehow zero at s^0
                _handle_zero_first_col(k)

    # First column signs and sign changes
    signs = [r[0].sign_eps_plus() for r in rows]
    sign_changes = sum(1 for i in range(len(signs) - 1) if signs[i] != 0 and signs[i + 1] != 0 and signs[i] != signs[i + 1])
    rhp_root_count = int(sign_changes)

    first_column_vals: List[Optional[float]] = []
    for idx, r in enumerate(rows):
        if row_eps_flags[idx]:
            first_column_vals.append(1e-6)
        else:
            first_column_vals.append(r[0].eval(1e-6))

    # Determine jw-axis roots & repeated boundary poles when row_of_zeros or s=0 occurred
    if "row_of_zeros" in special_cases_set or (degree > 0 and abs(char_coeffs[-1]) < 1e-12):
        jw_root_count, has_repeated_jw = _analyze_jw_roots(char_coeffs)
    else:
        jw_root_count, has_repeated_jw = 0, False

    lhp_root_count = max(0, degree - rhp_root_count - jw_root_count)

    if rhp_root_count > 0 or has_repeated_jw:
        stability_status = "unstable"
        is_stable = False
    elif jw_root_count > 0:
        stability_status = "marginally_stable"
        is_stable = False
    else:
        stability_status = "stable"
        is_stable = True

    if has_repeated_jw:
        warnings.append({
            "code": "REPEATED_BOUNDARY_POLE",
            "message": "Characteristic polynomial has repeated root(s) on the imaginary axis, making the system unstable.",
        })
    elif jw_root_count > 0 and rhp_root_count == 0:
        warnings.append({
            "code": "IMAGINARY_AXIS_POLE",
            "message": f"Characteristic polynomial has {jw_root_count} simple root(s) on the imaginary axis (marginally stable).",
        })

    if rhp_root_count > 0:
        warnings.append({
            "code": "RHP_ROOTS_DETECTED",
            "message": f"Detected {rhp_root_count} first-column sign change(s), indicating {rhp_root_count} root(s) in the right-half plane.",
        })

    # Format Routh Array table
    table_columns = [{"key": "row_label", "label": "Power"}]
    for c_idx in range(cols):
        table_columns.append({"key": f"c{c_idx}", "label": f"Col {c_idx + 1}"})
    table_columns.append({"key": "special_case", "label": "Note"})

    table_rows: List[Dict[str, Any]] = []
    for r_idx, row in enumerate(rows):
        power = degree - r_idx
        row_dict: Dict[str, Any] = {"row_label": f"s^{power}"}
        # Determine how many meaningful columns exist for this power
        num_active_cols = (power // 2) + 1
        for c_idx in range(cols):
            if c_idx >= num_active_cols and row[c_idx].is_zero():
                row_dict[f"c{c_idx}"] = None
            elif c_idx == 0 and row_eps_flags[r_idx]:
                row_dict[f"c{c_idx}"] = "ε"
            else:
                row_dict[f"c{c_idx}"] = row[c_idx].eval(1e-6)
        row_dict["special_case"] = row_notes[r_idx]
        table_rows.append(row_dict)

    results = {
        "characteristic_target": characteristic_target,
        "characteristic_polynomial": {
            "coefficients": char_coeffs,
            "text": poly_text,
            "latex": poly_latex,
        },
        "stability_status": stability_status,
        "is_stable": is_stable,
        "sign_changes": sign_changes,
        "rhp_root_count": rhp_root_count,
        "lhp_root_count": lhp_root_count,
        "jw_root_count": jw_root_count,
        "special_cases": special_cases_set,
        "first_column": first_column_vals,
        "auxiliary_polynomials": auxiliary_polynomials,
    }

    table = {
        "id": "routh-array",
        "title": "Routh Array",
        "columns": table_columns,
        "rows": table_rows,
    }

    return {
        "results": results,
        "plots": [],
        "tables": [table],
        "warnings": warnings,
    }

