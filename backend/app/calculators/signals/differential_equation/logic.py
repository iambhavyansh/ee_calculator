from fractions import Fraction
import math
from typing import Any, Callable, Dict, List, Optional, Tuple
import numpy as np
from scipy.integrate import solve_ivp
import sympy as sp

from backend.app.calculators.signals.differential_equation.schemas import (
    _parse_and_validate_text_ode,
)
from backend.app.core.errors import CalculatorException
from backend.app.core.expressions import parse_time_expression


def _sanitize_float(val: Any) -> Optional[float]:
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _num_to_sym(val: float) -> sp.Expr:
    if abs(val - round(val)) < 1e-12:
        return sp.Integer(int(round(val)))
    frac = Fraction(val).limit_denominator(1000)
    if abs(float(frac) - val) < 1e-11:
        return sp.Rational(frac.numerator, frac.denominator)
    return sp.Float(val, 10)


def _replace_ee_helpers(expr: sp.Expr) -> sp.Expr:
    return (
        expr.replace(sp.Function("u"), sp.Heaviside)
        .replace(sp.Function("step"), sp.Heaviside)
        .replace(sp.Function("impulse"), sp.DiracDelta)
        .replace(sp.Function("delta"), sp.DiracDelta)
        .replace(sp.Function("ramp"), lambda arg: arg * sp.Heaviside(arg))
    )


def _format_ee_latex(expr: sp.Expr, y_fn: sp.Expr, t_sym: sp.Symbol) -> str:
    renamed = expr.replace(sp.Heaviside, sp.Function("u")).replace(sp.DiracDelta, sp.Function("delta"))
    return sp.latex(renamed)


def _complex_list(roots_arr: np.ndarray) -> List[Dict[str, float]]:
    items = []
    for r in roots_arr:
        re = 0.0 if abs(float(np.real(r))) < 1e-12 else float(np.real(r))
        im = 0.0 if abs(float(np.imag(r))) < 1e-12 else float(np.imag(r))
        items.append({"re": re, "im": im})
    items.sort(key=lambda c: (round(c["re"], 9), round(c["im"], 9)))
    return items


def _estimate_linear_horizon(coeffs: List[float], t_start: float) -> Tuple[float, str]:
    """
    Estimates simulation horizon t_end from slowest stable time constant tau = 1/|Re(lambda)|.
    Falls back to fixed default +10s when no negative real roots exist.
    """
    roots = np.roots(coeffs) if len(coeffs) > 1 else np.array([], dtype=complex)
    stable_re = [abs(float(np.real(r))) for r in roots if float(np.real(r)) < -1e-6]
    if not stable_re:
        return t_start + 10.0, "default_fixed"
    slowest_decay = min(stable_re)
    span = min(max(5.0 / slowest_decay, 2.0), 100.0)
    return t_start + span, "time_constant_estimate"


def _build_linear_forcing(forcing: Dict[str, Any], t_sym: sp.Symbol) -> Tuple[sp.Expr, bool]:
    kind = forcing.get("kind", "preset")
    if kind == "expression":
        parsed = parse_time_expression(str(forcing["expression"]).strip())
        expr_t = _replace_ee_helpers(parsed.sympy_expr)
        return expr_t, bool(parsed.used_impulse)

    preset = forcing.get("preset", "step")
    amp = _num_to_sym(float(forcing.get("amplitude", 1.0)))
    omega = _num_to_sym(float(forcing.get("omega", 2.0)))
    decay = _num_to_sym(float(forcing.get("decay", 1.0)))

    if preset == "zero":
        return sp.Integer(0), False
    if preset == "step":
        return amp * sp.Heaviside(t_sym), False
    if preset == "impulse":
        return amp * sp.DiracDelta(t_sym), True
    if preset == "ramp":
        return amp * t_sym * sp.Heaviside(t_sym), False
    if preset == "sine":
        return amp * sp.sin(omega * t_sym), False
    if preset == "exp_decay":
        return amp * sp.exp(-decay * t_sym) * sp.Heaviside(t_sym), False

    raise CalculatorException(
        code="VALIDATION_ERROR",
        message=f"Unsupported linear forcing preset '{preset}'.",
        status_code=422,
    )


