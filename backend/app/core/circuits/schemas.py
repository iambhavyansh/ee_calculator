import math
from typing import Dict, List, Literal, Optional, Set, Tuple, Union
from pydantic import BaseModel, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

from backend.app.core.schemas import ComplexNumber

MAX_CIRCUIT_ELEMENTS = 50
MAX_CIRCUIT_NODES = 30
MAX_FREQ_HZ = 1e9
MAX_PARAM_MAG = 1e12

ElementType = Literal[
    "resistor",
    "capacitor",
    "inductor",
    "impedance",
    "voltage_source",
    "current_source",
    "vcvs",
    "vccs",
    "ccvs",
    "cccs",
]

PASSIVE_ELEMENT_TYPES: Set[str] = {"resistor", "capacitor", "inductor", "impedance"}
INDEPENDENT_SOURCE_TYPES: Set[str] = {"voltage_source", "current_source"}
DEPENDENT_VOLTAGE_CTRL_TYPES: Set[str] = {"vcvs", "vccs"}
DEPENDENT_CURRENT_CTRL_TYPES: Set[str] = {"ccvs", "cccs"}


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


def normalize_node_name(raw: str) -> str:
    """Normalizes ground aliases ('0', 'gnd', 'GND') to '0'; strips whitespace."""
    cleaned = raw.strip()
    if cleaned.lower() in ("0", "gnd", "ground"):
        return "0"
    return cleaned


class PolarComplex(BaseModel):
    magnitude: float
    angle_deg: float


class CircuitElement(BaseModel):
    id: str
    type: ElementType
    node_p: str
    node_n: str
    value: Optional[float] = None
    phase_deg: float = 0.0
    impedance: Optional[ComplexNumber] = None
    ctrl_p: Optional[str] = None
    ctrl_n: Optional[str] = None
    ctrl_element_id: Optional[str] = None
    gain: Optional[float] = None

    @model_validator(mode="after")
    def validate_element(self) -> "CircuitElement":
        self.id = self.id.strip()
        if not self.id:
            _raise_validation(("id",), "Element id cannot be empty.")

        self.node_p = normalize_node_name(self.node_p)
        self.node_n = normalize_node_name(self.node_n)
        if not self.node_p or not self.node_n:
            _raise_validation(("node_p",), "Node labels cannot be empty.")
        if self.node_p == self.node_n:
            _raise_validation(
                ("node_n",),
                f"Element '{self.id}' cannot have both terminals connected to node '{self.node_p}'.",
            )

        if not math.isfinite(self.phase_deg):
            _raise_validation(("phase_deg",), "phase_deg must be finite.")

        if self.type in ("resistor", "capacitor", "inductor"):
            if self.value is None or not math.isfinite(self.value) or self.value <= 0:
                _raise_validation(
                    ("value",),
                    f"{self.type} '{self.id}' requires a strictly positive finite value.",
                )
            if self.value > MAX_PARAM_MAG:
                _raise_limit(("value",), f"Element '{self.id}' value must not exceed {MAX_PARAM_MAG}.")

        elif self.type == "impedance":
            if self.impedance is None:
                _raise_validation(("impedance",), f"Impedance element '{self.id}' requires 'impedance'.")
            if not math.isfinite(self.impedance.re) or not math.isfinite(self.impedance.im):
                _raise_validation(("impedance",), "Impedance components must be finite.")
            if abs(self.impedance.re) > MAX_PARAM_MAG or abs(self.impedance.im) > MAX_PARAM_MAG:
                _raise_limit(("impedance",), f"Impedance magnitude must not exceed {MAX_PARAM_MAG}.")
            if self.impedance.re < 0:
                _raise_validation(("impedance", "re"), "Passive impedance resistance part must be >= 0.")

        elif self.type in INDEPENDENT_SOURCE_TYPES:
            if self.value is None or not math.isfinite(self.value):
                _raise_validation(("value",), f"Source '{self.id}' requires a finite numeric value.")
            if abs(self.value) > MAX_PARAM_MAG:
                _raise_limit(("value",), f"Source '{self.id}' value must not exceed {MAX_PARAM_MAG}.")

        elif self.type in DEPENDENT_VOLTAGE_CTRL_TYPES:
            if not self.ctrl_p or not self.ctrl_n:
                _raise_validation(
                    ("ctrl_p",),
                    f"{self.type.upper()} '{self.id}' requires controlling nodes ctrl_p and ctrl_n.",
                )
            self.ctrl_p = normalize_node_name(self.ctrl_p)
            self.ctrl_n = normalize_node_name(self.ctrl_n)
            if self.gain is None or not math.isfinite(self.gain):
                _raise_validation(("gain",), f"{self.type.upper()} '{self.id}' requires a finite gain.")
            if abs(self.gain) > MAX_PARAM_MAG:
                _raise_limit(("gain",), f"Gain magnitude must not exceed {MAX_PARAM_MAG}.")

        elif self.type in DEPENDENT_CURRENT_CTRL_TYPES:
            if not self.ctrl_element_id or not self.ctrl_element_id.strip():
                _raise_validation(
                    ("ctrl_element_id",),
                    f"{self.type.upper()} '{self.id}' requires ctrl_element_id.",
                )
            self.ctrl_element_id = self.ctrl_element_id.strip()
            if self.ctrl_element_id == self.id:
                _raise_validation(
                    ("ctrl_element_id",),
                    f"Dependent source '{self.id}' cannot reference itself as controlling element.",
                )
            if self.gain is None or not math.isfinite(self.gain):
                _raise_validation(("gain",), f"{self.type.upper()} '{self.id}' requires a finite gain.")
            if abs(self.gain) > MAX_PARAM_MAG:
                _raise_limit(("gain",), f"Gain magnitude must not exceed {MAX_PARAM_MAG}.")

        return self


