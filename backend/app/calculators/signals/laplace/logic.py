import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import sympy as sp
from sympy.integrals.transforms import inverse_laplace_transform, laplace_transform

from backend.app.core.errors import CalculatorException
from backend.app.core.expressions import (
    ExpressionValidationError,
    parse_time_expression,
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
    for z in roots_arr:
        re = 0.0 if abs(float(np.real(z))) < 1e-12 else float(np.real(z))
        im = 0.0 if abs(float(np.imag(z))) < 1e-12 else float(np.imag(z))
        items.append({"re": re, "im": im})
    items.sort(key=lambda c: (round(c["re"], 9), round(c["im"], 9)))
    return items


def _exact_poly_roots(poly: sp.Poly, fallback_coeffs: List[Any]) -> np.ndarray:
    """Computes exact polynomial roots via SymPy when degree <= 6, avoiding repeated-root jitter."""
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


def _poly_expr_from_coeffs(coeffs: List[float], s_sym: sp.Symbol) -> sp.Expr:
    degree = len(coeffs) - 1
    expr = sp.Integer(0)
    for idx, c in enumerate(coeffs):
        if abs(c) < 1e-15:
            continue
        c_sym = sp.Integer(int(round(c))) if abs(c - round(c)) < 1e-12 else sp.nsimplify(c, rational=False)
        power = degree - idx
        expr += c_sym * (s_sym ** power)
    return expr


def _build_forward_preset(spec: Dict[str, Any], t_sym: sp.Symbol) -> Tuple[sp.Expr, str, str, bool]:
    preset = spec["preset"]
    amp = float(spec.get("amplitude", 1.0))
    decay = float(spec.get("decay", 1.0))
    omega = float(spec.get("omega", 2.0))
    shift = float(spec.get("shift", 0.0))

    amp_sym = sp.Integer(int(round(amp))) if abs(amp - round(amp)) < 1e-12 else sp.Float(amp)
    a_sym = sp.Integer(int(round(decay))) if abs(decay - round(decay)) < 1e-12 else sp.Float(decay)
    w_sym = sp.Integer(int(round(omega))) if abs(omega - round(omega)) < 1e-12 else sp.Float(omega)
    sft_sym = sp.Integer(int(round(shift))) if abs(shift - round(shift)) < 1e-12 else sp.Float(shift)

    tau = t_sym - sft_sym
    if preset == "impulse":
        expr = amp_sym * sp.DiracDelta(tau)
        return expr, str(expr), sp.latex(expr), True
    if preset == "step":
        expr = amp_sym * sp.Heaviside(t_sym)
    elif preset == "shifted_step":
        expr = amp_sym * sp.Heaviside(tau)
    elif preset == "ramp":
        expr = amp_sym * sp.Max(0, tau) if False else amp_sym * tau * sp.Heaviside(tau)
    elif preset == "exp_decay":
        expr = amp_sym * sp.exp(-a_sym * tau) * sp.Heaviside(tau)
    elif preset == "damped_sine":
        expr = amp_sym * sp.exp(-a_sym * tau) * sp.sin(w_sym * tau) * sp.Heaviside(tau)
    elif preset == "damped_cosine":
        expr = amp_sym * sp.exp(-a_sym * tau) * sp.cos(w_sym * tau) * sp.Heaviside(tau)
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported Laplace preset '{preset}'.",
            status_code=422,
        )

    return expr, str(expr), sp.latex(expr), False


