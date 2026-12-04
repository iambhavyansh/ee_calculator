import cmath
from dataclasses import dataclass
import math
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
import numpy as np


class MNASingularError(Exception):
    """Raised when the circuit nodal matrix is singular or ill-conditioned."""


@dataclass
class CircuitSolveResult:
    node_voltages: Dict[str, complex]
    branch_currents: Dict[str, complex]
    cond_number: float


def _phasor(mag: float, phase_deg: float, is_ac: bool) -> complex:
    if not is_ac:
        return complex(float(mag), 0.0)
    return cmath.rect(float(mag), math.radians(float(phase_deg)))


def _element_impedance(el: Dict[str, Any], is_ac: bool, omega: float) -> Optional[complex]:
    """
    Returns complex impedance Z for passive elements, or None if open circuit in DC
    (e.g. capacitor in DC mode). Returns 0+0j for ideal DC inductor.
    """
    etype = el["type"]
    if etype == "resistor":
        return complex(float(el["value"]), 0.0)
    if etype == "capacitor":
        if not is_ac:
            return None  # Open circuit in DC
        cap = float(el["value"])
        return complex(0.0, -1.0 / (omega * cap))
    if etype == "inductor":
        if not is_ac:
            return complex(0.0, 0.0)  # Short circuit in DC
        ind = float(el["value"])
        return complex(0.0, omega * ind)
    if etype == "impedance":
        imp = el["impedance"]
        if not is_ac:
            return complex(float(imp["re"]), 0.0)
        return complex(float(imp["re"]), float(imp["im"]))
    return None


