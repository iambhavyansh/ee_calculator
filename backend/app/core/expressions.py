import io
import math
import re
import tokenize
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    parse_expr,
    standard_transformations,
)


class ExpressionLimitError(ValueError):
    """Raised when an expression exceeds length, depth, or token limits (422 LIMIT_EXCEEDED)."""


class ExpressionValidationError(ValueError):
    """Raised when an expression contains invalid syntax, scientific notation, or disallowed symbols."""


DEFAULT_MAX_LENGTH = 500
DEFAULT_MAX_DEPTH = 20
DEFAULT_MAX_TOKENS = 300

# Matches numeric literal immediately followed by e/E (e.g. 1e-6, 2.5E3, 2e3)
_SCI_NOTATION_RE = re.compile(r"(?:\d+\.\d*|\.\d+|\d+)[eE]")

_ALLOWED_OPS: Set[str] = {"+", "-", "*", "/", "**", "^", "(", ")", ","}

_BASE_CONSTANTS: Dict[str, Any] if False else None  # type hint placeholder


@dataclass
class ParsedTimeExpression:
    sympy_expr: sp.Expr
    text: str
    latex: str
    used_impulse: bool
    evaluator: Callable[[np.ndarray, Optional[np.ndarray], float], np.ndarray]


def _validate_and_tokenize(
    expr_str: str,
    allowed_names: Set[str],
    max_length: int = DEFAULT_MAX_LENGTH,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> None:
    if not isinstance(expr_str, str) or not expr_str.strip():
        raise ExpressionValidationError("Expression cannot be empty.")

    if len(expr_str) > max_length:
        raise ExpressionLimitError(
            f"Expression length ({len(expr_str)}) exceeds maximum of {max_length} characters."
        )

    if _SCI_NOTATION_RE.search(expr_str):
        raise ExpressionValidationError(
            "Scientific notation (e.g. 1e-6, 2.5E3, 2e3) is not allowed in expressions. "
            "Use decimal notation or explicit multiplication (e.g. 2*e)."
        )

    token_count = 0
    depth = 0
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(expr_str).readline))
    except tokenize.TokenError as exc:
        raise ExpressionValidationError(f"Malformed expression syntax: {exc}") from exc

    for tok in tokens:
        if tok.type in (tokenize.ENDMARKER, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT):
            continue

        token_count += 1
        if token_count > max_tokens:
            raise ExpressionLimitError(
                f"Expression token count exceeds maximum of {max_tokens} tokens."
            )

        if tok.type == tokenize.NUMBER:
            if "e" in tok.string.lower():
                raise ExpressionValidationError(
                    "Scientific notation is not allowed in expressions; use decimal notation."
                )
        elif tok.type == tokenize.NAME:
            if tok.string.startswith("__") or tok.string not in allowed_names:
                raise ExpressionValidationError(
                    f"Unsupported symbol or function '{tok.string}' in expression."
                )
        elif tok.type == tokenize.OP:
            if tok.string not in _ALLOWED_OPS:
                raise ExpressionValidationError(
                    f"Unsupported operator '{tok.string}' in expression."
                )
            if tok.string == "(":
                depth += 1
                if depth > max_depth:
                    raise ExpressionLimitError(
                        f"Expression nesting depth exceeds maximum of {max_depth}."
                    )
            elif tok.string == ")":
                depth -= 1
                if depth < 0:
                    raise ExpressionValidationError("Unbalanced closing parenthesis ')' in expression.")
        else:
            raise ExpressionValidationError(f"Invalid token '{tok.string}' in expression.")

    if depth != 0:
        raise ExpressionValidationError("Unbalanced parentheses in expression.")