class CircuitNetlist(BaseModel):
    mode: Literal["dc", "ac"] = "dc"
    frequency_hz: Optional[float] = None
    elements: List[CircuitElement]

    @model_validator(mode="after")
    def validate_netlist(self) -> "CircuitNetlist":
        if self.mode == "ac":
            if self.frequency_hz is None or not math.isfinite(self.frequency_hz) or self.frequency_hz <= 0:
                _raise_validation(
                    ("frequency_hz",),
                    "AC mode requires a strictly positive finite frequency_hz.",
                )
            if self.frequency_hz > MAX_FREQ_HZ:
                _raise_limit(("frequency_hz",), f"frequency_hz must not exceed {MAX_FREQ_HZ} Hz.")
        else:
            if self.frequency_hz is not None:
                if not math.isfinite(self.frequency_hz) or self.frequency_hz < 0:
                    _raise_validation(("frequency_hz",), "frequency_hz must be finite and >= 0.")

        if not self.elements:
            _raise_validation(("elements",), "Circuit netlist must contain at least 1 element.")
        if len(self.elements) > MAX_CIRCUIT_ELEMENTS:
            _raise_limit(
                ("elements",),
                f"Circuit netlist must not exceed {MAX_CIRCUIT_ELEMENTS} elements.",
            )

        id_map: Dict[str, int] = {}
        nodes: Set[str] = set()
        for idx, el in enumerate(self.elements):
            if el.id in id_map:
                _raise_validation(("elements", idx, "id"), f"Duplicate element ID '{el.id}'.")
            id_map[el.id] = idx
            nodes.add(el.node_p)
            nodes.add(el.node_n)
            if el.ctrl_p:
                nodes.add(el.ctrl_p)
            if el.ctrl_n:
                nodes.add(el.ctrl_n)

        if "0" not in nodes:
            _raise_validation(
                ("elements",),
                "Circuit netlist must include reserved ground node '0' (or 'gnd').",
            )

        non_ground_nodes = {n for n in nodes if n != "0"}
        if len(non_ground_nodes) > MAX_CIRCUIT_NODES:
            _raise_limit(
                ("elements",),
                f"Circuit netlist exceeds maximum of {MAX_CIRCUIT_NODES} non-ground nodes.",
            )

        # Verify controlling elements exist and reject cyclic CCxS self-chains if trivial
        for idx, el in enumerate(self.elements):
            if el.ctrl_element_id is not None and el.ctrl_element_id not in id_map:
                _raise_validation(
                    ("elements", idx, "ctrl_element_id"),
                    f"Controlling element '{el.ctrl_element_id}' referenced by '{el.id}' does not exist.",
                )

        return self
