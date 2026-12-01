import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import scipy.signal as sig
import control

from backend.app.core.control_engine import StateSpaceInput, TransferFunctionInput
from backend.app.core.errors import CalculatorException
from backend.app.core.expressions import parse_time_expression


def _sanitize_float(val: Any) -> Optional[float]:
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
    for idx, c in enumerate(coeffs):
        if abs(float(c)) >= 1e-12:
            return len(coeffs) - 1 - idx
    return 0


def _build_simulation_system(
    sys_input: Dict[str, Any],
    loop_mode: str,
) -> Tuple[Any, bool, Optional[float], bool]:
    """
    Constructs a python-control LTI system (StateSpace or TransferFunction)
    without stripping state-space modes so initial_state applies accurately.
    Returns (sys_sim, is_discrete, dt, is_improper).
    """
    sys_type = sys_input.get("type", "tf")
    raw_dt = sys_input.get("dt")
    dt = float(raw_dt) if (raw_dt is not None and float(raw_dt) > 0) else None
    is_discrete = dt is not None
    ctrl_dt = dt if is_discrete else 0

    if sys_type == "tf":
        parsed = TransferFunctionInput(**sys_input)
        num = [float(x) for x in parsed.numerator]
        den = [float(x) for x in parsed.denominator]
        sys_raw = control.TransferFunction(num, den, dt=ctrl_dt)
        if loop_mode == "unity_closed_loop":
            try:
                sys_sim = control.feedback(sys_raw, 1)
            except Exception as exc:
                raise CalculatorException(
                    code="VALIDATION_ERROR",
                    message=f"Unity feedback closed-loop construction failed: {exc}",
                    status_code=422,
                ) from exc
            num_eff = [float(x) for x in np.asarray(sys_sim.num[0][0], dtype=float)]
            den_eff = [float(x) for x in np.asarray(sys_sim.den[0][0], dtype=float)]
            is_improper = _effective_degree(num_eff) > _effective_degree(den_eff)
        else:
            sys_sim = sys_raw
            is_improper = _effective_degree(num) > _effective_degree(den)
        return sys_sim, is_discrete, dt, is_improper

    parsed_ss = StateSpaceInput(**sys_input)
    A = np.array(parsed_ss.A, dtype=float)
    B = np.array(parsed_ss.B, dtype=float)
    C = np.array(parsed_ss.C, dtype=float)
    D = np.array(parsed_ss.D, dtype=float)
    sys_raw = control.StateSpace(A, B, C, D, dt=ctrl_dt)

    if loop_mode == "unity_closed_loop":
        if abs(1.0 + float(D[0, 0])) < 1e-12:
            raise CalculatorException(
                code="VALIDATION_ERROR",
                message="Unity feedback creates an algebraic loop (1 + D = 0).",
                status_code=422,
            )
        sys_sim = control.feedback(sys_raw, 1)
    else:
        sys_sim = sys_raw

    return sys_sim, is_discrete, dt, False


def _choose_default_t_end(sys_sim: Any, is_discrete: bool, dt: Optional[float], t0: float) -> float:
    """Determines a sensible simulation end time from system poles or step_response."""
    try:
        resp = control.step_response(sys_sim)
        t_auto = float(resp.time[-1])
        if math.isfinite(t_auto) and t_auto > t0:
            if is_discrete and dt is not None:
                max_span = dt * 500.0
                min_span = dt * 25.0
                span = min(max(t_auto - t0, min_span), max_span)
                return t0 + span
            return min(max(t_auto, t0 + 1.0), t0 + 100.0)
    except Exception:
        pass
    if is_discrete and dt is not None:
        return t0 + dt * 50.0
    return t0 + 10.0