def parse_time_expression(
    expr_str: str,
    allow_k: bool = False,
    max_length: int = DEFAULT_MAX_LENGTH,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    primary_var: str = "t",
    alias_vars: Tuple[str, ...] = (),
) -> ParsedTimeExpression:
    """
    Safely parses and compiles a time/index-domain input expression using a strict
    tokenizer allowlist and SymPy parse_expr (Contract §6.1).
    """
    primary_sym = sp.Symbol(primary_var, real=True)
    effective_aliases: List[str] = list(alias_vars)
    if allow_k and "k" not in effective_aliases and primary_var != "k":
        effective_aliases.append("k")
    alias_syms = [sp.Symbol(name, real=True) for name in effective_aliases]

    # Custom symbolic placeholder functions for EE signals
    u_fn = sp.Function("u")
    step_fn = sp.Function("step")
    ramp_fn = sp.Function("ramp")
    impulse_fn = sp.Function("impulse")
    delta_fn = sp.Function("delta")

    local_dict: Dict[str, object] = {
        primary_var: primary_sym,
        "pi": sp.pi,
        "e": sp.E,
        "E": sp.E,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "asin": sp.asin,
        "arcsin": sp.asin,
        "acos": sp.acos,
        "arccos": sp.acos,
        "atan": sp.atan,
        "arctan": sp.atan,
        "sinh": sp.sinh,
        "cosh": sp.cosh,
        "tanh": sp.tanh,
        "asinh": sp.asinh,
        "acosh": sp.acosh,
        "atanh": sp.atanh,
        "exp": sp.exp,
        "ln": sp.log,
        "log": sp.log,
        "sqrt": sp.sqrt,
        "abs": sp.Abs,
        "Abs": sp.Abs,
        "sign": sp.sign,
        "sinc": sp.sinc,
        "Heaviside": sp.Heaviside,
        "DiracDelta": sp.DiracDelta,
        "u": u_fn,
        "step": step_fn,
        "ramp": ramp_fn,
        "impulse": impulse_fn,
        "delta": delta_fn,
    }
    for alias_name, alias_sym in zip(effective_aliases, alias_syms):
        local_dict[alias_name] = alias_sym

    _validate_and_tokenize(
        expr_str=expr_str,
        allowed_names=set(local_dict.keys()),
        max_length=max_length,
        max_depth=max_depth,
        max_tokens=max_tokens,
    )

    try:
        parsed = parse_expr(
            expr_str,
            local_dict=local_dict,
            global_dict={
                "__builtins__": {},
                "Integer": sp.Integer,
                "Float": sp.Float,
                "Rational": sp.Rational,
                "Symbol": sp.Symbol,
            },
            transformations=standard_transformations + (convert_xor,),
            evaluate=True,
        )
    except Exception as exc:
        raise ExpressionValidationError(f"Could not parse expression: {exc}") from exc

    if not isinstance(parsed, sp.Basic):
        raise ExpressionValidationError("Expression must evaluate to a valid mathematical formula.")

    # Verify only allowed free symbols exist
    allowed_syms = {primary_sym, *alias_syms}
    extra_syms = parsed.free_symbols - allowed_syms
    if extra_syms:
        names = ", ".join(sorted(str(s) for s in extra_syms))
        raise ExpressionValidationError(f"Unsupported symbol(s) in expression: {names}")

    # Check if impulse/delta appears anywhere in expression
    used_impulse = bool(
        parsed.has(impulse_fn) or parsed.has(delta_fn) or parsed.has(sp.DiracDelta)
    )

    # Convert custom functions into standard SymPy Heaviside/DiracDelta for clean LaTeX
    latex_expr = parsed.replace(u_fn, sp.Heaviside).replace(step_fn, sp.Heaviside)
    latex_expr = latex_expr.replace(impulse_fn, sp.DiracDelta).replace(delta_fn, sp.DiracDelta)
    latex_expr = latex_expr.replace(ramp_fn, lambda arg: arg * sp.Heaviside(arg))

    text_repr = str(parsed)
    latex_repr = sp.latex(latex_expr)

    # Build safe NumPy evaluator
    # Note: dt_step is passed at evaluation time for narrow-pulse impulse approximation
    def _build_evaluator() -> Callable[[np.ndarray, Optional[np.ndarray], float], np.ndarray]:
        def evaluate(t_arr: np.ndarray, k_arr: Optional[np.ndarray], dt_step: float) -> np.ndarray:
            t_vec = np.asarray(t_arr, dtype=float)
            k_vec = np.asarray(k_arr, dtype=float) if k_arr is not None else t_vec

            def _heaviside(x: Any) -> np.ndarray:
                x_arr = np.broadcast_to(np.asarray(x, dtype=float), t_vec.shape)
                return np.where(x_arr >= 0.0, 1.0, 0.0)

            def _ramp(x: Any) -> np.ndarray:
                x_arr = np.broadcast_to(np.asarray(x, dtype=float), t_vec.shape)
                return np.where(x_arr >= 0.0, x_arr, 0.0)

            def _impulse(x: Any) -> np.ndarray:
                x_arr = np.broadcast_to(np.asarray(x, dtype=float), t_vec.shape)
                pulse_w = max(float(dt_step), 1e-6)
                out = np.zeros_like(x_arr, dtype=float)
                # Place narrow unit-area pulse at sample closest to x = 0 within half-step
                idx_min = int(np.argmin(np.abs(x_arr)))
                if np.min(np.abs(x_arr)) <= pulse_w * 0.5 + 1e-12:
                    out[idx_min] = 1.0 / pulse_w
                return out

            num_modules = [
                {
                    "Heaviside": _heaviside,
                    "u": _heaviside,
                    "step": _heaviside,
                    "ramp": _ramp,
                    "impulse": _impulse,
                    "delta": _impulse,
                    "DiracDelta": _impulse,
                    "sinc": np.sinc,
                    "sign": np.sign,
                    "Abs": np.abs,
                    "abs": np.abs,
                },
                "numpy",
            ]

            args = [primary_sym, *alias_syms]
            func = sp.lambdify(args, parsed, modules=num_modules)
            with np.errstate(divide="ignore", invalid="ignore"):
                eval_args = [t_vec] + [k_vec for _ in alias_syms]
                raw = func(*eval_args)

            arr = np.broadcast_to(np.asarray(raw, dtype=float), t_vec.shape).copy()
            if np.iscomplexobj(arr) or not np.all(np.isfinite(arr)):
                raise ExpressionValidationError(
                    "Expression evaluated to non-real, NaN, or infinite values over the domain."
                )
            return arr

        return evaluate

    return ParsedTimeExpression(
        sympy_expr=parsed,
        text=text_repr,
        latex=latex_repr,
        used_impulse=used_impulse,
        evaluator=_build_evaluator(),
    )


