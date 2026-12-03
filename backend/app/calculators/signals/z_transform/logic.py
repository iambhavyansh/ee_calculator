import cmath
from fractions import Fraction
import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from scipy import signal
import sympy as sp

from backend.app.core.errors import CalculatorException
from backend.app.core.expressions import (
    ExpressionValidationError,
    parse_discrete_expression,
    parse_transform_expression,
)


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


def _complex_list(roots_arr: np.ndarray) -> List[Dict[str, float]]:
    items = []
    for r in roots_arr:
        re = 0.0 if abs(float(np.real(r))) < 1e-12 else float(np.real(r))
        im = 0.0 if abs(float(np.imag(r))) < 1e-12 else float(np.imag(r))
        items.append({"re": re, "im": im})
    items.sort(key=lambda c: (round(c["re"], 9), round(c["im"], 9)))
    return items


def _exact_poly_roots(poly: sp.Poly, fallback_coeffs: List[Any]) -> np.ndarray:
    if poly.degree() <= 0:
        return np.array([], dtype=complex)
    if poly.degree() <= 6:
        try:
            root_mult = sp.roots(poly, multiple=False)
            if sum(root_mult.values()) == poly.degree():
                out: List[complex] = []
                for root, mult in root_mult.items():
                    val = complex(root.evalf())
                    out.extend([val] * int(mult))
                return np.asarray(out, dtype=complex)
        except Exception:
            pass
    return np.roots(fallback_coeffs)


def _num_to_sym(val: float) -> sp.Expr:
    if abs(val - round(val)) < 1e-12:
        return sp.Integer(int(round(val)))
    frac = Fraction(val).limit_denominator(1000)
    if abs(float(frac) - val) < 1e-12:
        return sp.Rational(frac.numerator, frac.denominator)
    return sp.Float(val, 10)


def _sum_geometric_power_term(
    power_k: int, base: sp.Expr, start_n: int, z_sym: sp.Symbol
) -> sp.Expr:
    """
    Exact unilateral Z-transform of n^k * base^n * u[n - start_n] (start_n >= 0):
      base^n0 * z^-n0 * sum_{m=0}^inf (m + n0)^k * (base / z)^m
    where sum_{m=0}^inf m^j w^m = (w d/dw)^j (1 / (1 - w)).
    """
    w = sp.Symbol("_w_z")
    base_powers = [1 / (1 - w)]
    for _ in range(power_k):
        base_powers.append(sp.simplify(w * sp.diff(base_powers[-1], w)))

    # Expand (m + start_n)^k = sum_{j=0}^k C(k, j) start_n^(k-j) * m^j
    w_sum = sp.Integer(0)
    for j in range(power_k + 1):
        coeff = sp.binomial(power_k, j) * (sp.Integer(start_n) ** (power_k - j))
        w_sum += coeff * base_powers[j]

    ratio = base / z_sym
    result = ((ratio ** start_n) * w_sum.subs(w, ratio))
    return sp.simplify(result)


