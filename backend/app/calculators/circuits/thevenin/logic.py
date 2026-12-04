import cmath
import math
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from backend.app.calculators.circuits.thevenin.schemas import TheveninRequest
from backend.app.core.circuits.mna import (
    MNASingularError,
    _element_impedance,
    solve_circuit_mna,
    zero_impedance_check,
)
from backend.app.core.errors import CODE_VALIDATION_ERROR, CalculatorException


def _clean_float(val: float) -> float:
    return 0.0 if abs(val) < 1e-12 else float(val)


def _fmt_num(val: float) -> str:
    v = _clean_float(val)
    if v == 0.0:
        return "0"
    return f"{v:.4g}"


def _format_complex_latex(c: complex, is_ac: bool, unit: str) -> str:
    re = _clean_float(c.real)
    im = _clean_float(c.imag)
    mag = _clean_float(abs(c))
    ang = 0.0 if mag == 0.0 else _clean_float(math.degrees(cmath.phase(c)))

    if abs(im) < 1e-11:
        rect_str = f"{_fmt_num(re)}"
    elif abs(re) < 1e-11:
        sign = "" if im >= 0 else "-"
        rect_str = f"{sign}j{_fmt_num(abs(im))}"
    else:
        op = "+" if im >= 0 else "-"
        rect_str = f"{_fmt_num(re)} {op} j{_fmt_num(abs(im))}"

    unit_tex = rf"\,\text{{{unit}}}" if unit else ""
    if is_ac and mag > 0.0:
        return rf"{rect_str}{unit_tex} \; ({_fmt_num(mag)} \angle {_fmt_num(ang)}^\circ{unit_tex})"
    return f"{rect_str}{unit_tex}"


def _to_phasor_dict(c: complex, is_ac: bool, unit: str) -> Dict[str, Any]:
    re = _clean_float(c.real)
    im = _clean_float(c.imag)
    mag = _clean_float(abs(complex(re, im)))
    ang = 0.0 if mag == 0.0 else _clean_float(math.degrees(cmath.phase(complex(re, im))))
    return {
        "rect": {"re": re, "im": im},
        "polar": {"magnitude": mag, "angle_deg": ang},
        "latex": _format_complex_latex(complex(re, im), is_ac, unit),
    }