def _solve_numerical(
    order: int,
    rhs_highest: sp.Expr,
    y_fn: sp.Expr,
    t_sym: sp.Symbol,
    ics: List[float],
    t_eval: np.ndarray,
    dt_step: float,
    has_impulse: bool,
) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """Solves order-n ODE reduced to a first-order state system via scipy.integrate.solve_ivp."""
    state_syms = [sp.Symbol(f"_s_{k}", real=True) for k in range(order)]
    sub_map = {sp.Derivative(y_fn, (t_sym, k)): state_syms[k] for k in range(1, order)}
    sub_map[y_fn] = state_syms[0]
    rhs_state = rhs_highest.subs(sub_map)

    pulse_w = max(float(dt_step), 1e-6)

    def _heaviside(x: Any, *_: Any) -> float:
        return 1.0 if float(x) >= -1e-12 else 0.0

    def _delta(x: Any, *_: Any) -> float:
        return (1.0 / pulse_w) if abs(float(x)) <= pulse_w * 0.5 + 1e-12 else 0.0

    func = sp.lambdify(
        [t_sym, *state_syms],
        rhs_state,
        modules=[
            {
                "Heaviside": _heaviside,
                "DiracDelta": _delta,
                "sinc": np.sinc,
                "sign": np.sign,
                "Abs": np.abs,
            },
            "numpy",
            "math",
        ],
    )

    def _ode_rhs(t_val: float, state: np.ndarray) -> List[float]:
        out = [float(state[k + 1]) for k in range(order - 1)]
        top = float(func(float(t_val), *[float(v) for v in state]))
        if not math.isfinite(top):
            raise ValueError("ODE right-hand side evaluated to non-finite value.")
        out.append(top)
        return out

    max_step = pulse_w * 0.4 if has_impulse else float(dt_step) * 2.0
    t_span = (float(t_eval[0]), float(t_eval[-1]))

    sol = solve_ivp(
        _ode_rhs,
        t_span,
        ics,
        method="RK45",
        t_eval=t_eval,
        max_step=max_step,
        rtol=1e-6,
        atol=1e-9,
    )
    if not sol.success:
        sol = solve_ivp(
            _ode_rhs,
            t_span,
            ics,
            method="Radau",
            t_eval=t_eval,
            max_step=max_step,
            rtol=1e-6,
            atol=1e-9,
        )

    if not sol.success or sol.y.shape[1] != len(t_eval):
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Numerical ODE integration failed: {sol.message}",
            status_code=422,
        )

    y_vals = np.asarray(sol.y[0], dtype=float)
    dy_vals = np.asarray(sol.y[1], dtype=float) if order >= 2 else None
    if not np.all(np.isfinite(y_vals)):
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message="ODE solution diverged to non-finite values inside the time window.",
            status_code=422,
        )
    return y_vals, dy_vals


def _eval_symbolic_solution(
    sol_expr: sp.Expr, t_sym: sp.Symbol, t_eval: np.ndarray
) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    """Evaluates closed-form symbolic y(t) (and y'(t)) cleanly across t_eval."""
    dt_step = max((t_eval[-1] - t_eval[0]) / max(1, len(t_eval) - 1), 1e-6)

    def _heaviside(x: Any, *_: Any) -> np.ndarray:
        arr = np.broadcast_to(np.asarray(x, dtype=float), t_eval.shape)
        return np.where(arr >= -1e-12, 1.0, 0.0)

    def _delta(x: Any, *_: Any) -> np.ndarray:
        arr = np.broadcast_to(np.asarray(x, dtype=float), t_eval.shape)
        out = np.zeros_like(arr, dtype=float)
        idx = int(np.argmin(np.abs(arr)))
        if np.min(np.abs(arr)) <= dt_step * 0.5 + 1e-12:
            out[idx] = 1.0 / dt_step
        return out

    mods = [
        {"Heaviside": _heaviside, "DiracDelta": _delta, "sinc": np.sinc, "sign": np.sign, "Abs": np.abs},
        "numpy",
    ]
    try:
        fn_y = sp.lambdify([t_sym], sol_expr, modules=mods)
        with np.errstate(divide="ignore", invalid="ignore"):
            raw_y = fn_y(t_eval)
        arr_y = np.broadcast_to(np.asarray(raw_y), t_eval.shape)
        if np.iscomplexobj(arr_y):
            if np.max(np.abs(np.imag(arr_y))) > 1e-7:
                return None, None
            arr_y = np.real(arr_y)
        y_vals = np.asarray(arr_y, dtype=float)
        if not np.all(np.isfinite(y_vals)):
            return None, None
        return y_vals, None
    except Exception:
        return None, None