def _compute_step_metrics(
    t: np.ndarray,
    y: np.ndarray,
    amplitude: float,
    y_ss_analytical: Optional[float],
    is_stable: bool,
    warnings: List[Dict[str, str]],
) -> Dict[str, Optional[float]]:
    metrics: Dict[str, Optional[float]] = {
        "rise_time": None,
        "settling_time": None,
        "peak_time": None,
        "peak_value": None,
        "overshoot_pct": None,
        "steady_state_value": None,
        "steady_state_error": None,
    }
    if len(t) == 0 or len(y) == 0:
        return metrics

    if not is_stable or y_ss_analytical is None:
        # Still report peak within simulated horizon
        idx_abs = int(np.argmax(np.abs(y)))
        metrics["peak_time"] = _sanitize_float(t[idx_abs])
        metrics["peak_value"] = _sanitize_float(y[idx_abs])
        return metrics

    y_ss = float(y_ss_analytical)
    metrics["steady_state_value"] = _sanitize_float(y_ss)
    metrics["steady_state_error"] = _sanitize_float(amplitude - y_ss)

    # Peak in direction of steady-state response
    if y_ss >= 0:
        idx_peak = int(np.argmax(y))
    else:
        idx_peak = int(np.argmin(y))
    y_peak = float(y[idx_peak])
    metrics["peak_time"] = _sanitize_float(t[idx_peak])
    metrics["peak_value"] = _sanitize_float(y_peak)

    # Percentage overshoot
    if abs(y_ss) > 1e-12:
        rel_os = (y_peak - y_ss) / y_ss
        metrics["overshoot_pct"] = _sanitize_float(max(0.0, rel_os * 100.0))

        # Rise time (10% to 90% of steady-state value)
        y_norm = (y - y[0]) / (y_ss - y[0]) if abs(y_ss - y[0]) > 1e-12 else y / y_ss
        idx_10 = np.where(y_norm >= 0.1)[0]
        idx_90 = np.where(y_norm >= 0.9)[0]
        if len(idx_10) > 0 and len(idx_90) > 0:
            i10, i90 = int(idx_10[0]), int(idx_90[0])
            if i10 > 0 and abs(y_norm[i10] - y_norm[i10 - 1]) > 1e-12:
                frac10 = (0.1 - y_norm[i10 - 1]) / (y_norm[i10] - y_norm[i10 - 1])
                t10 = float(t[i10 - 1] + frac10 * (t[i10] - t[i10 - 1]))
            else:
                t10 = float(t[i10])

            if i90 > 0 and abs(y_norm[i90] - y_norm[i90 - 1]) > 1e-12:
                frac90 = (0.9 - y_norm[i90 - 1]) / (y_norm[i90] - y_norm[i90 - 1])
                t90 = float(t[i90 - 1] + frac90 * (t[i90] - t[i90 - 1]))
            else:
                t90 = float(t[i90])

            metrics["rise_time"] = _sanitize_float(max(0.0, t90 - t10))

        # Settling time (2% band around y_ss)
        band = 0.02 * max(abs(y_ss), 1e-9)
        outside = np.where(np.abs(y - y_ss) > band)[0]
        if len(outside) == 0:
            metrics["settling_time"] = _sanitize_float(t[0])
        elif int(outside[-1]) < len(y) - 1:
            metrics["settling_time"] = _sanitize_float(t[int(outside[-1]) + 1])
        else:
            metrics["settling_time"] = None
            warnings.append({
                "code": "NOT_SETTLED_WITHIN_HORIZON",
                "message": "System response did not settle within 2% of steady state before the simulation end time.",
            })

    return metrics


