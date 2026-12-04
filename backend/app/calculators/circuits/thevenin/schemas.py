from typing import Dict, List, Optional, Set, Tuple, Union
from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.circuits.schemas import (
    CircuitNetlist,
    PASSIVE_ELEMENT_TYPES,
    PolarComplex,
    normalize_node_name,
)
from backend.app.core.schemas import ComplexNumber, ResponseEnvelope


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


class TheveninRequest(BaseModel):
    netlist: CircuitNetlist
    terminal_nodes: Optional[Tuple[str, str]] = None
    load_element_id: Optional[str] = None

    @model_validator(mode="after")
    def validate_thevenin_terminals(self) -> "TheveninRequest":
        has_nodes = self.terminal_nodes is not None
        has_load = self.load_element_id is not None

        if has_nodes == has_load:
            loc = ("load_element_id",) if has_load else ("terminal_nodes",)
            _raise_validation(
                loc,
                "Provide exactly one of 'terminal_nodes' or 'load_element_id'.",
            )

        all_nodes: Set[str] = set()
        by_id: Dict[str, int] = {}
        for idx, el in enumerate(self.netlist.elements):
            by_id[el.id] = idx
            all_nodes.add(el.node_p)
            all_nodes.add(el.node_n)
            if el.ctrl_p:
                all_nodes.add(el.ctrl_p)
            if el.ctrl_n:
                all_nodes.add(el.ctrl_n)

        if self.terminal_nodes is not None:
            t_pos = normalize_node_name(self.terminal_nodes[0])
            t_neg = normalize_node_name(self.terminal_nodes[1])
            if not t_pos or not t_neg:
                _raise_validation(("terminal_nodes",), "Terminal node names must be non-empty.")
            if t_pos == t_neg:
                _raise_validation(("terminal_nodes",), "terminal_nodes must specify two distinct nodes.")
            if t_pos not in all_nodes:
                _raise_validation(
                    ("terminal_nodes", 0),
                    f"Terminal node '{t_pos}' does not appear in the circuit netlist.",
                )
            if t_neg not in all_nodes:
                _raise_validation(
                    ("terminal_nodes", 1),
                    f"Terminal node '{t_neg}' does not appear in the circuit netlist.",
                )
            self.terminal_nodes = (t_pos, t_neg)

        if self.load_element_id is not None:
            lid = self.load_element_id.strip()
            if not lid:
                _raise_validation(("load_element_id",), "load_element_id must be non-empty.")
            if lid not in by_id:
                _raise_validation(
                    ("load_element_id",),
                    f"Load element '{lid}' does not exist in netlist.",
                )
            load_el = self.netlist.elements[by_id[lid]]
            if load_el.type not in PASSIVE_ELEMENT_TYPES:
                _raise_validation(
                    ("load_element_id",),
                    f"Load element '{lid}' must be a passive element (resistor, capacitor, inductor, or impedance).",
                )
            for el in self.netlist.elements:
                if el.ctrl_element_id == lid:
                    _raise_validation(
                        ("load_element_id",),
                        f"Load element '{lid}' cannot be controlled by dependent source '{el.id}'.",
                    )
            remaining_nodes: Set[str] = set()
            for el in self.netlist.elements:
                if el.id == lid:
                    continue
                remaining_nodes.add(el.node_p)
                remaining_nodes.add(el.node_n)
                if el.ctrl_p:
                    remaining_nodes.add(el.ctrl_p)
                if el.ctrl_n:
                    remaining_nodes.add(el.ctrl_n)
            if not remaining_nodes:
                _raise_validation(
                    ("load_element_id",),
                    "Removing load_element_id leaves an empty circuit.",
                )
            if "0" not in remaining_nodes:
                _raise_validation(
                    ("load_element_id",),
                    "Removing load_element_id leaves the remaining circuit without ground reference '0'.",
                )
            self.load_element_id = lid

        return self


class ComplexPhasorValue(BaseModel):
    rect: ComplexNumber
    polar: PolarComplex
    latex: str


class MaxPowerTransferResult(BaseModel):
    achievable: bool
    reason: Optional[str] = None
    optimal_load_impedance: Optional[ComplexPhasorValue] = None
    max_power_w: Optional[float] = None


class LoadAnalysisResult(BaseModel):
    load_element_id: str
    load_impedance: Optional[ComplexPhasorValue] = None
    load_voltage: ComplexPhasorValue
    load_current: ComplexPhasorValue
    load_active_power_w: float
    load_reactive_power_var: float
    load_apparent_power_va: float
    efficiency_pct: Optional[float] = None


class TheveninResults(BaseModel):
    mode: str
    frequency_hz: Optional[float] = None
    terminals: Tuple[str, str]
    load_element_id: Optional[str] = None
    v_th: ComplexPhasorValue
    z_th: Optional[ComplexPhasorValue] = None
    norton_current: Optional[ComplexPhasorValue] = None
    r_th_ohm: Optional[float] = None
    x_th_ohm: Optional[float] = None
    is_open_circuit: bool
    is_short_circuit: bool
    max_power_transfer: MaxPowerTransferResult
    load_analysis: Optional[LoadAnalysisResult] = None
    equivalent_expression_latex: str
    steps: List[str] = Field(default_factory=list)


class TheveninResponse(ResponseEnvelope[TheveninResults]):
    pass