def _symbolic_forward_z(expr_n: sp.Expr, n_sym: sp.Symbol, z_sym: sp.Symbol) -> Optional[sp.Expr]:
    """
    Symbolically computes unilateral Z-transform sum_{n=0}^inf x[n] z^-n for standard
    combinations of impulses, steps, ramps, exponentials, and sinusoids.
    """
    try:
        # Handle KroneckerDelta(n - n0, 0) / delta(n - n0) and Heaviside/step terms cleanly
        expanded = sp.expand(expr_n.rewrite(sp.exp))
        terms = expanded.as_ordered_terms() if isinstance(expanded, sp.Add) else [expanded]

        total = sp.Integer(0)
        for term in terms:
            if not term.has(n_sym):
                # Constant c * u[n]
                total += term * z_sym / (z_sym - 1)
                continue

            # Check KroneckerDelta
            if term.has(sp.KroneckerDelta):
                deltas = list(term.atoms(sp.KroneckerDelta))
                if len(deltas) != 1:
                    return None
                kd = deltas[0]
                sols = sp.solve(kd.args[0] - kd.args[1], n_sym)
                if len(sols) != 1 or not sols[0].is_number:
                    return None
                n0_num = _sanitize_float(complex(sols[0].evalf()).real)
                if n0_num is None or abs(n0_num - round(n0_num)) > 1e-9:
                    return None
                n0_int = int(round(n0_num))
                if n0_int < 0:
                    continue
                coeff = term.subs({kd: 1, n_sym: n0_int})
                if coeff.has(n_sym):
                    return None
                total += coeff * (z_sym ** (-n0_int))
                continue

            # Check Heaviside causal cutoff u[n - n0]
            start_n = 0
            clean_term = term
            if term.has(sp.Heaviside):
                heavs = list(term.atoms(sp.Heaviside))
                for hv in heavs:
                    sols = sp.solve(hv.args[0], n_sym)
                    if len(sols) != 1 or not sols[0].is_number:
                        return None
                    slope = sp.diff(hv.args[0], n_sym)
                    if not slope.is_number or float(slope.evalf()) <= 0:
                        return None
                    n0_val = float(complex(sols[0].evalf()).real)
                    start_n = max(start_n, max(0, int(math.ceil(n0_val - 1e-9))))
                    clean_term = clean_term.subs(hv, 1)

            # Combine exponentials & powers into coeff * n^k * b^n
            combined = sp.powsimp(clean_term, force=True)
            factors = combined.as_ordered_factors() if isinstance(combined, sp.Mul) else [combined]
            const_coeff = sp.Integer(1)
            power_k = 0
            geom_base = sp.Integer(1)

            for fac in factors:
                if not fac.has(n_sym):
                    const_coeff *= fac
                elif fac == n_sym:
                    power_k += 1
                elif isinstance(fac, sp.Pow) and fac.base == n_sym and fac.exp.is_Integer and int(fac.exp) >= 0:
                    power_k += int(fac.exp)
                elif isinstance(fac, sp.Pow) and not fac.base.has(n_sym) and fac.exp.is_polynomial(n_sym):
                    ep = sp.Poly(fac.exp, n_sym)
                    if ep.degree() != 1:
                        return None
                    a_c = ep.LC()
                    b_c = ep.eval(0)
                    const_coeff *= fac.base ** b_c
                    geom_base *= fac.base ** a_c
                elif isinstance(fac, sp.exp) and fac.args[0].is_polynomial(n_sym):
                    ep = sp.Poly(fac.args[0], n_sym)
                    if ep.degree() != 1:
                        return None
                    a_c = ep.LC()
                    b_c = ep.eval(0)
                    const_coeff *= sp.exp(b_c)
                    geom_base *= sp.exp(a_c)
                else:
                    return None

            total += const_coeff * _sum_geometric_power_term(power_k, geom_base, start_n, z_sym)

        real_rewritten = sp.expand(total.rewrite(sp.cos))
        # Simplify rational numerator/denominator cleanly without algebraic radical explosion
        num_r, den_r = sp.fraction(sp.together(real_rewritten))
        num_r = sp.expand(num_r)
        den_r = sp.expand(den_r)
        # Drop 1e-15*I artifacts if float trig introduced tiny imaginary noise
        num_r = num_r.replace(
            lambda a: isinstance(a, sp.Mul) and a.has(sp.I) and abs(complex(a.subs(z_sym, 1).evalf()).imag) < 1e-12,
            lambda a: sp.Integer(0),
        )
        den_r = den_r.replace(
            lambda a: isinstance(a, sp.Mul) and a.has(sp.I) and abs(complex(a.subs(z_sym, 1).evalf()).imag) < 1e-12,
            lambda a: sp.Integer(0),
        )
        return sp.cancel(num_r / den_r)
    except Exception:
        return None