def compute_time_domain(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core mathematical logic for Time-Domain Response simulation.
    Runs inside the worker process.
    """
    sys_input = payload.get("system")
    loop_mode = payload.get("loop_mode", "open_loop")
    input_signal = payload.get("input_signal") or {"type": "step", "amplitude": 1.0}
    input_type = input_signal.get("type", "step")
    initial_state = payload.get("initial_state")
    t_start = payload.get("t_start")
    t_end = payload.get("t_end")
    num_points = payload.get("num_points")

    sys_sim, is_discrete, dt, is_improper = _build_simulation_system(sys_input, loop_mode)
    domain = "discrete" if is_discrete else "continuous"
    warnings: List[Dict[str, str]] = []

    # Stability check
    poles = np.asarray(sys_sim.poles(), dtype=complex)
    if is_discrete:
        has_unstable = bool(np.any(np.abs(poles) > 1.0 + 1e-6))
        has_boundary = bool(np.any(np.abs(np.abs(poles) - 1.0) <= 1e-6))
    else:
        has_unstable = bool(np.any(np.real(poles) > 1e-6))
        has_boundary = bool(np.any(np.abs(np.real(poles)) <= 1e-6))

    is_stable = not has_unstable and not has_boundary

    if has_unstable:
        warnings.append({
            "code": "SYSTEM_UNSTABLE",
            "message": "Simulated system is unstable; response diverges over time and steady-state metrics are undefined.",
        })
    elif has_boundary:
        warnings.append({
            "code": "MARGINALLY_STABLE_SYSTEM",
            "message": "Simulated system has pole(s) on the stability boundary (integrator or undamped oscillatory mode).",
        })

    if is_improper:
        warnings.append({
            "code": "IMPROPER_TRANSFER_FUNCTION",
            "message": "Transfer function is improper (numerator degree exceeds denominator degree) and cannot be causally simulated in the time domain.",
        })
        return {
            "results": {
                "domain": domain,
                "dt": dt,
                "loop_mode": loop_mode,
                "input_type": input_type,
                "is_stable": is_stable,
                "time_range": {"start": 0.0, "end": 0.0, "num_points": 0},
                "metrics": {
                    "rise_time": None,
                    "settling_time": None,
                    "peak_time": None,
                    "peak_value": None,
                    "overshoot_pct": None,
                    "steady_state_value": None,
                    "steady_state_error": None,
                },
                "expression_parsed": None,
            },
            "plots": [
                {
                    "id": "time-response",
                    "type": "time_response",
                    "title": "Time-Domain Response",
                    "data": {
                        "domain": domain,
                        "dt": dt,
                        "time": [],
                        "response": [],
                        "input": [],
                    },
                }
            ],
            "tables": [],
            "warnings": warnings,
        }

    # Build time grid
    t0 = float(t_start) if t_start is not None else 0.0
    t1 = float(t_end) if t_end is not None else _choose_default_t_end(sys_sim, is_discrete, dt, t0)

    if is_discrete and dt is not None:
        # Discrete grid at exact sample steps k * dt
        n_steps = int(math.floor((t1 - t0) / dt)) + 1
        n_steps = max(2, min(n_steps, 5000))
        T = t0 + np.arange(n_steps, dtype=float) * dt
        t1 = float(T[-1])
    else:
        n_pts = int(num_points) if num_points is not None else 500
        T = np.linspace(t0, t1, n_pts)

    X0 = np.array(initial_state, dtype=float) if initial_state is not None else 0.0
    expression_parsed: Optional[Dict[str, str]] = None

    # Simulate response
    u_plot: List[Optional[float]] = []
    if input_type == "step":
        amp = float(input_signal.get("amplitude", 1.0))
        U = np.full_like(T, amp, dtype=float)
        if initial_state is None and t0 == 0.0:
            resp = control.step_response(sys_sim, T=T)
            y = np.squeeze(resp.outputs) * amp
        else:
            resp = control.forced_response(sys_sim, T=T, U=U, X0=X0)
            y = np.squeeze(resp.outputs)
        u_plot = [_sanitize_float(v) for v in U]

    elif input_type == "impulse":
        amp = float(input_signal.get("amplitude", 1.0))
        resp_imp = control.impulse_response(sys_sim, T=T)
        y = np.squeeze(resp_imp.outputs) * amp
        if initial_state is not None:
            resp_ic = control.initial_response(sys_sim, T=T, X0=X0)
            y = y + np.squeeze(resp_ic.outputs)
        u_plot = [None] * len(T)

    elif input_type == "ramp":
        slope = float(input_signal.get("slope", 1.0))
        U = slope * T
        resp = control.forced_response(sys_sim, T=T, U=U, X0=X0)
        y = np.squeeze(resp.outputs)
        u_plot = [_sanitize_float(v) for v in U]

    elif input_type == "sine":
        amp = float(input_signal.get("amplitude", 1.0))
        freq = float(input_signal.get("frequency_rad", 1.0))
        phase_rad = math.radians(float(input_signal.get("phase_deg", 0.0)))
        U = amp * np.sin(freq * T + phase_rad)
        resp = control.forced_response(sys_sim, T=T, U=U, X0=X0)
        y = np.squeeze(resp.outputs)
        u_plot = [_sanitize_float(v) for v in U]

    elif input_type == "square":
        amp = float(input_signal.get("amplitude", 1.0))
        freq = float(input_signal.get("frequency_rad", 1.0))
        duty = float(input_signal.get("duty_cycle", 0.5))
        U = amp * sig.square(freq * T, duty=duty)
        resp = control.forced_response(sys_sim, T=T, U=U, X0=X0)
        y = np.squeeze(resp.outputs)
        u_plot = [_sanitize_float(v) for v in U]

    elif input_type == "expression":
        expr_str = input_signal.get("expression", "")
        parsed = parse_time_expression(expr_str, allow_k=is_discrete)
        expression_parsed = {"text": parsed.text, "latex": parsed.latex}
        k_arr = np.round((T - t0) / dt) if (is_discrete and dt is not None) else None
        dt_step = dt if (is_discrete and dt is not None) else (float(T[1] - T[0]) if len(T) > 1 else 0.01)
        U = parsed.evaluator(T, k_arr, dt_step)
        if parsed.used_impulse:
            warnings.append({
                "code": "IMPULSE_NUMERICAL_APPROXIMATION",
                "message": "Dirac impulse in custom expression is approximated numerically as a narrow unit-area pulse.",
            })
        resp = control.forced_response(sys_sim, T=T, U=U, X0=X0)
        y = np.squeeze(resp.outputs)
        u_plot = [_sanitize_float(v) for v in U]

    else:
        raise CalculatorException(
            code="VALIDATION_ERROR",
            message=f"Unsupported input_signal type: '{input_type}'.",
            status_code=422,
        )

    y_arr = np.asarray(y, dtype=float)

    # Compute performance metrics
    if input_type == "step":
        amp = float(input_signal.get("amplitude", 1.0))
        y_ss_analytical: Optional[float] = None
        if is_stable:
            try:
                dc = float(np.real(sys_sim.dcgain()))
                if math.isfinite(dc):
                    y_ss_analytical = dc * amp
            except Exception:
                y_ss_analytical = None
        metrics = _compute_step_metrics(
            t=T,
            y=y_arr,
            amplitude=amp,
            y_ss_analytical=y_ss_analytical,
            is_stable=is_stable,
            warnings=warnings,
        )
    elif input_type == "impulse":
        idx_abs = int(np.argmax(np.abs(y_arr))) if len(y_arr) > 0 else 0
        peak_val = float(y_arr[idx_abs]) if len(y_arr) > 0 else None
        settling_time = None
        if is_stable and peak_val is not None and abs(peak_val) > 1e-12:
            band = 0.02 * abs(peak_val)
            outside = np.where(np.abs(y_arr) > band)[0]
            if len(outside) == 0:
                settling_time = _sanitize_float(T[0])
            elif int(outside[-1]) < len(y_arr) - 1:
                settling_time = _sanitize_float(T[int(outside[-1]) + 1])
        metrics = {
            "rise_time": None,
            "settling_time": settling_time,
            "peak_time": _sanitize_float(T[idx_abs]) if len(T) > 0 else None,
            "peak_value": _sanitize_float(peak_val),
            "overshoot_pct": None,
            "steady_state_value": 0.0 if is_stable else None,
            "steady_state_error": None,
        }
    else:
        idx_abs = int(np.argmax(np.abs(y_arr))) if len(y_arr) > 0 else 0
        metrics = {
            "rise_time": None,
            "settling_time": None,
            "peak_time": _sanitize_float(T[idx_abs]) if len(T) > 0 else None,
            "peak_value": _sanitize_float(y_arr[idx_abs]) if len(y_arr) > 0 else None,
            "overshoot_pct": None,
            "steady_state_value": None,
            "steady_state_error": None,
        }
        # For stable ramp with unit DC gain, compute finite velocity error if converged
        if input_type == "ramp" and is_stable and len(y_arr) >= 5:
            try:
                dc = float(np.real(sys_sim.dcgain()))
                if abs(dc - 1.0) < 1e-5:
                    err_end = float(U[-1] - y_arr[-1])
                    err_prev = float(U[-2] - y_arr[-2])
                    if abs(err_end - err_prev) < 1e-3 * max(1.0, abs(err_end)):
                        metrics["steady_state_error"] = _sanitize_float(err_end)
            except Exception:
                pass

    time_list = [float(x) for x in T]
    resp_list = [_sanitize_float(v) for v in y_arr]

    return {
        "results": {
            "domain": domain,
            "dt": dt,
            "loop_mode": loop_mode,
            "input_type": input_type,
            "is_stable": is_stable,
            "time_range": {
                "start": float(T[0]) if len(T) > 0 else t0,
                "end": float(T[-1]) if len(T) > 0 else t1,
                "num_points": len(T),
            },
            "metrics": metrics,
            "expression_parsed": expression_parsed,
        },
        "plots": [
            {
                "id": "time-response",
                "type": "time_response",
                "title": "Time-Domain Response",
                "data": {
                    "domain": domain,
                    "dt": dt,
                    "time": time_list,
                    "response": resp_list,
                    "input": u_plot,
                },
            }
        ],
        "tables": [],
        "warnings": warnings,
    }
