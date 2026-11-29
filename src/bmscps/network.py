"""Loss/latency simulation with explicit original sample timestamps.

No packet is returned before its scheduled arrival. Callers can use the
source step to distinguish delayed telemetry from a current observation.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

import numpy as np


@dataclass(frozen=True)
class NetworkConfig:
    packet_loss_probability: float = 0.02
    latency_steps: int = 1
    random_seed: int = 7


def validate_network(cfg: NetworkConfig) -> None:
    p = cfg.packet_loss_probability
    if (isinstance(p, bool) or not isinstance(p, (int, float))
            or not isfinite(p) or not 0 <= p <= 1):
        raise ValueError("packet_loss_probability must be finite and between 0 and 1")
    if isinstance(cfg.latency_steps, bool) or not isinstance(cfg.latency_steps, int) or cfg.latency_steps < 0:
        raise ValueError("latency_steps must be a nonnegative integer")
    if isinstance(cfg.random_seed, bool) or not isinstance(cfg.random_seed, int) or cfg.random_seed < 0:
        raise ValueError("random_seed must be a nonnegative integer")


class NetworkChannel:
    def __init__(self, config: NetworkConfig):
        validate_network(config)
        self.config = config
        self.rng = np.random.default_rng(config.random_seed)
        self.queue: list[tuple[int, int, dict[str, float]]] = []

    def send(self, step: int, packet: dict[str, float]) -> None:
        if isinstance(step, bool) or not isinstance(step, int) or step < 0:
            raise ValueError("send step must be a nonnegative integer")
        if self.rng.random() < self.config.packet_loss_probability:
            return
        self.queue.append((step + self.config.latency_steps, step, dict(packet)))

    def receive_with_timestamp(self, step: int) -> tuple[int, dict[str, float]] | None:
        """Deliver one arrived packet, retaining its original measurement step."""
        if isinstance(step, bool) or not isinstance(step, int) or step < 0:
            raise ValueError("receive step must be a nonnegative integer")
        for i, (arrival, sent_step, packet) in enumerate(self.queue):
            if arrival <= step:
                self.queue.pop(i)
                return sent_step, packet
        return None

    def receive(self, step: int) -> dict[str, float] | None:
        """Backward-compatible packet-only delivery API."""
        received = self.receive_with_timestamp(step)
        return received[1] if received is not None else None