def _partial_fractions_x_over_z(
    together_z: sp.Expr, z_sym: sp.Symbol, den_deg: int
) -> Optional[sp.Expr]:
    """Computes partial fractions of X(z)/z safely (avoiding float algebraic hangs)."""
    x_over_z = sp.together(together_z / z_sym)
    floats = list(x_over_z.atoms(sp.Float))
    safe_expr = x_over_z
    if floats:
        subs_map = {}
        for fl in floats:
            val = float(fl)
            frac = Fraction(val).limit_denominator(1000)
            if abs(float(frac) - val) < 1e-11:
                subs_map[fl] = sp.Rational(frac.numerator, frac.denominator)
        if len(subs_map) == len(floats):
            safe_expr = x_over_z.subs(subs_map)

    pf_base = sp.apart(safe_expr, z_sym)
    if not isinstance(pf_base, sp.Add) and den_deg <= 4 and not safe_expr.atoms(sp.Float):
        pf_complex = sp.apart(safe_expr, z_sym, full=True).doit()
        if isinstance(pf_complex, sp.Add) and not pf_complex.has(sp.RootSum):
            return pf_complex
    return pf_base


def _analyze_rational_z(
    expr_z: Optional[sp.Expr], z_sym: sp.Symbol
) -> Tuple[
    Optional[str],
    List[Dict[str, float]],
    List[Dict[str, float]],
    Optional[bool],
    Optional[float],
    Optional[float],
    Optional[Dict[str, Any]],
    Optional[List[complex]],
    Optional[List[complex]],
]:
    """Analyzes rational X(z): poles, zeros, stability, partial fractions in z^-1, IVT, FVT, ROC."""
    if expr_z is None:
        return None, [], [], None, None, None, None, None, None

    together_z = sp.together(expr_z)
    num_expr, den_expr = sp.fraction(together_z)
    if not num_expr.is_polynomial(z_sym) or not den_expr.is_polynomial(z_sym):
        return None, [], [], None, None, None, None, None, None

    num_poly = sp.Poly(num_expr, z_sym)
    den_poly = sp.Poly(den_expr, z_sym)
    num_coeffs = [complex(c.evalf()) for c in num_poly.all_coeffs()]
    den_coeffs = [complex(c.evalf()) for c in den_poly.all_coeffs()]
    if not den_coeffs or all(abs(c) < 1e-15 for c in den_coeffs):
        return None, [], [], None, None, None, None, None, None

    if all(abs(c.imag) < 1e-12 for c in num_coeffs):
        num_coeffs = [c.real for c in num_coeffs]
    if all(abs(c.imag) < 1e-12 for c in den_coeffs):
        den_coeffs = [c.real for c in den_coeffs]

    zeros_arr = _exact_poly_roots(num_poly, num_coeffs) if len(num_coeffs) > 1 else np.array([], dtype=complex)
    poles_arr = _exact_poly_roots(den_poly, den_coeffs) if len(den_coeffs) > 1 else np.array([], dtype=complex)
    poles = _complex_list(poles_arr)
    zeros = _complex_list(zeros_arr)

    nonzero_poles = [abs(p) for p in poles_arr if abs(p) > 1e-12]
    all_poles_zero = len(poles_arr) > 0 and len(nonzero_poles) == 0

    if len(poles_arr) == 0:
        roc = {"condition": "All z (entire z-plane)", "latex": r"\text{All } z \in \mathbb{C}", "radius_min": 0.0}
        is_stable: Optional[bool] = True
    elif all_poles_zero:
        roc = {"condition": "|z| > 0", "latex": r"|z| > 0", "radius_min": 0.0}
        is_stable = True
    else:
        r_max = _sanitize_float(max(abs(p) for p in poles_arr))
        if r_max is not None:
            r_str = _fmt_num(r_max)
            roc = {"condition": f"|z| > {r_str}", "latex": rf"|z| > {r_str}", "radius_min": r_max}
            is_stable = bool(r_max < 1.0 - 1e-9)
        else:
            roc = None
            is_stable = None

    # Partial fractions of X(z)/z -> DSP form sum A_k * z / (z - p_k)
    pf_latex: Optional[str] = None
    try:
        pf_base = _partial_fractions_x_over_z(together_z, z_sym, den_poly.degree())
        if isinstance(pf_base, sp.Add):
            pf_z = sp.Add(*[sp.simplify(term * z_sym) for term in pf_base.as_ordered_terms()])
            pf_latex = sp.latex(pf_z)
    except Exception:
        pf_latex = None

    # Initial Value Theorem: x[0] = lim_{z -> oo} X(z) when causal (deg_num <= deg_den)
    deg_num = num_poly.degree()
    deg_den = den_poly.degree()
    initial_val: Optional[float] = None
    if deg_num < deg_den:
        initial_val = 0.0
    elif deg_num == deg_den and abs(den_coeffs[0]) > 1e-15:
        ratio = num_coeffs[0] / den_coeffs[0]
        if isinstance(ratio, complex):
            if abs(ratio.imag) < 1e-9:
                initial_val = _sanitize_float(ratio.real)
        else:
            initial_val = _sanitize_float(ratio)

    # Final Value Theorem: all poles of (1 - z^-1)*X(z) must have |p| < 1
    final_val: Optional[float] = None
    try:
        z_minus_1 = sp.cancel(((z_sym - 1) / z_sym) * together_z)
        _, f_den = sp.fraction(sp.together(z_minus_1))
        if f_den.is_polynomial(z_sym):
            f_den_poly = sp.Poly(f_den, z_sym)
            f_den_c = [complex(c.evalf()) for c in f_den_poly.all_coeffs()]
            if all(abs(c.imag) < 1e-12 for c in f_den_c):
                f_den_c = [c.real for c in f_den_c]
            f_poles = _exact_poly_roots(f_den_poly, f_den_c) if len(f_den_c) > 1 else np.array([], dtype=complex)
            if len(f_poles) == 0 or np.all(np.abs(f_poles) < 1.0 - 1e-7):
                lim_v = complex(sp.limit(z_minus_1, z_sym, 1).evalf())
                if abs(lim_v.imag) < 1e-9:
                    final_val = _sanitize_float(lim_v.real)
    except Exception:
        final_val = None

    return pf_latex, poles, zeros, is_stable, initial_val, final_val, roc, num_coeffs, den_coeffs


