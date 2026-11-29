"""End-to-end resilient battery-management cyber-physical simulation."""
from __future__ import annotations
from dataclasses import dataclass
from math import isfinite
import numpy as np
from .attacks import AttackConfig, apply_attack
from .battery import BatteryParams, initial_state, step_battery, terminal_voltage_v
from .controller import SAFE_STOP, ControllerConfig, control
from .detector import DetectorConfig, ResidualDetector
from .network import NetworkChannel, NetworkConfig
from .twin import DigitalTwin, residuals


@dataclass(frozen=True)
class SimulationConfig:
    steps: int = 400
    dt_s: float = 1.0
    sensor_noise_std_v: float = 0.005
    sensor_noise_std_temp_c: float = 0.08
    sensor_noise_std_soc: float = 0.001
    random_seed: int = 11
    max_telemetry_age_steps: int = 3

    def __post_init__(self) -> None:
        for name in ("steps", "random_seed", "max_telemetry_age_steps"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < (1 if name == "steps" else 0):
                raise ValueError(f"{name} must be a nonnegative integer (steps must be positive)")
        for name in ("dt_s", "sensor_noise_std_v", "sensor_noise_std_temp_c", "sensor_noise_std_soc"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
                raise ValueError(f"{name} must be finite")
            if value <= 0 if name == "dt_s" else value < 0:
                raise ValueError(f"{name} must be positive for dt_s, nonnegative otherwise")
        if not isfinite(self.steps * self.dt_s):
            raise ValueError("simulation duration must be finite")


def run_simulation(
    battery: BatteryParams | None = None,
    sim: SimulationConfig | None = None,
    network: NetworkConfig | None = None,
    attack: AttackConfig | None = None,
    detector: DetectorConfig | None = None,
    controller: ControllerConfig | None = None,
) -> dict[str, np.ndarray]:
    p = battery or BatteryParams()
    scfg = sim or SimulationConfig()
    ncfg = network or NetworkConfig()
    acfg = attack or AttackConfig()
    dcfg = detector or DetectorConfig()
    ccfg = controller or ControllerConfig()
    if scfg.steps <= 0 or scfg.dt_s <= 0:
        raise ValueError("steps and dt_s must be positive")

    rng = np.random.default_rng(scfg.random_seed)
    plant = initial_state(p)
    twin = DigitalTwin.create(p)
    channel = NetworkChannel(ncfg)
    detector_obj = ResidualDetector(dcfg)

    keys = [
        "time_s", "true_soc", "measured_soc", "twin_soc", "true_temperature_c",
        "measured_temperature_c", "twin_temperature_c", "true_voltage_v", "measured_voltage_v",
        "twin_voltage_v", "current_command_a", "cooling_power_w", "residual_voltage_v",
        "residual_temperature_c", "residual_soc", "anomaly_score", "anomaly", "controller_state",
        "packet_received", "telemetry_valid", "telemetry_age_steps",
        "applied_current_a", "applied_cooling_power_w",
        "discharge_energy_wh", "cooling_heat_removed_wh",
    ]
    out = {k: np.zeros(scfg.steps, dtype=float) for k in keys}
    for key in ("measured_soc", "measured_temperature_c", "measured_voltage_v",
                "residual_soc", "residual_temperature_c", "residual_voltage_v",
                "anomaly_score", "telemetry_age_steps"):
        out[key].fill(np.nan)
    last_received: tuple[int, dict[str, float]] | None = None
    replay_buffer: dict[str, float] | None = None
    # Do not assume a working telemetry channel before first delivery.
    current_cmd = 0.0
    cooling_cmd = 0.0
    last_anomaly = False
    last_score = float("nan")

    for step in range(scfg.steps):
        # Commands decided at the previous step are applied to the plant now.
        applied_current, applied_cooling = current_cmd, cooling_cmd
        plant = step_battery(p, plant, applied_current, applied_cooling, scfg.dt_s)
        true_v = terminal_voltage_v(p, plant, applied_current)
        measured = {
            "soc": plant.soc + rng.normal(0.0, scfg.sensor_noise_std_soc),
            "temperature_c": plant.temperature_c + rng.normal(0.0, scfg.sensor_noise_std_temp_c),
            "voltage_v": true_v + rng.normal(0.0, scfg.sensor_noise_std_v),
        }
        if replay_buffer is None and step == max(0, acfg.start_step - 10):
            replay_buffer = dict(measured)
        channel.send(step, apply_attack(measured, step, acfg, replay_buffer))
        received = channel.receive_with_timestamp(step)
        packet_received = received is not None
        if received is not None:
            last_received = received

        predicted = twin.predict(applied_current, applied_cooling, scfg.dt_s)
        age = step - last_received[0] if last_received is not None else None
        telemetry_valid = age is not None and age <= scfg.max_telemetry_age_steps

        if telemetry_valid:
            cyber_measurement = last_received[1]
            r = residuals(cyber_measurement, predicted)
            # Reused stale data are not independent detector observations.
            if packet_received:
                last_anomaly, last_score = detector_obj.update(r)
            state_code, current_cmd, cooling_cmd = control(
                cyber_measurement["temperature_c"], last_anomaly, ccfg
            )
            out["measured_soc"][step] = cyber_measurement["soc"]
            out["measured_temperature_c"][step] = cyber_measurement["temperature_c"]
            out["measured_voltage_v"][step] = cyber_measurement["voltage_v"]
            out["residual_soc"][step] = r["soc"]
            out["residual_temperature_c"][step] = r["temperature_c"]
            out["residual_voltage_v"][step] = r["voltage_v"]
            out["anomaly_score"][step] = last_score
        else:
            # No valid network measurement: stop discharging rather than
            # bypassing packet loss/latency with the current raw sensor packet.
            detector_obj.reset()
            last_anomaly = False
            last_score = float("nan")
            state_code, current_cmd, cooling_cmd = SAFE_STOP, 0.0, ccfg.cooling_power_w

        out["time_s"][step] = (step + 1) * scfg.dt_s
        out["true_soc"][step] = plant.soc
        out["twin_soc"][step] = predicted["soc"]
        out["true_temperature_c"][step] = plant.temperature_c
        out["twin_temperature_c"][step] = predicted["temperature_c"]
        out["true_voltage_v"][step] = true_v
        out["twin_voltage_v"][step] = predicted["voltage_v"]
        # Historical command keys denote the NEXT step's requested action.
        out["current_command_a"][step] = current_cmd
        out["cooling_power_w"][step] = cooling_cmd
        out["applied_current_a"][step] = applied_current
        out["applied_cooling_power_w"][step] = applied_cooling
        # Synthetic discharge electrical energy and abstract removed thermal energy.
        out["discharge_energy_wh"][step] = max(0.0, true_v * applied_current) * scfg.dt_s / 3600.0
        out["cooling_heat_removed_wh"][step] = applied_cooling * scfg.dt_s / 3600.0
        out["anomaly"][step] = float(last_anomaly)
        out["anomaly_score"][step] = last_score
        out["controller_state"][step] = float(state_code)
        out["packet_received"][step] = float(packet_received)
        out["telemetry_valid"][step] = float(telemetry_valid)
        if age is not None:
            out["telemetry_age_steps"][step] = float(age)
    return out


def summarize(result: dict[str, np.ndarray]) -> dict[str, float | int | None]:
    """Return synthetic evaluation metrics without inventing missing telemetry."""
    anomaly = result["anomaly"].astype(bool)
    valid_scores = result["anomaly_score"][np.isfinite(result["anomaly_score"])]
    valid_ages = result["telemetry_age_steps"][result["telemetry_valid"].astype(bool)]
    return {
        "samples": int(len(result["time_s"])),
        "anomaly_samples": int(anomaly.sum()),
        "max_anomaly_score": float(np.max(valid_scores)) if len(valid_scores) else None,
        "max_true_temperature_c": float(np.max(result["true_temperature_c"])),
        "min_true_soc": float(np.min(result["true_soc"])),
        "packet_delivery_fraction": float(np.mean(result["packet_received"])),
        "telemetry_valid_fraction": float(np.mean(result["telemetry_valid"])),
        "mean_valid_telemetry_age_steps": float(np.mean(valid_ages)) if len(valid_ages) else None,
        "safe_stop_fraction": float(np.mean(result["controller_state"] == SAFE_STOP)),
        "total_discharge_energy_wh": float(np.sum(result["discharge_energy_wh"])),
        "total_cooling_heat_removed_wh": float(np.sum(result["cooling_heat_removed_wh"])),
    }
