"""Fault-aware supervisory controller for the simulated battery CPS."""
from __future__ import annotations
from dataclasses import dataclass
from .battery import _finite_real

NORMAL = 0
DERATE = 1
COOL = 2
SAFE_STOP = 3
STATE_NAMES = {NORMAL: "NORMAL", DERATE: "DERATE", COOL: "COOL", SAFE_STOP: "SAFE_STOP"}


@dataclass(frozen=True)
class ControllerConfig:
    warm_temperature_c: float = 32.0
    hot_temperature_c: float = 38.0
    max_temperature_c: float = 43.0
    nominal_current_a: float = 2.0
    derated_current_a: float = 1.0
    cooling_power_w: float = 1.5

    def __post_init__(self) -> None:
        for name in ("warm_temperature_c", "hot_temperature_c", "max_temperature_c",
                     "nominal_current_a", "derated_current_a", "cooling_power_w"):
            _finite_real(getattr(self, name), name)
        if not self.warm_temperature_c < self.hot_temperature_c < self.max_temperature_c:
            raise ValueError("controller temperature thresholds must be strictly increasing")
        if not 0 <= self.derated_current_a <= self.nominal_current_a:
            raise ValueError("controller currents must satisfy 0 <= derated <= nominal")
        if self.cooling_power_w < 0:
            raise ValueError("cooling_power_w must be nonnegative")


def control(measured_temp_c: float, anomaly: bool, cfg: ControllerConfig) -> tuple[int, float, float]:
    """Return state, current command, and abstract cooling command.

    SAFE_STOP is a simulation state only; it is not a real battery safety procedure.
    """
    _finite_real(measured_temp_c, "measured_temp_c")
    if not isinstance(anomaly, bool):
        raise ValueError("anomaly must be a boolean")
    if anomaly or measured_temp_c >= cfg.max_temperature_c:
        return SAFE_STOP, 0.0, cfg.cooling_power_w
    if measured_temp_c >= cfg.hot_temperature_c:
        return COOL, cfg.derated_current_a, cfg.cooling_power_w
    if measured_temp_c >= cfg.warm_temperature_c:
        return DERATE, cfg.derated_current_a, 0.0
    return NORMAL, cfg.nominal_current_a, 0.0