def compute_thevenin(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes Thevenin equivalent voltage, impedance, Norton current, maximum power
    transfer parameters, optional load analysis, and P(R_L)/|V_L|(R_L) sweep plot.
    """
    req = TheveninRequest.model_validate(payload)
    netlist = req.netlist.model_dump()
    mode = netlist["mode"]
    is_ac = mode == "ac"
    freq_hz = netlist.get("frequency_hz")
    omega = 2.0 * math.pi * float(freq_hz) if is_ac and freq_hz is not None else 0.0

    elements: List[Dict[str, Any]] = netlist["elements"]
    load_element_id = req.load_element_id
    exclude_ids: Set[str] = {load_element_id} if load_element_id is not None else set()

    load_el: Optional[Dict[str, Any]] = None
    if load_element_id is not None:
        load_el = next(el for el in elements if el["id"] == load_element_id)
        t_pos, t_neg = load_el["node_p"], load_el["node_n"]
    else:
        assert req.terminal_nodes is not None
        t_pos, t_neg = req.terminal_nodes

    warnings: List[Dict[str, str]] = []
    max_cond = 1.0

    # 1. Open-circuit voltage V_th = V(t_pos) - V(t_neg)
    try:
        oc_res = solve_circuit_mna(netlist, exclude_ids=exclude_ids, zero_independent=False)
    except MNASingularError as exc:
        raise CalculatorException(
            code=CODE_VALIDATION_ERROR,
            message=f"Open-circuit network is singular: {exc}",
            status_code=422,
        ) from exc

    max_cond = max(max_cond, oc_res.cond_number)
    v_th_c = zero_impedance_check(oc_res.node_voltages[t_pos] - oc_res.node_voltages[t_neg])

    # 2. Equivalent impedance Z_th with independent sources zeroed
    is_open_circuit = False
    is_short_circuit = False
    z_th_c: Optional[complex] = None

    try:
        z_res = solve_circuit_mna(
            netlist,
            exclude_ids=exclude_ids,
            zero_independent=True,
            port_current_injection=(t_pos, t_neg, 1.0 + 0j),
        )
        max_cond = max(max_cond, z_res.cond_number)
        z_cand = zero_impedance_check(z_res.node_voltages[t_pos] - z_res.node_voltages[t_neg])
        z_th_c = z_cand
        if abs(z_th_c) < 1e-12:
            is_short_circuit = True
            z_th_c = 0j
    except MNASingularError:
        # 1A injection failed -> likely an open-circuit port (Z_th -> inf). Verify with 1V test source.
        try:
            zv_res = solve_circuit_mna(
                netlist,
                exclude_ids=exclude_ids,
                zero_independent=True,
                port_voltage_source=(t_pos, t_neg, 1.0 + 0j),
            )
            max_cond = max(max_cond, zv_res.cond_number)
            # Current delivered by test voltage source INTO t_pos is -I_branch
            i_port = -zv_res.branch_currents["__port_test_voltage__"]
            if abs(i_port) < 1e-12:
                is_open_circuit = True
                z_th_c = None
            else:
                z_th_c = zero_impedance_check((1.0 + 0j) / i_port)
                if abs(z_th_c) < 1e-12:
                    is_short_circuit = True
                    z_th_c = 0j
        except MNASingularError as exc:
            raise CalculatorException(
                code=CODE_VALIDATION_ERROR,
                message=f"Could not determine Thevenin impedance at ({t_pos}, {t_neg}): {exc}",
                status_code=422,
            ) from exc

    if max_cond > 1e10:
        warnings.append(
            {
                "code": "CONDITION_NUMBER_HIGH",
                "message": (
                    f"MNA system matrix is ill-conditioned (cond = {max_cond:.2e}); "
                    "results may suffer from floating-point precision loss."
                ),
            }
        )

    if is_open_circuit:
        warnings.append(
            {
                "code": "INFINITE_IMPEDANCE_OPEN_CIRCUIT",
                "message": (
                    f"Terminals ({t_pos}, {t_neg}) exhibit infinite Thevenin impedance (open circuit); "
                    "Norton current is 0 A."
                ),
            }
        )
    elif is_short_circuit:
        warnings.append(
            {
                "code": "ZERO_IMPEDANCE_SHORT_CIRCUIT",
                "message": (
                    f"Terminals ({t_pos}, {t_neg}) exhibit zero Thevenin impedance (ideal voltage source / short); "
                    "Norton current is undefined."
                ),
            }
        )
    elif z_th_c is not None and z_th_c.real < -1e-9:
        warnings.append(
            {
                "code": "NEGATIVE_EQUIVALENT_RESISTANCE",
                "message": (
                    f"Active dependent sources produced negative real equivalent resistance "
                    f"(R_th = {z_th_c.real:.4g} Ω)."
                ),
            }
        )

    # 3. Norton current & Max Power Transfer
    norton_dict: Optional[Dict[str, Any]] = None
    r_th_ohm: Optional[float] = None
    x_th_ohm: Optional[float] = None

    if is_open_circuit:
        norton_dict = _to_phasor_dict(0j, is_ac, "A")
        max_power = {
            "achievable": False,
            "reason": "Maximum power transfer is undefined for an open-circuit port (Z_th = ∞).",
            "optimal_load_impedance": None,
            "max_power_w": None,
        }
    elif is_short_circuit:
        r_th_ohm = 0.0
        x_th_ohm = 0.0
        norton_dict = None
        max_power = {
            "achievable": False,
            "reason": "Maximum finite power transfer is undefined for a zero-impedance port (Z_th = 0).",
            "optimal_load_impedance": None,
            "max_power_w": None,
        }
    else:
        assert z_th_c is not None
        r_th_ohm = _clean_float(z_th_c.real)
        x_th_ohm = _clean_float(z_th_c.imag)
        i_n_c = zero_impedance_check(v_th_c / z_th_c)
        norton_dict = _to_phasor_dict(i_n_c, is_ac, "A")

        if r_th_ohm > 1e-12:
            z_opt = complex(r_th_ohm, -x_th_ohm)
            p_max = (abs(v_th_c) ** 2) / (4.0 * r_th_ohm)
            max_power = {
                "achievable": True,
                "reason": None,
                "optimal_load_impedance": _to_phasor_dict(z_opt, is_ac, "Ω"),
                "max_power_w": float(p_max),
            }
        else:
            reason = (
                "Maximum finite power transfer requires strictly positive Thevenin resistance (R_th > 0)."
                if r_th_ohm >= 0
                else "Maximum passive power transfer is unbounded when R_th < 0."
            )
            max_power = {
                "achievable": False,
                "reason": reason,
                "optimal_load_impedance": None,
                "max_power_w": None,
            }

    # 4. Optional Load Analysis when load_element_id was supplied
    load_analysis: Optional[Dict[str, Any]] = None
    load_z_c: Optional[complex] = None
    if load_el is not None:
        try:
            full_res = solve_circuit_mna(netlist, exclude_ids=set(), zero_independent=False)
        except MNASingularError as exc:
            raise CalculatorException(
                code=CODE_VALIDATION_ERROR,
                message=f"Full circuit including load '{load_el['id']}' is singular: {exc}",
                status_code=422,
            ) from exc

        load_z_c = _element_impedance(load_el, is_ac, omega)
        v_load = zero_impedance_check(
            full_res.node_voltages[t_pos] - full_res.node_voltages[t_neg]
        )
        i_load = zero_impedance_check(full_res.branch_currents[load_el["id"]])
        s_load = v_load * i_load.conjugate()
        p_load = _clean_float(s_load.real)
        q_load = 0.0 if not is_ac else _clean_float(s_load.imag)
        s_mag = _clean_float(abs(v_load) * abs(i_load))

        eff_pct: Optional[float] = None
        if (
            r_th_ohm is not None
            and r_th_ohm >= 0.0
            and load_z_c is not None
            and load_z_c.real >= 0.0
            and (r_th_ohm + load_z_c.real) > 1e-12
        ):
            eff_pct = float((load_z_c.real / (r_th_ohm + load_z_c.real)) * 100.0)

        load_analysis = {
            "load_element_id": load_el["id"],
            "load_impedance": (
                _to_phasor_dict(zero_impedance_check(load_z_c), is_ac, "Ω")
                if load_z_c is not None
                else None
            ),
            "load_voltage": _to_phasor_dict(v_load, is_ac, "V"),
            "load_current": _to_phasor_dict(i_load, is_ac, "A"),
            "load_active_power_w": p_load,
            "load_reactive_power_var": q_load,
            "load_apparent_power_va": s_mag,
            "efficiency_pct": eff_pct,
        }

    # 5. Build characteristic sweep plot for P(R_L) and |V_L|(R_L) when finite positive R_th
    plots: List[Dict[str, Any]] = []
    if (
        not is_open_circuit
        and not is_short_circuit
        and z_th_c is not None
        and r_th_ohm is not None
        and r_th_ohm > 1e-12
    ):
        z_mag = abs(z_th_c)
        r_min = max(0.05 * z_mag, 1e-6)
        r_max = 5.0 * z_mag
        grid = np.linspace(r_min, r_max, 120)
        if not np.any(np.isclose(grid, z_mag, rtol=1e-6)):
            grid = np.sort(np.append(grid, z_mag))

        v_mag = abs(v_th_c)
        rl_list = [float(r) for r in grid]
        power_list: List[float] = []
        v_load_list: List[float] = []
        for rl in rl_list:
            denom_sq = (r_th_ohm + rl) ** 2 + (x_th_ohm or 0.0) ** 2
            denom = math.sqrt(denom_sq)
            i_mag = v_mag / denom
            power_list.append(float((i_mag ** 2) * rl))
            v_load_list.append(float(i_mag * rl))

        peak_denom_sq = (r_th_ohm + z_mag) ** 2 + (x_th_ohm or 0.0) ** 2
        peak_p = float((v_mag ** 2) * z_mag / peak_denom_sq)

        op_rl: Optional[float] = None
        op_p: Optional[float] = None
        op_v: Optional[float] = None
        if (
            load_analysis is not None
            and load_z_c is not None
            and abs(load_z_c.imag) < 1e-9
            and load_z_c.real > 0.0
        ):
            op_rl = float(load_z_c.real)
            op_p = float(load_analysis["load_active_power_w"])
            op_v = float(load_analysis["load_voltage"]["polar"]["magnitude"])

        plots.append(
            {
                "id": "thevenin_characteristic",
                "type": "line",
                "title": f"Resistive Load Sweep across ({t_pos}, {t_neg})",
                "data": {
                    "rl_values": rl_list,
                    "power_w": power_list,
                    "voltage_mag_v": v_load_list,
                    "peak_rl_ohm": float(z_mag),
                    "peak_power_w": peak_p,
                    "operating_rl_ohm": op_rl,
                    "operating_power_w": op_p,
                    "operating_voltage_mag_v": op_v,
                    "is_ac": is_ac,
                },
            }
        )

    # 6. Summary table & LaTeX expression
    v_th_dict = _to_phasor_dict(v_th_c, is_ac, "V")
    z_th_dict = _to_phasor_dict(z_th_c, is_ac, "Ω") if z_th_c is not None else None

    if z_th_dict is not None:
        eq_latex = rf"V_{{\text{{th}}}} = {v_th_dict['latex']}, \quad Z_{{\text{{th}}}} = {z_th_dict['latex']}"
    else:
        eq_latex = rf"V_{{\text{{th}}}} = {v_th_dict['latex']}, \quad Z_{{\text{{th}}}} = \infty"

    rows: List[Dict[str, Any]] = [
        {
            "parameter": "Thevenin Voltage (V_th)",
            "value": v_th_dict["latex"],
            "unit": "V (RMS)" if is_ac else "V",
            "notes": f"Open-circuit potential V({t_pos}) - V({t_neg})",
        },
        {
            "parameter": "Thevenin Impedance (Z_th)",
            "value": "∞" if is_open_circuit else (z_th_dict["latex"] if z_th_dict else "0"),
            "unit": "Ω",
            "notes": (
                "Open circuit between terminals"
                if is_open_circuit
                else (
                    "Ideal short / voltage source across terminals"
                    if is_short_circuit
                    else f"Test excitation with independent sources deactivated ({freq_hz} Hz)"
                    if is_ac
                    else "Test excitation with independent sources deactivated (DC)"
                )
            ),
        },
        {
            "parameter": "Norton Current (I_N)",
            "value": "∞" if is_short_circuit else (norton_dict["latex"] if norton_dict else "0"),
            "unit": "A (RMS)" if is_ac else "A",
            "notes": "I_N = V_th / Z_th",
        },
        {
            "parameter": "Maximum Power Transfer (P_max)",
            "value": f"{max_power['max_power_w']:.4g}" if max_power["achievable"] else "N/A",
            "unit": "W",
            "notes": (
                f"Optimal load Z_L = Z_th* = {max_power['optimal_load_impedance']['latex']}"
                if max_power["achievable"] and max_power["optimal_load_impedance"]
                else (max_power["reason"] or "")
            ),
        },
    ]

    if load_analysis is not None:
        rows.extend(
            [
                {
                    "parameter": f"Load Voltage ({load_analysis['load_element_id']})",
                    "value": load_analysis["load_voltage"]["latex"],
                    "unit": "V (RMS)" if is_ac else "V",
                    "notes": "Terminal voltage with load connected",
                },
                {
                    "parameter": f"Load Current ({load_analysis['load_element_id']})",
                    "value": load_analysis["load_current"]["latex"],
                    "unit": "A (RMS)" if is_ac else "A",
                    "notes": f"Current flowing {t_pos} → {t_neg}",
                },
                {
                    "parameter": f"Load Power ({load_analysis['load_element_id']})",
                    "value": f"{load_analysis['load_active_power_w']:.4g}",
                    "unit": "W",
                    "notes": (
                        f"Q = {load_analysis['load_reactive_power_var']:.4g} var, "
                        f"|S| = {load_analysis['load_apparent_power_va']:.4g} VA"
                        if is_ac
                        else f"Efficiency η = {load_analysis['efficiency_pct']:.2f}%"
                        if load_analysis["efficiency_pct"] is not None
                        else "DC power dissipated in load"
                    ),
                },
            ]
        )

    tables = [
        {
            "id": "thevenin-parameters",
            "title": "Thevenin Equivalent Parameters",
            "columns": [
                {"key": "parameter", "label": "Parameter"},
                {"key": "value", "label": "Value"},
                {"key": "unit", "label": "Unit"},
                {"key": "notes", "label": "Notes"},
            ],
            "rows": rows,
        }
    ]

    steps = [
        f"Identified port terminals ({t_pos}, {t_neg})"
        + (f" by removing load element '{load_element_id}'." if load_element_id else "."),
        f"Solved open-circuit MNA system in {mode.upper()} mode"
        + (f" at f = {freq_hz:g} Hz" if is_ac and freq_hz else "")
        + f" to find V_th = {v_th_dict['polar']['magnitude']:.4g} ∠ {v_th_dict['polar']['angle_deg']:.2f}° V.",
        "Deactivated all independent voltage/current sources (retaining dependent sources) and applied unit test excitation to determine Z_th."
        + (
            " Port acts as an open circuit (Z_th = ∞)."
            if is_open_circuit
            else (
                " Port acts as an ideal short circuit (Z_th = 0 Ω)."
                if is_short_circuit
                else f" Found Z_th = {z_th_dict['rect']['re']:.4g} + j{z_th_dict['rect']['im']:.4g} Ω."
                if z_th_dict
                else ""
            )
        ),
    ]
    if max_power["achievable"] and max_power["max_power_w"] is not None:
        steps.append(
            f"Conjugate maximum power match Z_L = Z_th* yields P_max = {max_power['max_power_w']:.4g} W."
        )
    if load_analysis is not None:
        steps.append(
            f"Evaluated connected load '{load_analysis['load_element_id']}': "
            f"P_L = {load_analysis['load_active_power_w']:.4g} W."
        )

    results = {
        "mode": mode,
        "frequency_hz": freq_hz,
        "terminals": [t_pos, t_neg],
        "load_element_id": load_element_id,
        "v_th": v_th_dict,
        "z_th": z_th_dict,
        "norton_current": norton_dict,
        "r_th_ohm": r_th_ohm,
        "x_th_ohm": x_th_ohm,
        "is_open_circuit": is_open_circuit,
        "is_short_circuit": is_short_circuit,
        "max_power_transfer": max_power,
        "load_analysis": load_analysis,
        "equivalent_expression_latex": eq_latex,
        "steps": steps,
    }

    return {
        "results": results,
        "plots": plots,
        "tables": tables,
        "warnings": warnings,
    }