def _analyze_rational_s(
    x_s: sp.Expr, s_sym: sp.Symbol
) -> Tuple[Optional[str], List[Dict[str, float]], List[Dict[str, float]], Optional[float], Optional[float], Optional[Dict[str, Any]]]:
    """Extracts partial fractions, poles, zeros, initial/final values, and ROC when rational/exponential."""
    if x_s is None:
        return None, [], [], None, None, None

    # Factor out exponential delay factors exp(-tau*s) if any for pole/zero/ROC analysis
    rational_core = x_s
    has_delay = False
    if x_s.has(sp.exp):
        stripped = x_s.replace(lambda e: isinstance(e, sp.exp) and e.args[0].is_polynomial(s_sym), lambda e: sp.Integer(1))
        if not stripped.has(sp.exp):
            rational_core = stripped
            has_delay = True
        else:
            return None, [], [], None, None, None

    together_core = sp.together(rational_core)
    num_expr, den_expr = sp.fraction(together_core)
    if not num_expr.is_polynomial(s_sym) or not den_expr.is_polynomial(s_sym):
        return None, [], [], None, None, None

    num_poly = sp.Poly(num_expr, s_sym)
    den_poly = sp.Poly(den_expr, s_sym)
    num_coeffs = [complex(c.evalf()) for c in num_poly.all_coeffs()]
    den_coeffs = [complex(c.evalf()) for c in den_poly.all_coeffs()]

    if not den_coeffs or all(abs(c) < 1e-15 for c in den_coeffs):
        return None, [], [], None, None, None

    # Avoid imaginary artifact if all real
    if all(abs(c.imag) < 1e-12 for c in num_coeffs):
        num_coeffs = [c.real for c in num_coeffs]
    if all(abs(c.imag) < 1e-12 for c in den_coeffs):
        den_coeffs = [c.real for c in den_coeffs]

    zeros_arr = _exact_poly_roots(num_poly, num_coeffs) if len(num_coeffs) > 1 else np.array([], dtype=complex)
    poles_arr = _exact_poly_roots(den_poly, den_coeffs) if len(den_coeffs) > 1 else np.array([], dtype=complex)
    poles = _complex_list(poles_arr)
    zeros = _complex_list(zeros_arr)

    # Partial fractions (real-field first; split over C for complex conjugate poles;
    # omit when expression is already a single irreducible/repeated pole term)
    pf_latex: Optional[str] = None
    if not has_delay and den_poly.degree() >= 1:
        try:
            pf_expr = sp.apart(together_core, s_sym)
            if not isinstance(pf_expr, sp.Add) and den_poly.degree() <= 6:
                pf_complex = sp.apart(together_core, s_sym, full=True).doit()
                if isinstance(pf_complex, sp.Add) and not pf_complex.has(sp.RootSum):
                    pf_expr = pf_complex
            if isinstance(pf_expr, sp.Add):
                pf_latex = sp.latex(pf_expr)
        except Exception:
            pf_latex = None

    # ROC from poles
    roc: Optional[Dict[str, Any]]
    if len(poles_arr) == 0:
        roc = {"condition": "All s (entire s-plane)", "latex": r"\text{All } s \in \mathbb{C}", "sigma_min": None}
    else:
        sigma_max = _sanitize_float(float(np.max(np.real(poles_arr))))
        if sigma_max is not None:
            if abs(sigma_max) < 1e-12:
                sigma_max = 0.0
            s_str = _fmt_num(sigma_max)
            roc = {
                "condition": f"Re(s) > {s_str}",
                "latex": rf"\operatorname{{Re}}(s) > {s_str}",
                "sigma_min": sigma_max,
            }
        else:
            roc = None

    # Initial Value Theorem (when delay == 0 and strictly proper deg_num < deg_den)
    initial_val: Optional[float] = None
    deg_num = num_poly.degree()
    deg_den = den_poly.degree()
    if not has_delay:
        if deg_num < deg_den - 1:
            initial_val = 0.0
        elif deg_num == deg_den - 1 and abs(den_coeffs[0]) > 1e-15:
            ratio = num_coeffs[0] / den_coeffs[0]
            if isinstance(ratio, complex):
                if abs(ratio.imag) < 1e-9:
                    initial_val = _sanitize_float(ratio.real)
            else:
                initial_val = _sanitize_float(ratio)
    elif deg_num < deg_den:
        # Causal delayed strictly/semi proper has 0 initial value at t = 0+
        initial_val = 0.0

    # Final Value Theorem: s * X(s) poles must all have Re(p) < -1e-9
    final_val: Optional[float] = None
    try:
        s_x_s = sp.cancel(s_sym * x_s)
        _, s_den = sp.fraction(sp.together(s_x_s))
        if not s_den.has(sp.exp) and s_den.is_polynomial(s_sym):
            s_den_poly = sp.Poly(s_den, s_sym)
            s_den_coeffs = [complex(c.evalf()) for c in s_den_poly.all_coeffs()]
            if all(abs(c.imag) < 1e-12 for c in s_den_coeffs):
                s_den_coeffs = [c.real for c in s_den_coeffs]
            sx_poles = np.roots(s_den_coeffs) if len(s_den_coeffs) > 1 else np.array([], dtype=complex)
            if len(sx_poles) == 0 or np.all(np.real(sx_poles) < -1e-7):
                lim_val = complex(sp.limit(s_x_s, s_sym, 0).evalf())
                if abs(lim_val.imag) < 1e-9:
                    final_val = _sanitize_float(lim_val.real)
    except Exception:
        final_val = None

    return pf_latex, poles, zeros, initial_val, final_val, roc