def parse_discrete_expression(
    expr_str: str,
    allow_k: bool = True,
    max_length: int = DEFAULT_MAX_LENGTH,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> ParsedTimeExpression:
    """Parses a discrete-time expression in primary variable 'n' (with optional 'k' alias)."""
    return parse_time_expression(
        expr_str=expr_str,
        allow_k=allow_k,
        max_length=max_length,
        max_depth=max_depth,
        max_tokens=max_tokens,
        primary_var="n",
        alias_vars=("k",) if allow_k else (),
    )


def parse_transform_expression(
    expr_str: str,
    var_name: str = "s",
    max_length: int = DEFAULT_MAX_LENGTH,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> ParsedTimeExpression:
    """
    Parses a complex-frequency transform expression in 's' or 'z'.
    Rejects time-domain generalized-function helpers (u, step, ramp, delta, impulse).
    """
    parsed = parse_time_expression(
        expr_str=expr_str,
        allow_k=False,
        max_length=max_length,
        max_depth=max_depth,
        max_tokens=max_tokens,
        primary_var=var_name,
    )
    forbidden = ("Heaviside", "DiracDelta", "u(", "step(", "ramp(", "impulse(", "delta(")
    if parsed.used_impulse or any(tok in parsed.text for tok in forbidden):
        raise ExpressionValidationError(
            f"Time-domain helper functions are not valid inside '{var_name}'-domain expressions."
        )
    # Replace real-assumed symbol with general complex symbol for symbolic transforms
    real_sym = sp.Symbol(var_name, real=True)
    complex_sym = sp.Symbol(var_name)
    sympy_expr = parsed.sympy_expr.subs(real_sym, complex_sym)
    return ParsedTimeExpression(
        sympy_expr=sympy_expr,
        text=str(sympy_expr),
        latex=sp.latex(sympy_expr),
        used_impulse=False,
        evaluator=parsed.evaluator,
    )