def compute_differential_equation(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Worker entry point for signals.differential-equation."""
    req_type = payload.get("solution_type", "symbolic")
    ode = payload["ode"]
    t_start = float(payload.get("t_start", 0.0))
    t_end_opt = payload.get("t_end")
    num_points = int(payload.get("num_points", 500))

    t_sym = sp.Symbol("t", real=True)
    y_fn = sp.Function("y")(t_sym)
    warnings: List[Dict[str, str]] = []
    char_roots: List[Dict[str, float]] = []

    if ode["kind"] == "linear":
        coeffs = [float(c) for c in ode["lhs_coefficients"]]
        order = len(coeffs) - 1
        ics = (
            [float(v) for v in ode["initial_conditions"]]
            if ode.get("initial_conditions") is not None
            else [0.0] * order
        )
        forcing_expr, has_impulse = _build_linear_forcing(ode["forcing"], t_sym)

        lhs_terms: List[sp.Expr] = []
        for idx, c in enumerate(coeffs):
            deriv_ord = order - idx
            if abs(c) < 1e-15:
                continue
            c_s = _num_to_sym(c)
            deriv_term = y_fn if deriv_ord == 0 else sp.Derivative(y_fn, (t_sym, deriv_ord))
            lhs_terms.append(c_s * deriv_term)
        lhs_expr = sp.Add(*lhs_terms)
        ode_eq = sp.Eq(lhs_expr, forcing_expr)

        # Solve highest derivative y^(order) = (forcing - lower terms) / a_n
        a_n = _num_to_sym(coeffs[0])
        lower_sum = sp.Add(
            *[
                _num_to_sym(coeffs[idx]) * (y_fn if (order - idx) == 0 else sp.Derivative(y_fn, (t_sym, order - idx)))
                for idx in range(1, len(coeffs))
                if abs(coeffs[idx]) > 1e-15
            ]
        )
        rhs_highest = (forcing_expr - lower_sum) / a_n

        roots_arr = np.roots(coeffs)
        char_roots = _complex_list(roots_arr)

        if t_end_opt is not None:
            t_end = float(t_end_opt)
            range_source = "user"
        else:
            t_end, range_source = _estimate_linear_horizon(coeffs, t_start)
            if range_source == "default_fixed":
                warnings.append(
                    {
                        "code": "DEFAULT_HORIZON_USED",
                        "message": "No strictly decaying characteristic root was found; using fixed default time horizon.",
                    }
                )

        ode_text = f"{lhs_expr} = {forcing_expr}"
        ode_latex = rf"{_format_ee_latex(lhs_expr, y_fn, t_sym)} = {_format_ee_latex(forcing_expr, y_fn, t_sym)}"

    elif ode["kind"] == "text":
        eq_expr, order, rhs_highest = _parse_and_validate_text_ode(str(ode["equation"]))
        eq_clean = _replace_ee_helpers(eq_expr)
        rhs_highest = _replace_ee_helpers(rhs_highest)
        has_impulse = bool(eq_clean.has(sp.DiracDelta))
        ode_eq = sp.Eq(eq_clean, 0)
        ics = (
            [float(v) for v in ode["initial_conditions"]]
            if ode.get("initial_conditions") is not None
            else [0.0] * order
        )

        if t_end_opt is not None:
            t_end = float(t_end_opt)
            range_source = "user"
        else:
            t_end = t_start + 10.0
            range_source = "default_fixed"
            warnings.append(
                {
                    "code": "DEFAULT_HORIZON_USED",
                    "message": "Using documented default 10-second horizon for general text ODE; override t_end to adjust.",
                }
            )

        ode_text = str(ode["equation"]).strip()
        ode_latex = rf"{_format_ee_latex(eq_clean, y_fn, t_sym)} = 0"
    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported ODE kind '{ode['kind']}'.",
            status_code=422,
        )

    t_eval = np.linspace(t_start, t_end, num_points)
    dt_step = float((t_end - t_start) / max(1, num_points - 1))

    # Build initial conditions dictionary at t_start
    t0_sym = _num_to_sym(t_start)
    ics_dict: Dict[sp.Expr, sp.Expr] = {y_fn.subs(t_sym, t0_sym): _num_to_sym(ics[0])}
    for k in range(1, order):
        ics_dict[sp.Derivative(y_fn, (t_sym, k)).subs(t_sym, t0_sym)] = _num_to_sym(ics[k])

    actual_type = req_type
    symbolic_sol: Optional[Dict[str, str]] = None
    y_vals: Optional[np.ndarray] = None
    dy_vals: Optional[np.ndarray] = None

    if req_type == "symbolic":
        try:
            sol = sp.dsolve(ode_eq, y_fn, ics=ics_dict)
            if (
                isinstance(sol, sp.Equality)
                and not sol.rhs.has(sp.Integral, sp.Derivative, sp.RootOf, sp.CRootOf, sp.Order)
            ):
                rhs_clean = sp.simplify(sol.rhs)
                y_eval, _ = _eval_symbolic_solution(rhs_clean, t_sym, t_eval)
                if y_eval is not None:
                    symbolic_sol = {
                        "text": str(rhs_clean),
                        "latex": _format_ee_latex(rhs_clean, y_fn, t_sym),
                    }
                    y_vals = y_eval
                    if order >= 2:
                        dy_expr = sp.diff(rhs_clean, t_sym)
                        dy_vals, _ = _eval_symbolic_solution(dy_expr, t_sym, t_eval)
        except Exception:
            y_vals = None

        if y_vals is None:
            actual_type = "numerical"
            warnings.append(
                {
                    "code": "SYMBOLIC_FALLBACK_TO_NUMERICAL",
                    "message": "Closed-form symbolic solution was unavailable; fell back to numerical ODE solver.",
                }
            )

    if actual_type == "numerical":
        y_vals, dy_vals = _solve_numerical(
            order=order,
            rhs_highest=rhs_highest,
            y_fn=y_fn,
            t_sym=t_sym,
            ics=ics,
            t_eval=t_eval,
            dt_step=dt_step,
            has_impulse=has_impulse,
        )
        warnings.append(
            {
                "code": "NUMERICAL_APPROXIMATION_WARNING",
                "message": f"Solution integrated numerically over [{t_start:.4g}, {t_end:.4g}] s using adaptive Runge-Kutta/Radau.",
            }
        )

    assert y_vals is not None
    if has_impulse:
        warnings.append(
            {
                "code": "IMPULSE_NUMERICAL_APPROXIMATION",
                "message": "Dirac delta forcing uses narrow finite-pulse approximation when plotted or integrated numerically.",
            }
        )

    abs_y = np.abs(y_vals)
    peak_idx = int(np.argmax(abs_y))

    results = {
        "solution_type_requested": req_type,
        "solution_type_actual": actual_type,
        "order": order,
        "ode_expression": {"text": ode_text, "latex": ode_latex},
        "symbolic_solution": symbolic_sol,
        "characteristic_roots": char_roots,
        "t_start": _sanitize_float(t_start) or 0.0,
        "t_end": _sanitize_float(t_end) or 0.0,
        "num_points": num_points,
        "range_source": range_source,
        "final_value_in_window": _sanitize_float(y_vals[-1]),
        "peak_magnitude": _sanitize_float(abs_y[peak_idx]),
        "peak_at": _sanitize_float(t_eval[peak_idx]),
    }

    plot_data: Dict[str, Any] = {
        "t": [float(v) for v in t_eval],
        "y": [float(v) for v in y_vals],
    }
    if dy_vals is not None:
        plot_data["dy_dt"] = [float(v) for v in dy_vals]

    plots = [
        {
            "id": "ode-solution",
            "type": "ode_solution",
            "title": "ODE Solution y(t)",
            "data": plot_data,
        }
    ]

    tables: List[Dict[str, Any]] = []
    if char_roots:
        tables.append(
            {
                "id": "characteristic-roots",
                "title": "Characteristic Equation Roots",
                "columns": [
                    {"key": "index", "label": "Root"},
                    {"key": "re", "label": "Real Part"},
                    {"key": "im", "label": "Imaginary Part"},
                    {"key": "magnitude", "label": "|λ|"},
                ],
                "rows": [
                    {
                        "index": f"λ{i + 1}",
                        "re": root["re"],
                        "im": root["im"],
                        "magnitude": _sanitize_float(math.hypot(root["re"], root["im"])),
                    }
                    for i, root in enumerate(char_roots)
                ],
            }
        )

    return {
        "results": results,
        "plots": plots,
        "tables": tables,
        "warnings": warnings,
    }