def _evaluate_time_waveform(
    x_t_expr: sp.Expr,
    t_sym: sp.Symbol,
    t_start: float,
    t_end: float,
    num_points: int,
) -> Tuple[Optional[Dict[str, Any]], bool]:
    """Evaluates causal time-domain expression numerically for plotting."""
    has_impulse = bool(x_t_expr.has(sp.DiracDelta))
    t_grid = np.linspace(t_start, t_end, num_points)
    dt = max((t_end - t_start) / max(1, num_points - 1), 1e-6)

    def _heaviside(x: Any, *_: Any) -> np.ndarray:
        arr = np.broadcast_to(np.asarray(x, dtype=float), t_grid.shape)
        return np.where(arr >= -1e-12, 1.0, 0.0)

    def _delta(x: Any, *_: Any) -> np.ndarray:
        arr = np.broadcast_to(np.asarray(x, dtype=float), t_grid.shape)
        out = np.zeros_like(arr, dtype=float)
        idx_min = int(np.argmin(np.abs(arr)))
        if np.min(np.abs(arr)) <= dt * 0.5 + 1e-12:
            out[idx_min] = 1.0 / dt
        return out

    try:
        func = sp.lambdify(
            [t_sym],
            x_t_expr,
            modules=[
                {
                    "Heaviside": _heaviside,
                    "DiracDelta": _delta,
                    "sinc": np.sinc,
                    "sign": np.sign,
                    "Abs": np.abs,
                },
                "numpy",
            ],
        )
        with np.errstate(divide="ignore", invalid="ignore"):
            raw = func(t_grid)
        vals = np.broadcast_to(np.asarray(raw), t_grid.shape)
        if np.iscomplexobj(vals):
            if np.max(np.abs(np.imag(vals))) > 1e-7:
                return None, has_impulse
            vals = np.real(vals)
        vals = np.asarray(vals, dtype=float)
        # For unilateral Laplace plots with t < 0, enforce causal x(t) = 0 for t < 0 if Heaviside not explicit
        if not np.all(np.isfinite(vals)):
            return None, has_impulse
        return (
            {
                "id": "laplace-waveform",
                "type": "laplace_waveform",
                "title": "Time-Domain Signal x(t) (Causal t ≥ 0)",
                "data": {
                    "t": [float(v) for v in t_grid],
                    "values": [float(v) for v in vals],
                },
            },
            has_impulse,
        )
    except Exception:
        return None, has_impulse


