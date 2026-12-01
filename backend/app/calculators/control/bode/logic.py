import math
from typing import Any, Dict, List, Optional
import numpy as np
import control

from backend.app.core.control_engine import (
    count_open_loop_rhp_poles,
    create_control_system,
    detect_ss_hidden_modes,
    extract_poles_and_zeros,
    has_imaginary_axis_poles,
)


def _sanitize_float(val: Any) -> Optional[float]:
    """Sanitizes floats, replacing nan/inf with None per contract §3.5."""
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def _calculate_bandwidth(cl_tf: control.TransferFunction, omega_grid: np.ndarray) -> Optional[float]:
    """
    Calculates the -3 dB bandwidth frequency of the closed-loop system.
    Determines where closed-loop magnitude drops by 3 dB (factor of 1/sqrt(2))
    relative to DC/low-frequency gain.
    """
    try:
        resp = control.frequency_response(cl_tf, omega=omega_grid)
        mag = np.squeeze(resp.magnitude)
        if len(mag) == 0:
            return None

        # Low frequency reference (DC gain)
        dc_mag = mag[0]
        if dc_mag <= 1e-9:
            # If bandpass or differentiator, use peak magnitude as reference
            dc_mag = np.max(mag)
        if dc_mag <= 1e-9:
            return None

        threshold = dc_mag / np.sqrt(2.0)

        # Find first point where magnitude drops below threshold
        indices = np.where(mag <= threshold)[0]
        if len(indices) == 0:
            return None

        idx = indices[0]
        if idx == 0:
            return float(omega_grid[0])

        # Linear interpolation between idx - 1 and idx on log frequency
        w0, w1 = omega_grid[idx - 1], omega_grid[idx]
        m0, m1 = mag[idx - 1], mag[idx]
        if abs(m1 - m0) < 1e-12:
            return float(w0)

        fraction = (threshold - m0) / (m1 - m0)
        bw_log = np.log10(w0) + fraction * (np.log10(w1) - np.log10(w0))
        return float(10.0 ** bw_log)
    except Exception:
        return None


