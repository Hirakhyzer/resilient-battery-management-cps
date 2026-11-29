"""Reduced-order lithium-ion battery plant model for CPS simulation.

The equations are intentionally compact and intended for software experiments,
state-estimation studies, and fault-injection research. They are not a cell-safety
model and must not be used to set real charging limits.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from numbers import Real


def _finite_real(value: float, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite real number")
    try:
        if not math.isfinite(value):
            raise ValueError(f"{name} must be a finite real number")
    except (OverflowError, TypeError) as exc:
        raise ValueError(f"{name} must be a finite real number") from exc


@dataclass(frozen=True)
class BatteryParams:
    capacity_ah: float = 2.5
    nominal_voltage_v: float = 3.7
    internal_resistance_ohm: float = 0.055
    rc_resistance_ohm: float = 0.018
    rc_capacitance_f: float = 2400.0
    thermal_capacity_j_k: float = 520.0
    thermal_resistance_k_w: float = 5.0
    ambient_temperature_c: float = 25.0
    initial_soc: float = 0.80
    initial_temperature_c: float = 25.0

    def __post_init__(self) -> None:
        _validate_params(self)


@dataclass
class BatteryState:
    soc: float
    v_rc: float
    temperature_c: float

    def __post_init__(self) -> None:
        for name in ("soc", "v_rc", "temperature_c"):
            _finite_real(getattr(self, name), name)
        if not 0.0 <= self.soc <= 1.0:
            raise ValueError("soc must be between 0 and 1")


def initial_state(params: BatteryParams) -> BatteryState:
    _validate_params(params)
    return BatteryState(params.initial_soc, 0.0, params.initial_temperature_c)


def _validate_params(p: BatteryParams) -> None:
    positive = (
        "capacity_ah", "nominal_voltage_v", "internal_resistance_ohm",
        "rc_resistance_ohm", "rc_capacitance_f", "thermal_capacity_j_k",
        "thermal_resistance_k_w",
    )
    for name in positive:
        value = getattr(p, name)
        _finite_real(value, name)
        if value <= 0:
            raise ValueError(f"{name} must be positive")
    for name in ("ambient_temperature_c", "initial_temperature_c", "initial_soc"):
        _finite_real(getattr(p, name), name)
    if not 0.0 <= p.initial_soc <= 1.0:
        raise ValueError("initial_soc must be between 0 and 1")


def open_circuit_voltage_v(soc: float) -> float:
    """Smooth illustrative OCV curve for normalized SOC in [0, 1]."""
    _finite_real(soc, "soc")
    s = min(1.0, max(0.0, soc))
    return 3.0 + 1.15 * s + 0.05 * math.tanh(8.0 * (s - 0.5))


def terminal_voltage_v(params: BatteryParams, state: BatteryState, current_a: float) -> float:
    """Terminal voltage. Positive current means discharge."""
    _validate_params(params)
    _finite_real(current_a, "current_a")
    value = open_circuit_voltage_v(state.soc) - state.v_rc - current_a * params.internal_resistance_ohm
    _finite_real(value, "terminal voltage")
    return value


def step_battery(
    params: BatteryParams,
    state: BatteryState,
    current_a: float,
    cooling_power_w: float,
    dt_s: float,
) -> BatteryState:
    """Advance the battery plant by one Euler step.

    Positive current discharges the cell. Cooling power is an abstract non-negative
    heat-removal command used only in simulation.
    """
    _validate_params(params)
    for name, value in (
        ("current_a", current_a),
        ("cooling_power_w", cooling_power_w),
        ("dt_s", dt_s),
    ):
        _finite_real(value, name)
    if dt_s <= 0:
        raise ValueError("dt_s must be positive")
    if cooling_power_w < 0:
        raise ValueError("cooling_power_w must be non-negative")

    dsoc = -(current_a * dt_s) / (params.capacity_ah * 3600.0)
    soc = min(1.0, max(0.0, state.soc + dsoc))

    tau_rc = params.rc_resistance_ohm * params.rc_capacitance_f
    dvrc = (-state.v_rc + current_a * params.rc_resistance_ohm) * dt_s / tau_rc
    v_rc = state.v_rc + dvrc

    joule_heat_w = (current_a ** 2) * params.internal_resistance_ohm
    passive_heat_w = (state.temperature_c - params.ambient_temperature_c) / params.thermal_resistance_k_w
    dtemp = (joule_heat_w - passive_heat_w - cooling_power_w) * dt_s / params.thermal_capacity_j_k
    temperature_c = state.temperature_c + dtemp
    return BatteryState(soc=soc, v_rc=v_rc, temperature_c=temperature_c)