def compute_laplace(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Worker entry point for signals.laplace (forward and inverse)."""
    operation = payload["operation"]
    t_start = float(payload.get("t_start", 0.0))
    t_end = float(payload.get("t_end", 6.0))
    num_points = int(payload.get("num_points", 400))
    inp = payload["input"]

    t_sym = sp.Symbol("t", real=True)
    s_sym = sp.Symbol("s")
    warnings: List[Dict[str, str]] = []

    if operation == "forward":
        if inp["kind"] == "preset":
            expr_t, in_text, raw_in_latex, _ = _build_forward_preset(inp, t_sym)
            in_latex = sp.latex(expr_t.replace(sp.Heaviside, sp.Function("u")))
            implicit_causal = False
        else:
            parsed = parse_time_expression(str(inp["expression"]).strip())
            expr_t = (
                parsed.sympy_expr.replace(sp.Function("u"), sp.Heaviside)
                .replace(sp.Function("step"), sp.Heaviside)
                .replace(sp.Function("impulse"), sp.DiracDelta)
                .replace(sp.Function("delta"), sp.DiracDelta)
                .replace(sp.Function("ramp"), lambda arg: arg * sp.Heaviside(arg))
            )
            in_text = parsed.text
            in_latex = sp.latex(expr_t.replace(sp.Heaviside, sp.Function("u")))
            implicit_causal = not (expr_t.has(sp.Heaviside) or expr_t.has(sp.DiracDelta))

        if implicit_causal or t_start < 0:
            warnings.append(
                {
                    "code": "CAUSAL_UNILATERAL_ASSUMPTION",
                    "message": (
                        "Unilateral Laplace transform integrates over t >= 0⁻; "
                        "input signals are treated as causal for transform evaluation."
                    ),
                }
            )

        out_expr: Optional[sp.Expr] = None
        sympy_sigma: Optional[float] = None
        try:
            res_tuple = laplace_transform(expr_t, t_sym, s_sym, noconds=False)
            candidate_expr, cond_a, _cond_ok = res_tuple
            if not candidate_expr.has(sp.LaplaceTransform):
                out_expr = sp.simplify(candidate_expr)
                if cond_a == -sp.oo:
                    sympy_sigma = None
                elif cond_a.is_number:
                    sympy_sigma = _sanitize_float(complex(cond_a.evalf()).real)
        except Exception:
            out_expr = None

        if out_expr is None:
            warnings.append(
                {
                    "code": "TRANSFORM_UNEVALUATED",
                    "message": "Could not obtain a closed-form symbolic Laplace transform for this expression.",
                }
            )

        output_sym = (
            {"text": str(out_expr), "latex": sp.latex(out_expr)}
            if out_expr is not None
            else None
        )
        pf_latex, poles, zeros, initial_val, final_val, roc = _analyze_rational_s(out_expr, s_sym)
        if roc is None and out_expr is not None and sympy_sigma is not None:
            s_str = _fmt_num(sympy_sigma)
            roc = {"condition": f"Re(s) > {s_str}", "latex": rf"\operatorname{{Re}}(s) > {s_str}", "sigma_min": sympy_sigma}
        elif roc is None and out_expr is not None and sympy_sigma is None and not poles:
            roc = {"condition": "All s (entire s-plane)", "latex": r"\text{All } s \in \mathbb{C}", "sigma_min": None}

        # Enforce causal u(t) for plotting unilateral input when t < 0
        plot_expr_t = expr_t if (expr_t.has(sp.Heaviside) or expr_t.has(sp.DiracDelta)) else expr_t * sp.Heaviside(t_sym)
        plot_obj, has_impulse = _evaluate_time_waveform(plot_expr_t, t_sym, t_start, t_end, num_points)
        if has_impulse:
            warnings.append(
                {
                    "code": "IMPULSE_NUMERICAL_APPROXIMATION",
                    "message": "Dirac delta terms in x(t) are shown as narrow unit-area pulses on the plot.",
                }
            )

    elif operation == "inverse":
        if inp["kind"] == "rational":
            num_expr = _poly_expr_from_coeffs(inp["numerator"], s_sym)
            den_expr = _poly_expr_from_coeffs(inp["denominator"], s_sym)
            tau = float(inp.get("delay", 0.0))
            tau_sym = sp.Integer(int(round(tau))) if abs(tau - round(tau)) < 1e-12 else sp.nsimplify(tau, rational=False)
            expr_s = (num_expr / den_expr) * (sp.exp(-tau_sym * s_sym) if abs(tau) > 1e-12 else sp.Integer(1))
            in_text = str(expr_s)
            in_latex = sp.latex(expr_s)
        else:
            parsed_s = parse_transform_expression(str(inp["expression"]).strip(), var_name="s")
            expr_s = parsed_s.sympy_expr
            in_text = parsed_s.text
            in_latex = parsed_s.latex

        pf_latex, poles, zeros, initial_val, final_val, roc = _analyze_rational_s(expr_s, s_sym)

        out_t_expr: Optional[sp.Expr] = None
        try:
            inv_candidate = inverse_laplace_transform(expr_s, s_sym, t_sym)
            if not inv_candidate.has(sp.InverseLaplaceTransform):
                out_t_expr = sp.simplify(inv_candidate)
        except Exception:
            out_t_expr = None

        if out_t_expr is None:
            warnings.append(
                {
                    "code": "TRANSFORM_UNEVALUATED",
                    "message": "Could not obtain a closed-form symbolic inverse Laplace transform for X(s).",
                }
            )

        output_sym = (
            {
                "text": str(out_t_expr),
                "latex": sp.latex(out_t_expr.replace(sp.Heaviside, sp.Function("u"))),
            }
            if out_t_expr is not None
            else None
        )

        plot_obj = None
        if out_t_expr is not None:
            plot_obj, has_impulse = _evaluate_time_waveform(out_t_expr, t_sym, t_start, t_end, num_points)
            if has_impulse:
                warnings.append(
                    {
                        "code": "IMPULSE_NUMERICAL_APPROXIMATION",
                        "message": "Dirac delta terms in x(t) are shown as narrow unit-area pulses on the plot.",
                    }
                )
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported Laplace operation '{operation}'.",
            status_code=422,
        )

    tables: List[Dict[str, Any]] = []
    if poles or zeros:
        rows = [
            {
                "kind": "Pole",
                "re": p["re"],
                "im": p["im"],
                "magnitude": _sanitize_float(math.hypot(p["re"], p["im"])),
            }
            for p in poles
        ] + [
            {
                "kind": "Zero",
                "re": z["re"],
                "im": z["im"],
                "magnitude": _sanitize_float(math.hypot(z["re"], z["im"])),
            }
            for z in zeros
        ]
        tables.append(
            {
                "id": "poles-zeros",
                "title": "s-Domain Poles & Zeros",
                "columns": [
                    {"key": "kind", "label": "Type"},
                    {"key": "re", "label": "Real Part"},
                    {"key": "im", "label": "Imaginary Part"},
                    {"key": "magnitude", "label": "|s|"},
                ],
                "rows": rows,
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
        "initial_value": initial_val,
        "final_value": final_val,
    }

    return {
        "results": results,
        "plots": [plot_obj] if plot_obj is not None else [],
        "tables": tables,
        "warnings": warnings,
    }