def _inverse_sequence_numerical(
    num_coeffs: List[complex], den_coeffs: List[complex], n_end: int
) -> Tuple[Optional[np.ndarray], bool]:
    """Computes exact causal impulse sequence x[0..n_end] from N(z)/D(z)."""
    if len(num_coeffs) > len(den_coeffs):
        # Improper in z -> non-causal positive powers of z
        return None, True
    order = max(len(num_coeffs), len(den_coeffs))
    b = np.zeros(order, dtype=complex)
    a = np.zeros(order, dtype=complex)
    b[order - len(num_coeffs) :] = num_coeffs
    a[order - len(den_coeffs) :] = den_coeffs
    if abs(a[0]) < 1e-15:
        return None, True

    imp = np.zeros(n_end + 1, dtype=complex)
    imp[0] = 1.0
    y = signal.lfilter(b, a, imp)
    if np.max(np.abs(np.imag(y))) > 1e-7:
        return None, False
    vals = np.real(y).astype(float)
    if not np.all(np.isfinite(vals)):
        return None, False
    return vals, False


def _symbolic_inverse_z(expr_z: sp.Expr, z_sym: sp.Symbol, n_sym: sp.Symbol) -> Optional[sp.Expr]:
    """Computes closed-form causal discrete sequence x[n] from rational X(z)."""
    try:
        together_z = sp.together(expr_z)
        _, den_raw = sp.fraction(together_z)
        den_deg = sp.Poly(den_raw, z_sym).degree() if den_raw.is_polynomial(z_sym) else 10
        pf_expr = _partial_fractions_x_over_z(together_z, z_sym, den_deg)
        if pf_expr is None:
            return None
        terms = pf_expr.as_ordered_terms() if isinstance(pf_expr, sp.Add) else [pf_expr]

        u_n = sp.Function("u")(n_sym)
        x_terms: List[sp.Expr] = []
        handled = []
        idx = 0
        while idx < len(terms):
            t_item = terms[idx]
            idx += 1
            num, den = sp.fraction(sp.together(t_item))
            if not den.is_polynomial(z_sym) or not num.is_polynomial(z_sym):
                return None
            den_p = sp.Poly(den, z_sym)
            num_p = sp.Poly(num, z_sym)

            if den_p.degree() == 0:
                # Polynomial in z after dividing by z -> noncausal z^(k+1) or delta[n] for constant?
                # Wait: term * z = const -> c * z^(m) -> noncausal unless m <= 0
                if num_p.degree() > 0:
                    return None
                c_val = num / den
                x_terms.append(c_val * sp.Function("delta")(n_sym))
                continue

            if num_p.degree() >= den_p.degree():
                return None

            roots_dict = sp.roots(den_p, z_sym)
            if len(roots_dict) != 1:
                return None
            pole, mult = next(iter(roots_dict.items()))
            lc = den_p.LC()
            coeff = sp.simplify(num / lc)
            if coeff.has(z_sym):
                return None

            if abs(complex(pole.evalf())) < 1e-12:
                # coeff / z^mult in X(z)/z -> coeff * z^{-(mult - 1)} in X(z) -> coeff * delta(n - (mult - 1))
                shift = mult - 1
                arg = n_sym if shift == 0 else n_sym - shift
                x_terms.append(coeff * sp.Function("delta")(arg))
            elif mult == 1:
                handled.append((coeff, pole))
            else:
                # coeff * z / (z - p)^mult -> coeff * C(n, mult-1) * p^(n - mult + 1) * u(n)
                m_1 = mult - 1
                x_terms.append(
                    coeff * sp.binomial(n_sym, m_1) * (pole ** (n_sym - m_1)) * sp.Function("u")(n_sym - m_1)
                )

        # Pair complex conjugate simple poles into clean real cosine expressions
        used = [False] * len(handled)
        for i in range(len(handled)):
            if used[i]:
                continue
            ci, pi = handled[i]
            pi_c = complex(pi.evalf())
            ci_c = complex(ci.evalf())
            if abs(pi_c.imag) > 1e-9:
                pair_j = None
                for j in range(i + 1, len(handled)):
                    if used[j]:
                        continue
                    cj, pj = handled[j]
                    pj_c = complex(pj.evalf())
                    cj_c = complex(cj.evalf())
                    if abs(pj_c - pi_c.conjugate()) < 1e-7 and abs(cj_c - ci_c.conjugate()) < 1e-7:
                        pair_j = j
                        break
                if pair_j is not None:
                    used[i] = used[pair_j] = True
                    r_p, theta_p = cmath.polar(pi_c)
                    r_a, phi_a = cmath.polar(ci_c)
                    if theta_p < 0:
                        theta_p = -theta_p
                        phi_a = -phi_a
                    amp_expr = _num_to_sym(2.0 * r_a)
                    base_expr = _num_to_sym(r_p)
                    w_expr = _num_to_sym(theta_p)
                    phase_expr = _num_to_sym(phi_a)
                    arg = w_expr * n_sym + phase_expr if abs(phi_a) > 1e-9 else w_expr * n_sym
                    x_terms.append(amp_expr * (base_expr ** n_sym) * sp.cos(arg) * u_n)
                    continue
            used[i] = True
            x_terms.append(ci * (pi ** n_sym) * u_n)

        return sp.Add(*x_terms) if x_terms else sp.Integer(0)
    except Exception:
        return None


