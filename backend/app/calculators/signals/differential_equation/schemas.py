import math
import re
from typing import Annotated, Dict, List, Literal, Optional, Tuple, Union
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError
import sympy as sp
from sympy.parsing.sympy_parser import convert_xor, parse_expr, standard_transformations

from backend.app.core.expressions import (
    ExpressionLimitError,
    ExpressionValidationError,
    _validate_and_tokenize,
    parse_time_expression,
)
from backend.app.core.schemas import ComplexNumber, ResponseEnvelope

MAX_EXPRESSION_LENGTH = 500
MAX_LINEAR_ORDER = 6
MIN_POINTS = 50
MAX_POINTS = 5000
MAX_TIME_SPAN = 1000.0
MAX_COEFF = 1e9


def _raise_limit(loc: Tuple[Union[str, int], ...], message: str) -> None:
    raise ValidationError.from_exception_data(
        "LimitExceeded",
        [
            InitErrorDetails(
                type=PydanticCustomError("limit_exceeded", "{msg}", {"msg": message}),
                loc=loc,
                input=None,
            )
        ],
    )


def _raise_validation(loc: Tuple[Union[str, int], ...], message: str) -> None:
    raise ValidationError.from_exception_data(
        "ValidationError",
        [
            InitErrorDetails(
                type=PydanticCustomError("value_error", "{msg}", {"msg": message}),
                loc=loc,
                input=None,
            )
        ],
    )


class SymbolicExpression(BaseModel):
    text: str
    latex: str


