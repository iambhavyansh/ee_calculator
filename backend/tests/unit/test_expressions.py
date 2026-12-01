import numpy as np
import pytest
from backend.app.core.expressions import (
    ExpressionLimitError,
    ExpressionValidationError,
    parse_time_expression,
)


def test_expression_basic_math_and_functions():
    parsed = parse_time_expression("2*sin(pi*t) + exp(-t)*u(t) + sinc(t)")
    t = np.array([0.0, 0.5, 1.0])
    vals = parsed.evaluator(t, None, 0.01)
    assert pytest.approx(vals[0], abs=1e-6) == 2.0 * 0.0 + 1.0 + 1.0
    assert pytest.approx(vals[1], abs=1e-6) == 2.0 + np.exp(-0.5) + np.sin(0.5) / 0.5


def test_expression_discrete_k_alias():
    parsed = parse_time_expression("0.5^k + ramp(t)", allow_k=True)
    t = np.array([0.0, 0.1, 0.2])
    k = np.array([0.0, 1.0, 2.0])
    vals = parsed.evaluator(t, k, 0.1)
    assert pytest.approx(vals[0], abs=1e-6) == 1.0
    assert pytest.approx(vals[1], abs=1e-6) == 0.6
    assert pytest.approx(vals[2], abs=1e-6) == 0.45


def test_expression_rejects_scientific_notation_and_2e3_trap():
    for bad in ["1e-6 * t", "2.5E3", "2e3", "sin(1e2*t)"]:
        with pytest.raises(ExpressionValidationError):
            parse_time_expression(bad)

    # Explicit multiplication 2*e is valid
    valid = parse_time_expression("2*e")
    vals = valid.evaluator(np.array([0.0]), None, 0.01)
    assert pytest.approx(vals[0], abs=1e-6) == 2.0 * np.e


def test_expression_limits_length_depth_tokens():
    with pytest.raises(ExpressionLimitError):
        parse_time_expression("t + " * 200 + "1")

    nested = "(" * 25 + "t" + ")" * 25
    with pytest.raises(ExpressionLimitError):
        parse_time_expression(nested)

    many_tokens = " + ".join(["1"] * 160)  # > 300 tokens
    with pytest.raises(ExpressionLimitError):
        parse_time_expression(many_tokens)


def test_expression_rejects_unsafe_symbols():
    for bad in ["__import__('os')", "foo(t)", "t = 1", "lambda x: x"]:
        with pytest.raises(ExpressionValidationError):
            parse_time_expression(bad)