def _build_forward_preset(spec: Dict[str, Any], n_sym: sp.Symbol) -> Tuple[sp.Expr, np.ndarray, int]:
    preset = spec["preset"]
    amp = float(spec.get("amplitude", 1.0))
    base = float(spec.get("base", 0.5))
    omega = float(spec.get("omega", math.pi / 3.0))
    shift = int(spec.get("shift", 0))

    amp_s = _num_to_sym(amp)
    a_s = _num_to_sym(base)
    w_s = _num_to_sym(omega)
    hv = sp.Heaviside(n_sym - shift) if shift > 0 else sp.Heaviside(n_sym)

    if preset == "impulse":
        expr = amp_s * sp.KroneckerDelta(n_sym, shift)
    elif preset == "step":
        expr = amp_s * sp.Heaviside(n_sym)
    elif preset == "shifted_step":
        expr = amp_s * hv
    elif preset == "ramp":
        expr = amp_s * (n_sym - shift) * hv
    elif preset == "exponential":
        expr = amp_s * (a_s ** (n_sym - shift if False else n_sym)) * hv if shift == 0 else amp_s * (a_s ** (n_sym - shift)) * hv
    elif preset == "damped_sine":
        expr = amp_s * (a_s ** n_sym) * sp.sin(w_s * n_sym) * sp.Heaviside(n_sym)
    elif preset == "damped_cosine":
        expr = amp_s * (a_s ** n_sym) * sp.cos(w_s * n_sym) * sp.Heaviside(n_sym)
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported Z-transform preset '{preset}'.",
            status_code=422,
        )
    return expr, np.array([]), shift