def solve_circuit_mna(
    netlist: Dict[str, Any],
    exclude_ids: Optional[Iterable[str]] = None,
    zero_independent: bool = False,
    port_current_injection: Optional[Tuple[str, str, complex]] = None,
    port_voltage_source: Optional[Tuple[str, str, complex]] = None,
) -> CircuitSolveResult:
    """
    Solves a DC or AC phasor linear circuit netlist using Modified Nodal Analysis (MNA).

    - Supports resistors, capacitors, inductors, explicit impedances, independent
      voltage/current sources, and all 4 dependent sources (VCVS, VCCS, CCVS, CCCS).
    - Branch current convention for every element: flows from node_p -> node_n.
    - Current source / VCCS / CCCS convention: current enters node_n and leaves node_p.
    - When zero_independent=True, independent voltage sources become 0 V shorts and
      independent current sources become 0 A opens while dependent sources remain active.
    """
    is_ac = netlist.get("mode", "dc") == "ac"
    freq = float(netlist.get("frequency_hz") or 0.0)
    omega = 2.0 * math.pi * freq if is_ac else 0.0

    excluded: Set[str] = set(exclude_ids or ())
    active_elements = [el for el in netlist["elements"] if el["id"] not in excluded]

    # Collect nodes (including optional port nodes if any)
    non_ground_nodes_set: Set[str] = set()
    for el in active_elements:
        for key in ("node_p", "node_n", "ctrl_p", "ctrl_n"):
            val = el.get(key)
            if val and val != "0":
                non_ground_nodes_set.add(val)
    if port_current_injection is not None:
        for n in port_current_injection[:2]:
            if n != "0":
                non_ground_nodes_set.add(n)
    if port_voltage_source is not None:
        for n in port_voltage_source[:2]:
            if n != "0":
                non_ground_nodes_set.add(n)

    non_ground_nodes = sorted(non_ground_nodes_set)
    node_idx: Dict[str, int] = {name: i for i, name in enumerate(non_ground_nodes)}
    num_nodes = len(non_ground_nodes)

    # Identify all elements whose branch current is an MNA extra unknown
    cc_ctrl_ids: Set[str] = {
        el["ctrl_element_id"]
        for el in active_elements
        if el["type"] in ("ccvs", "cccs") and el.get("ctrl_element_id")
    }

    branch_elements: List[Dict[str, Any]] = []
    branch_idx: Dict[str, int] = {}

    for el in active_elements:
        etype = el["type"]
        eid = el["id"]
        needs_branch = etype in ("voltage_source", "vcvs", "ccvs", "inductor")
        if not needs_branch and etype == "impedance":
            imp = _element_impedance(el, is_ac, omega)
            if imp is not None and abs(imp) < 1e-12:
                needs_branch = True
        if not needs_branch and eid in cc_ctrl_ids and etype in (
            "resistor",
            "capacitor",
            "inductor",
            "impedance",
            "vccs",
            "cccs",
        ):
            needs_branch = True

        if needs_branch:
            branch_idx[eid] = num_nodes + len(branch_elements)
            branch_elements.append(el)

    port_v_idx: Optional[int] = None
    total_unknowns = num_nodes + len(branch_elements)
    if port_voltage_source is not None:
        port_v_idx = total_unknowns
        total_unknowns += 1

    if total_unknowns == 0:
        return CircuitSolveResult(node_voltages={"0": 0j}, branch_currents={}, cond_number=1.0)

    A = np.zeros((total_unknowns, total_unknowns), dtype=complex)
    z = np.zeros(total_unknowns, dtype=complex)

    def _nidx(name: Optional[str]) -> Optional[int]:
        if not name or name == "0":
            return None
        return node_idx[name]

    # 1. Stamp conductances/admittances & dependent current sources without branch rows
    for el in active_elements:
        etype = el["type"]
        eid = el["id"]
        np_i = _nidx(el["node_p"])
        nn_i = _nidx(el["node_n"])

        if etype in ("resistor", "capacitor", "inductor", "impedance") and eid not in branch_idx:
            z_el = _element_impedance(el, is_ac, omega)
            if z_el is None:
                continue  # Open capacitor in DC
            y_el = 1.0 / z_el
            if np_i is not None:
                A[np_i, np_i] += y_el
            if nn_i is not None:
                A[nn_i, nn_i] += y_el
            if np_i is not None and nn_i is not None:
                A[np_i, nn_i] -= y_el
                A[nn_i, np_i] -= y_el

        elif etype == "current_source":
            if not zero_independent:
                i_src = _phasor(float(el["value"]), float(el.get("phase_deg", 0.0)), is_ac)
                # Current leaves node_p and enters node_n
                if np_i is not None:
                    z[np_i] -= i_src
                if nn_i is not None:
                    z[nn_i] += i_src

        elif etype == "vccs" and eid not in branch_idx:
            gm = complex(float(el["gain"]), 0.0)
            cp_i = _nidx(el["ctrl_p"])
            cn_i = _nidx(el["ctrl_n"])
            # Current leaves node_p (+gm*(Vcp - Vcn)) and enters node_n (-gm*(Vcp - Vcn))
            if np_i is not None:
                if cp_i is not None:
                    A[np_i, cp_i] += gm
                if cn_i is not None:
                    A[np_i, cn_i] -= gm
            if nn_i is not None:
                if cp_i is not None:
                    A[nn_i, cp_i] -= gm
                if cn_i is not None:
                    A[nn_i, cn_i] += gm

        elif etype == "cccs" and eid not in branch_idx:
            beta = complex(float(el["gain"]), 0.0)
            ctrl_id = el["ctrl_element_id"]
            if ctrl_id in branch_idx:
                b_ctrl = branch_idx[ctrl_id]
                if np_i is not None:
                    A[np_i, b_ctrl] += beta
                if nn_i is not None:
                    A[nn_i, b_ctrl] -= beta
            else:
                # Controlling element is an independent current source (known constant current)
                ctrl_el = next((c for c in active_elements if c["id"] == ctrl_id), None)
                if ctrl_el and ctrl_el["type"] == "current_source" and not zero_independent:
                    i_c = _phasor(float(ctrl_el["value"]), float(ctrl_el.get("phase_deg", 0.0)), is_ac)
                    if np_i is not None:
                        z[np_i] -= beta * i_c
                    if nn_i is not None:
                        z[nn_i] += beta * i_c

    # 2. Stamp branch-current elements
    for el in branch_elements:
        eid = el["id"]
        etype = el["type"]
        b_i = branch_idx[eid]
        np_i = _nidx(el["node_p"])
        nn_i = _nidx(el["node_n"])

        # KCL contribution (+I_b leaves node_p, enters node_n)
        if np_i is not None:
            A[np_i, b_i] += 1.0
            if etype not in ("vccs", "cccs"):
                A[b_i, np_i] += 1.0
        if nn_i is not None:
            A[nn_i, b_i] -= 1.0
            if etype not in ("vccs", "cccs"):
                A[b_i, nn_i] -= 1.0

        if etype == "voltage_source":
            if not zero_independent:
                z[b_i] = _phasor(float(el["value"]), float(el.get("phase_deg", 0.0)), is_ac)
        elif etype in ("resistor", "capacitor", "inductor", "impedance"):
            z_el = _element_impedance(el, is_ac, omega)
            if z_el is None:
                # Open DC capacitor tracked as ctrl branch: I_b = 0 -> override row cleanly
                if np_i is not None:
                    A[b_i, np_i] = 0.0
                if nn_i is not None:
                    A[b_i, nn_i] = 0.0
                A[b_i, b_i] = 1.0
            else:
                A[b_i, b_i] -= z_el
        elif etype == "vcvs":
            mu = complex(float(el["gain"]), 0.0)
            cp_i = _nidx(el["ctrl_p"])
            cn_i = _nidx(el["ctrl_n"])
            if cp_i is not None:
                A[b_i, cp_i] -= mu
            if cn_i is not None:
                A[b_i, cn_i] += mu
        elif etype == "ccvs":
            rm = complex(float(el["gain"]), 0.0)
            ctrl_id = el["ctrl_element_id"]
            if ctrl_id in branch_idx:
                A[b_i, branch_idx[ctrl_id]] -= rm
            else:
                ctrl_el = next((c for c in active_elements if c["id"] == ctrl_id), None)
                if ctrl_el and ctrl_el["type"] == "current_source" and not zero_independent:
                    i_c = _phasor(float(ctrl_el["value"]), float(ctrl_el.get("phase_deg", 0.0)), is_ac)
                    z[b_i] += rm * i_c
        elif etype == "vccs":
            # I_b - gm*(V_cp - V_cn) = 0
            A[b_i, b_i] = 1.0
            gm = complex(float(el["gain"]), 0.0)
            cp_i = _nidx(el["ctrl_p"])
            cn_i = _nidx(el["ctrl_n"])
            if cp_i is not None:
                A[b_i, cp_i] -= gm
            if cn_i is not None:
                A[b_i, cn_i] += gm
        elif etype == "cccs":
            # I_b - beta * I_ctrl = 0
            A[b_i, b_i] = 1.0
            beta = complex(float(el["gain"]), 0.0)
            ctrl_id = el["ctrl_element_id"]
            if ctrl_id in branch_idx:
                A[b_i, branch_idx[ctrl_id]] -= beta
            else:
                ctrl_el = next((c for c in active_elements if c["id"] == ctrl_id), None)
                if ctrl_el and ctrl_el["type"] == "current_source" and not zero_independent:
                    i_c = _phasor(float(ctrl_el["value"]), float(ctrl_el.get("phase_deg", 0.0)), is_ac)
                    z[b_i] += beta * i_c

    # 3. Optional port test injections
    if port_current_injection is not None:
        p_pos, p_neg, i_inj = port_current_injection
        pp_i = _nidx(p_pos)
        pn_i = _nidx(p_neg)
        # Positive test current enters p_pos (KCL sum of leaving currents -> -i_inj) and leaves p_neg
        if pp_i is not None:
            z[pp_i] += i_inj
        if pn_i is not None:
            z[pn_i] -= i_inj

    if port_voltage_source is not None and port_v_idx is not None:
        p_pos, p_neg, v_test = port_voltage_source
        pp_i = _nidx(p_pos)
        pn_i = _nidx(p_neg)
        if pp_i is not None:
            A[pp_i, port_v_idx] += 1.0
            A[port_v_idx, pp_i] += 1.0
        if pn_i is not None:
            A[pn_i, port_v_idx] -= 1.0
            A[port_v_idx, pn_i] -= 1.0
        z[port_v_idx] = v_test

    # Solve linear system
    try:
        cond = float(np.linalg.cond(A))
        if math.isnan(cond) or math.isinf(cond) or cond > 1e14:
            raise MNASingularError("Circuit matrix is singular or contains disconnected floating nodes.")
        sol = np.linalg.solve(A, z)
    except np.linalg.LinAlgError as exc:
        raise MNASingularError("Circuit matrix is singular.") from exc

    voltages: Dict[str, complex] = {"0": 0j}
    for name, idx in node_idx.items():
        voltages[name] = complex(sol[idx])

    currents: Dict[str, complex] = {}
    cccs_elements: List[Dict[str, Any]] = []
    for el in active_elements:
        eid = el["id"]
        etype = el["type"]
        if eid in branch_idx:
            currents[eid] = complex(sol[branch_idx[eid]])
        elif etype == "current_source":
            currents[eid] = (
                0j
                if zero_independent
                else _phasor(float(el["value"]), float(el.get("phase_deg", 0.0)), is_ac)
            )
        elif etype in ("resistor", "capacitor", "inductor", "impedance"):
            z_el = _element_impedance(el, is_ac, omega)
            if z_el is None:
                currents[eid] = 0j
            else:
                vp = voltages[el["node_p"]]
                vn = voltages[el["node_n"]]
                currents[eid] = (vp - vn) / z_el
        elif etype == "vccs":
            gm = float(el["gain"])
            currents[eid] = gm * (voltages[el["ctrl_p"]] - voltages[el["ctrl_n"]])
        elif etype == "cccs":
            cccs_elements.append(el)

    # Resolve CCCS currents in a second pass (supports any element ordering or chaining)
    for _ in range(max(1, len(cccs_elements))):
        for el in cccs_elements:
            beta = float(el["gain"])
            ctrl_id = el["ctrl_element_id"]
            currents[el["id"]] = beta * currents.get(ctrl_id, 0j)

    if port_v_idx is not None:
        currents["__port_test_voltage__"] = complex(sol[port_v_idx])

    return CircuitSolveResult(node_voltages=voltages, branch_currents=currents, cond_number=cond)


def zero_impedance_check(val: complex) -> complex:
    re = 0.0 if abs(val.real) < 1e-12 else float(val.real)
    im = 0.0 if abs(val.imag) < 1e-12 else float(val.imag)
    return complex(re, im)