def compute_bode(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core mathematical logic for Bode plot calculation.
    Runs inside the worker process.
    """
    sys_input = payload.get("system")
    tf = create_control_system(sys_input)

    # 1. Poles, zeros, and open-loop RHP pole count
    poles, zeros = extract_poles_and_zeros(tf)
    p_rhp = count_open_loop_rhp_poles(tf)
    has_j_poles = has_imaginary_axis_poles(tf)

    # Check for hidden modes if system was state-space
    hidden_modes = detect_ss_hidden_modes(sys_input, tf)

    # 2. Closed-loop stability
    cl_tf = control.feedback(tf, 1)
    cl_poles = cl_tf.poles()
    is_discrete = tf.dt is not None and tf.dt > 0
    if is_discrete:
        is_stable = bool(np.all(np.abs(cl_poles) < 1.0 - 1e-7))
    else:
        is_stable = bool(np.all(np.real(cl_poles) < -1e-7))

    # 3. Determine frequency evaluation grid
    omega_start = payload.get("omega_start")
    omega_end = payload.get("omega_end")
    num_points = payload.get("num_points", 1000)

    # If discrete, Nyquist frequency is pi / dt
    w_nyquist = (np.pi / tf.dt) if is_discrete else None

    if omega_start is not None and omega_end is not None:
        w_start = max(float(omega_start), 1e-6)
        w_end = float(omega_end)
        if is_discrete and w_nyquist is not None:
            w_end = min(w_end, w_nyquist * 0.999)
        w_eval = np.geomspace(w_start, w_end, num_points)
    elif omega_start is not None:
        w_start = max(float(omega_start), 1e-6)
        w_end = (w_nyquist * 0.999) if (is_discrete and w_nyquist) else max(w_start * 1000.0, 100.0)
        w_eval = np.geomspace(w_start, w_end, num_points)
    elif omega_end is not None:
        w_end = float(omega_end)
        if is_discrete and w_nyquist is not None:
            w_end = min(w_end, w_nyquist * 0.999)
        w_start = min(w_end * 1e-3, 1e-3)
        w_eval = np.geomspace(w_start, w_end, num_points)
    else:
        # Automatic range selection via python-control
        auto_resp = control.frequency_response(tf)
        w_auto = auto_resp.omega
        w_start = float(w_auto[0])
        w_end = float(w_auto[-1])
        if is_discrete and w_nyquist is not None:
            w_end = min(w_end, w_nyquist * 0.999)
        w_eval = np.geomspace(w_start, w_end, num_points)

    # 4. Compute frequency response
    resp = control.frequency_response(tf, omega=w_eval)
    w_points = resp.omega
    mag_linear = np.squeeze(resp.magnitude)
    phase_rad = np.squeeze(resp.phase)

    # Magnitude in dB
    # Avoid log of zero
    mag_db = 20.0 * np.log10(np.maximum(mag_linear, 1e-12))

    # Phase in degrees with unwrapping to avoid artificial +/-180 jumps
    unwrapped_phase_deg = np.degrees(np.unwrap(phase_rad))

    plot_freq: List[Optional[float]] = [_sanitize_float(w) for w in w_points]
    plot_mag: List[Optional[float]] = [_sanitize_float(m) for m in mag_db]
    plot_phase: List[Optional[float]] = [_sanitize_float(p) for p in unwrapped_phase_deg]

    # 5. Stability margins (Gain Margin, Phase Margin, Crossovers)
    gain_margin_db: Optional[float] = None
    gain_margin_freq: Optional[float] = None
    phase_margin_deg: Optional[float] = None
    phase_margin_freq: Optional[float] = None

    warnings: List[Dict[str, str]] = []

    try:
        gm, pm, wcg, wcp = control.margin(tf)

        if gm is not None and not math.isinf(gm) and not math.isnan(gm) and gm > 0:
            gain_margin_db = float(20.0 * np.log10(gm))
            gain_margin_freq = _sanitize_float(wcg)
        else:
            warnings.append({
                "code": "INFINITE_GAIN_MARGIN",
                "message": "Phase does not cross -180 degrees; gain margin is infinite.",
            })

        if pm is not None and not math.isinf(pm) and not math.isnan(pm):
            phase_margin_deg = float(pm)
            phase_margin_freq = _sanitize_float(wcp)
        else:
            warnings.append({
                "code": "INFINITE_PHASE_MARGIN",
                "message": "Gain does not cross 0 dB (unity gain); phase margin is undefined.",
            })
    except Exception:
        pass

    # 6. Bandwidth calculation
    bandwidth_freq = _calculate_bandwidth(cl_tf, w_eval)

    # 7. Additional standard warnings
    if has_j_poles:
        warnings.append({
            "code": "IMAGINARY_AXIS_POLE",
            "message": "System has open-loop pole(s) on the stability boundary (imaginary axis or unit circle).",
        })

    if p_rhp > 0:
        warnings.append({
            "code": "OPEN_LOOP_UNSTABLE",
            "message": f"System has {p_rhp} open-loop pole(s) in the right-half plane.",
        })

    if hidden_modes:
        formatted_modes = [
            f"{m['re']:+.3f}{m['im']:+.3f}j" if abs(m['im']) > 1e-6 else f"{m['re']:+.3f}"
            for m in hidden_modes
        ]
        warnings.append({
            "code": "HIDDEN_MODES_CANCELLED",
            "message": f"State-space system contains {len(hidden_modes)} hidden mode(s) cancelled in transfer function: {', '.join(formatted_modes)}.",
        })

    results = {
        "gain_margin_db": _sanitize_float(gain_margin_db),
        "gain_margin_freq": gain_margin_freq,
        "phase_margin_deg": _sanitize_float(phase_margin_deg),
        "phase_margin_freq": phase_margin_freq,
        "bandwidth_freq": _sanitize_float(bandwidth_freq),
        "is_stable": is_stable,
        "poles": poles,
        "zeros": zeros,
    }

    plot_data = {
        "frequency": plot_freq,
        "magnitude_db": plot_mag,
        "phase_deg": plot_phase,
    }

    return {
        "results": results,
        "plots": [
            {
                "id": "bode",
                "type": "bode",
                "title": "Bode Plot",
                "data": plot_data,
            }
        ],
        "tables": [],
        "warnings": warnings,
    }