def _parse_and_validate_text_ode(equation_str: str) -> Tuple[sp.Expr, int, sp.Expr]:
    """
    Safely parses a 1st or 2nd order single-variable ODE in y(t) and t.
    Returns (ode_lhs_minus_rhs_expr, order, explicit_highest_deriv_rhs).
    """
    raw = equation_str.strip()
    if not raw:
        raise ExpressionValidationError("ODE equation cannot be empty.")
    if len(raw) > MAX_EXPRESSION_LENGTH:
        raise ExpressionLimitError(
            f"ODE equation exceeds maximum length of {MAX_EXPRESSION_LENGTH} characters."
        )
    if '"' in raw or "\\" in raw:
        raise ExpressionValidationError("Invalid quotes or escape characters in ODE.")

    # Normalize optional y(t) -> y, y'(t) -> y', y''(t) -> y''
    normalized = re.sub(r"\by\s*\(\s*t\s*\)", "y", raw)
    normalized = re.sub(r"\by''\s*\(\s*t\s*\)", "y''", normalized)
    normalized = re.sub(r"\by'\s*\(\s*t\s*\)", "y'", normalized)
    normalized = re.sub(r"\by''(?![a-zA-Z0-9_])", "_ypp_", normalized)
    normalized = re.sub(r"\by'(?![a-zA-Z0-9_])", "_yp_", normalized)

    if "'" in normalized:
        raise ExpressionValidationError(
            "Apostrophes are only permitted for first (y') and second (y'') derivatives."
        )

    parts = normalized.split("=")
    if len(parts) > 2:
        raise ExpressionValidationError("ODE equation may contain at most one '=' sign.")
    lhs_str = parts[0].strip()
    rhs_str = parts[1].strip() if len(parts) == 2 else "0"
    if not lhs_str or not rhs_str:
        raise ExpressionValidationError("Both sides of '=' must be non-empty.")

    t_sym = sp.Symbol("t", real=True)
    y_fn = sp.Function("y")(t_sym)
    y_base = sp.Function("y")
    u_fn = sp.Function("u")
    step_fn = sp.Function("step")
    ramp_fn = sp.Function("ramp")
    impulse_fn = sp.Function("impulse")
    delta_fn = sp.Function("delta")

    local_dict: Dict[str, object] = {
        "t": t_sym,
        "y": y_fn,
        "_yp_": sp.Derivative(y_fn, t_sym),
        "_ypp_": sp.Derivative(y_fn, t_sym, 2),
        "diff": sp.diff,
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
    allowed_names = set(local_dict.keys())

    for side in (lhs_str, rhs_str):
        _validate_and_tokenize(side, allowed_names=allowed_names, max_length=MAX_EXPRESSION_LENGTH)

    global_dict = {
        "__builtins__": {},
        "Integer": sp.Integer,
        "Float": sp.Float,
        "Rational": sp.Rational,
        "Symbol": sp.Symbol,
    }

    try:
        lhs_parsed = parse_expr(
            lhs_str,
            local_dict=local_dict,
            global_dict=global_dict,
            transformations=standard_transformations + (convert_xor,),
            evaluate=True,
        )
        rhs_parsed = parse_expr(
            rhs_str,
            local_dict=local_dict,
            global_dict=global_dict,
            transformations=standard_transformations + (convert_xor,),
            evaluate=True,
        )
    except Exception as exc:
        raise ExpressionValidationError(f"Could not parse ODE equation: {exc}") from exc

    eq_expr = sp.expand(lhs_parsed - rhs_parsed)
    extra_syms = eq_expr.free_symbols - {t_sym}
    if extra_syms:
        names = ", ".join(sorted(str(s) for s in extra_syms))
        raise ExpressionValidationError(f"Unsupported symbol(s) in ODE equation: {names}")

    # Check undefined functions — only y(t) + allowed EE placeholders permitted
    allowed_funcs = {y_base, u_fn, step_fn, ramp_fn, impulse_fn, delta_fn, sp.Heaviside, sp.DiracDelta}
    for app in eq_expr.atoms(sp.core.function.AppliedUndef):
        if app.func not in allowed_funcs:
            raise ExpressionValidationError(
                f"Systems of ODEs or unknown function '{app.func}' are not supported."
            )

    derivs = list(eq_expr.atoms(sp.Derivative))
    if not derivs:
        raise ExpressionValidationError("Equation must contain at least a 1st derivative y' or diff(y, t).")

    orders: List[int] = []
    for d in derivs:
        if d.expr != y_fn or any(v != t_sym for v, _ in d.variable_count):
            raise ExpressionValidationError(
                "Only derivatives of y with respect to t are supported."
            )
        ord_d = sum(int(cnt) for _, cnt in d.variable_count)
        orders.append(ord_d)

    max_order = max(orders)
    if max_order < 1 or max_order > 2:
        raise ExpressionValidationError(
            f"Text ODE must be 1st or 2nd order (found order {max_order}); use Linear mode for orders 3–6."
        )

    highest_deriv = sp.Derivative(y_fn, (t_sym, max_order))
    try:
        solved = sp.solve(eq_expr, highest_deriv)
    except Exception as exc:
        raise ExpressionValidationError(f"Could not isolate highest derivative in ODE: {exc}") from exc

    if not isinstance(solved, list) or len(solved) != 1:
        raise ExpressionValidationError(
            "ODE must be uniquely solvable for the highest derivative y' or y''."
        )

    return eq_expr, max_order, solved[0]


class LinearForcingInput(BaseModel):
    kind: Literal["preset", "expression"] = "preset"
    preset: Optional[Literal["zero", "step", "impulse", "ramp", "sine", "exp_decay"]] = "step"
    amplitude: float = 1.0
    omega: float = 2.0
    decay: float = 1.0
    expression: Optional[str] = None

    @model_validator(mode="after")
    def validate_forcing(self) -> "LinearForcingInput":
        for name in ("amplitude", "omega", "decay"):
            val = getattr(self, name)
            if not math.isfinite(val):
                _raise_validation((name,), f"{name} must be finite.")
            if abs(val) > MAX_COEFF:
                _raise_limit((name,), f"{name} magnitude must not exceed {MAX_COEFF}.")

        if self.kind == "preset":
            if self.preset is None:
                _raise_validation(("preset",), "preset is required when forcing kind is 'preset'.")
            if self.preset == "sine" and self.omega <= 0:
                _raise_validation(("omega",), "omega must be strictly positive.")
            if self.preset == "exp_decay" and self.decay <= 0:
                _raise_validation(("decay",), "decay rate must be strictly positive.")
        else:
            if not self.expression or not self.expression.strip():
                _raise_validation(("expression",), "expression is required when forcing kind is 'expression'.")
            try:
                parse_time_expression(self.expression.strip(), max_length=MAX_EXPRESSION_LENGTH)
            except ExpressionLimitError as exc:
                _raise_limit(("expression",), str(exc))
            except ExpressionValidationError as exc:
                _raise_validation(("expression",), str(exc))
        return self


class LinearOdeInput(BaseModel):
    kind: Literal["linear"] = "linear"
    lhs_coefficients: List[float]
    forcing: LinearForcingInput = Field(default_factory=LinearForcingInput)
    initial_conditions: Optional[List[float]] = None

    @model_validator(mode="after")
    def validate_linear(self) -> "LinearOdeInput":
        if len(self.lhs_coefficients) < 2:
            _raise_validation(("lhs_coefficients",), "At least 2 coefficients [a_1, a_0] are required (order >= 1).")
        if len(self.lhs_coefficients) > MAX_LINEAR_ORDER + 1:
            _raise_limit(
                ("lhs_coefficients",),
                f"Linear ODE order must not exceed {MAX_LINEAR_ORDER} (max {MAX_LINEAR_ORDER + 1} coefficients).",
            )
        for idx, c in enumerate(self.lhs_coefficients):
            if not math.isfinite(c):
                _raise_validation(("lhs_coefficients", idx), "Coefficients must be finite.")
            if abs(c) > MAX_COEFF:
                _raise_limit(("lhs_coefficients", idx), f"Coefficient magnitude must not exceed {MAX_COEFF}.")
        if abs(self.lhs_coefficients[0]) < 1e-15:
            _raise_validation(("lhs_coefficients", 0), "Leading coefficient a_n must be non-zero.")

        order = len(self.lhs_coefficients) - 1
        if self.initial_conditions is not None:
            if len(self.initial_conditions) != order:
                _raise_validation(
                    ("initial_conditions",),
                    f"Expected {order} initial condition(s) for order-{order} ODE, got {len(self.initial_conditions)}.",
                )
            for idx, v in enumerate(self.initial_conditions):
                if not math.isfinite(v):
                    _raise_validation(("initial_conditions", idx), "Initial conditions must be finite.")
        return self


class TextOdeInput(BaseModel):
    kind: Literal["text"] = "text"
    equation: str
    initial_conditions: Optional[List[float]] = None

    @model_validator(mode="after")
    def validate_text_ode(self) -> "TextOdeInput":
        try:
            _, order, _ = _parse_and_validate_text_ode(self.equation)
        except ExpressionLimitError as exc:
            _raise_limit(("equation",), str(exc))
        except ExpressionValidationError as exc:
            _raise_validation(("equation",), str(exc))

        if self.initial_conditions is not None:
            if len(self.initial_conditions) != order:
                _raise_validation(
                    ("initial_conditions",),
                    f"Expected {order} initial condition(s) for order-{order} ODE, got {len(self.initial_conditions)}.",
                )
            for idx, v in enumerate(self.initial_conditions):
                if not math.isfinite(v):
                    _raise_validation(("initial_conditions", idx), "Initial conditions must be finite.")
        return self


OdeInput = Annotated[
    Union[LinearOdeInput, TextOdeInput],
    Field(discriminator="kind"),
]


class DifferentialEquationRequest(BaseModel):
    solution_type: Literal["symbolic", "numerical"] = "symbolic"
    ode: OdeInput
    t_start: float = 0.0
    t_end: Optional[float] = None
    num_points: int = 500

    @model_validator(mode="after")
    def validate_request(self) -> "DifferentialEquationRequest":
        if not math.isfinite(self.t_start):
            _raise_validation(("t_start",), "t_start must be finite.")
        if self.t_end is not None:
            if not math.isfinite(self.t_end):
                _raise_validation(("t_end",), "t_end must be finite.")
            if self.t_end <= self.t_start:
                _raise_validation(("t_end",), "t_end must be strictly greater than t_start.")
            if self.t_end - self.t_start > MAX_TIME_SPAN:
                _raise_limit(("t_end",), f"Time span must not exceed {MAX_TIME_SPAN} seconds.")
        if self.num_points < MIN_POINTS or self.num_points > MAX_POINTS:
            _raise_limit(
                ("num_points",),
                f"num_points must be between {MIN_POINTS} and {MAX_POINTS}.",
            )
        return self


class DifferentialEquationResults(BaseModel):
    solution_type_requested: Literal["symbolic", "numerical"]
    solution_type_actual: Literal["symbolic", "numerical"]
    order: int
    ode_expression: SymbolicExpression
    symbolic_solution: Optional[SymbolicExpression] = None
    characteristic_roots: List[ComplexNumber]
    t_start: float
    t_end: float
    num_points: int
    range_source: Literal["user", "time_constant_estimate", "default_fixed"]
    final_value_in_window: Optional[float] = None
    peak_magnitude: Optional[float] = None
    peak_at: Optional[float] = None


class DifferentialEquationResponse(ResponseEnvelope[DifferentialEquationResults]):
    pass
