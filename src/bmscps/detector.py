"""Transparent residual-based anomaly detector."""
from __future__ import annotations
from dataclasses import dataclass
from .battery import _finite_real


@dataclass(frozen=True)
class DetectorConfig:
    voltage_threshold_v: float = 0.12
    temperature_threshold_c: float = 2.5
    soc_threshold: float = 0.06
    persistence_steps: int = 3

    def __post_init__(self) -> None:
        for name in ("voltage_threshold_v", "temperature_threshold_c", "soc_threshold"):
            value = getattr(self, name)
            _finite_real(value, name)
            if value <= 0:
                raise ValueError(f"{name} must be positive")
        if isinstance(self.persistence_steps, bool) or not isinstance(self.persistence_steps, int) or self.persistence_steps < 1:
            raise ValueError("persistence_steps must be a positive integer")


class ResidualDetector:
    def __init__(self, config: DetectorConfig):
        if min(config.voltage_threshold_v, config.temperature_threshold_c, config.soc_threshold) <= 0:
            raise ValueError("thresholds must be positive")
        if config.persistence_steps <= 0:
            raise ValueError("persistence_steps must be positive")
        self.config = config
        self._count = 0

    def reset(self) -> None:
        """Reset persistence on a telemetry outage."""
        self._count = 0

    def update(self, r: dict[str, float]) -> tuple[bool, float]:
        for name in ("voltage_v", "temperature_c", "soc"):
            _finite_real(r[name], name)
        score = max(
            abs(r["voltage_v"]) / self.config.voltage_threshold_v,
            abs(r["temperature_c"]) / self.config.temperature_threshold_c,
            abs(r["soc"]) / self.config.soc_threshold,
        )
        self._count = self._count + 1 if score >= 1.0 else 0
        return self._count >= self.config.persistence_steps, float(score)