def compute_z_transform(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Worker entry point for signals.z-transform (forward and inverse)."""
    operation = payload["operation"]
    n_end = int(payload.get("n_end", 20))
    inp = payload["input"]

    n_sym = sp.Symbol("n", integer=True, nonnegative=True)
    z_sym = sp.Symbol("z")
    warnings: List[Dict[str, str]] = []

    n_grid = np.arange(0, n_end + 1, dtype=int)
    seq_vals: Optional[np.ndarray] = None

    if operation == "forward":
        if inp["kind"] == "sequence":
            vals = [float(v) for v in inp["values"]]
            start_idx = int(inp.get("start_index", 0))
            if start_idx < 0:
                warnings.append(
                    {
                        "code": "UNILATERAL_NEGATIVE_INDICES_IGNORED",
                        "message": "Negative sample indices (n < 0) are truncated by the unilateral Z-transform.",
                    }
                )
            pairs = [(start_idx + i, v) for i, v in enumerate(vals) if start_idx + i >= 0]
            out_expr = sp.Add(*[_num_to_sym(v) * (z_sym ** (-idx)) for idx, v in pairs]) if pairs else sp.Integer(0)
            in_text = f"{vals} (n0={start_idx})"
            in_latex = rf"\left[{', '.join(_fmt_num(v) for v in vals[:8])}{r', \dots' if len(vals) > 8 else ''}\right],\; n_0={start_idx}"

            seq_vals = np.zeros(len(n_grid), dtype=float)
            for idx, v in pairs:
                if 0 <= idx <= n_end:
                    seq_vals[idx] = v
        else:
            if inp["kind"] == "preset":
                expr_n, _, _ = _build_forward_preset(inp, n_sym)
                in_text = str(expr_n.replace(sp.Heaviside, sp.Function("u")).replace(sp.KroneckerDelta, lambda a, b: sp.Function("delta")(a - b)))
                in_latex = sp.latex(expr_n.replace(sp.Heaviside, sp.Function("u")).replace(sp.KroneckerDelta, lambda a, b: sp.Function("delta")(a - b)))
            else:
                parsed = parse_discrete_expression(str(inp["expression"]).strip(), allow_k=False)
                expr_n = (
                    parsed.sympy_expr.subs(sp.Symbol("n", real=True), n_sym)
                    .replace(sp.Function("u"), sp.Heaviside)
                    .replace(sp.Function("step"), sp.Heaviside)
                    .replace(sp.Function("impulse"), lambda arg: sp.KroneckerDelta(arg, 0))
                    .replace(sp.Function("delta"), lambda arg: sp.KroneckerDelta(arg, 0))
                    .replace(sp.Function("ramp"), lambda arg: arg * sp.Heaviside(arg))
                )
                in_text = parsed.text
                in_latex = sp.latex(expr_n.replace(sp.Heaviside, sp.Function("u")).replace(sp.KroneckerDelta, lambda a, b: sp.Function("delta")(a - b)))

            out_expr = _symbolic_forward_z(expr_n, n_sym, z_sym)
            if out_expr is None:
                warnings.append(
                    {
                        "code": "TRANSFORM_UNEVALUATED",
                        "message": "Could not obtain a closed-form symbolic Z-transform for this expression.",
                    }
                )

            # Evaluate numerical samples n = 0..n_end
            def _kd(a: Any, b: Any = 0) -> np.ndarray:
                diff = np.broadcast_to(np.asarray(a, dtype=float) - np.asarray(b, dtype=float), n_grid.shape)
                return np.where(np.abs(diff) < 1e-9, 1.0, 0.0)

            def _hv(x: Any, *_: Any) -> np.ndarray:
                arr = np.broadcast_to(np.asarray(x, dtype=float), n_grid.shape)
                return np.where(arr >= -1e-9, 1.0, 0.0)

            try:
                fn = sp.lambdify(
                    [n_sym],
                    expr_n,
                    modules=[{"Heaviside": _hv, "KroneckerDelta": _kd, "Abs": np.abs}, "numpy"],
                )
                raw = fn(n_grid.astype(float))
                arr = np.broadcast_to(np.asarray(raw, dtype=float), n_grid.shape)
                if np.all(np.isfinite(arr)):
                    seq_vals = arr.copy()
            except Exception:
                seq_vals = None

        output_sym = {"text": str(out_expr), "latex": sp.latex(out_expr)} if out_expr is not None else None
        pf_latex, poles, zeros, is_stable, initial_val, final_val, roc, _, _ = _analyze_rational_z(out_expr, z_sym)

    elif operation == "inverse":
        if inp["kind"] == "rational":
            num_c = [float(v) for v in inp["numerator"]]
            den_c = [float(v) for v in inp["denominator"]]
            conv = inp.get("convention", "z_inv")
            if conv == "z_inv":
                order = max(len(num_c), len(den_c)) - 1
                num_expr = sp.Add(*[_num_to_sym(c) * (z_sym ** (order - i)) for i, c in enumerate(num_c) if abs(c) > 1e-15]) or sp.Integer(0)
                den_expr = sp.Add(*[_num_to_sym(c) * (z_sym ** (order - i)) for i, c in enumerate(den_c) if abs(c) > 1e-15])
                expr_z = sp.together(num_expr / den_expr)
            else:
                deg_n = len(num_c) - 1
                deg_d = len(den_c) - 1
                num_expr = sp.Add(*[_num_to_sym(c) * (z_sym ** (deg_n - i)) for i, c in enumerate(num_c) if abs(c) > 1e-15]) or sp.Integer(0)
                den_expr = sp.Add(*[_num_to_sym(c) * (z_sym ** (deg_d - i)) for i, c in enumerate(den_c) if abs(c) > 1e-15])
                expr_z = sp.together(num_expr / den_expr)
            in_text = str(expr_z)
            in_latex = sp.latex(expr_z)
        else:
            parsed_z = parse_transform_expression(str(inp["expression"]).strip(), var_name="z")
            expr_z = parsed_z.sympy_expr
            in_text = parsed_z.text
            in_latex = parsed_z.latex

        pf_latex, poles, zeros, is_stable, initial_val, final_val, roc, num_coeffs, den_coeffs = _analyze_rational_z(expr_z, z_sym)
        if num_coeffs is not None and den_coeffs is not None:
            seq_vals, is_improper = _inverse_sequence_numerical(num_coeffs, den_coeffs, n_end)
            if is_improper:
                warnings.append(
                    {
                        "code": "IMPROPER_NONCAUSAL_WARNING",
                        "message": "X(z) has numerator degree exceeding denominator degree in z (non-causal advances); causal sequence cannot be plotted.",
                    }
                )

        out_n = _symbolic_inverse_z(expr_z, z_sym, n_sym)
        if out_n is None:
            warnings.append(
                {
                    "code": "TRANSFORM_UNEVALUATED",
                    "message": "Could not obtain a simplified closed-form symbolic inverse x[n]; numerical sequence values remain available when causal.",
                }
            )
            output_sym = None
        else:
            output_sym = {"text": str(out_n), "latex": sp.latex(out_n)}
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported Z-transform operation '{operation}'.",
            status_code=422,
        )

    plots: List[Dict[str, Any]] = []
    if seq_vals is not None:
        plots.append(
            {
                "id": "z-sequence",
                "type": "z_sequence",
                "title": "Discrete-Time Signal x[n] (Causal n ≥ 0)",
                "data": {
                    "n": [int(v) for v in n_grid],
                    "values": [0.0 if _sanitize_float(v) is None else _sanitize_float(v) for v in seq_vals],
                },
            }
        )

    plots.append(
        {
            "id": "z-pole-zero",
            "type": "z_pole_zero",
            "title": "z-Plane Pole-Zero & Unit Circle Diagram",
            "data": {
                "poles": poles,
                "zeros": zeros,
                "roc_radius": roc["radius_min"] if roc else None,
            },
        }
    )

    tables: List[Dict[str, Any]] = []
    if seq_vals is not None:
        tables.append(
            {
                "id": "z-samples",
                "title": "Causal Sequence Samples x[n]",
                "columns": [
                    {"key": "n", "label": "n"},
                    {"key": "x", "label": "x[n]"},
                ],
                "rows": [
                    {"n": int(n_val), "x": _sanitize_float(x_val)}
                    for n_val, x_val in list(zip(n_grid, seq_vals))[:100]
                ],
            }
        )
    if poles or zeros:
        tables.append(
            {
                "id": "z-poles-zeros",
                "title": "z-Plane Poles & Zeros",
                "columns": [
                    {"key": "kind", "label": "Type"},
                    {"key": "re", "label": "Real"},
                    {"key": "im", "label": "Imag"},
                    {"key": "magnitude", "label": "|z|"},
                    {"key": "angle_deg", "label": "Angle (deg)"},
                ],
                "rows": [
                    {
                        "kind": "Pole",
                        "re": p["re"],
                        "im": p["im"],
                        "magnitude": _sanitize_float(math.hypot(p["re"], p["im"])),
                        "angle_deg": _sanitize_float(math.degrees(math.atan2(p["im"], p["re"]))),
                    }
                    for p in poles
                ]
                + [
                    {
                        "kind": "Zero",
                        "re": z_p["re"],
                        "im": z_p["im"],
                        "magnitude": _sanitize_float(math.hypot(z_p["re"], z_p["im"])),
                        "angle_deg": _sanitize_float(math.degrees(math.atan2(z_p["im"], z_p["re"]))),
                    }
                    for z_p in zeros
                ],
            }
        )

    results = {
        "operation": operation,
        "input_expression": {"text": in_text, "latex": in_latex},
        "output_expression": output_sym,
        "partial_fraction_latex": pf_latex,
        "roc": roc,
        "poles": poles,
        "zeros": zeros,
        "is_bibo_stable": is_stable,
        "initial_value": initial_val,
        "final_value": final_val,
    }

    return {
        "results": results,
        "plots": plots,
        "tables": tables,
        "warnings": warnings,
    }
