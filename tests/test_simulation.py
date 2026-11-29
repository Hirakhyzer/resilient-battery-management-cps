import numpy as np
from bmscps.attacks import AttackConfig
from bmscps.network import NetworkConfig
from bmscps.simulation import SimulationConfig, run_simulation, summarize

def test_simulation_shapes():
    r = run_simulation(sim=SimulationConfig(steps=40), network=NetworkConfig(packet_loss_probability=0.0, latency_steps=0), attack=AttackConfig(start_step=999, end_step=1000))
    assert len(r["time_s"]) == 40
    assert np.isfinite(r["true_voltage_v"]).all()

def test_temperature_spoof_detected():
    r = run_simulation(sim=SimulationConfig(steps=100), network=NetworkConfig(packet_loss_probability=0.0, latency_steps=0), attack=AttackConfig(start_step=20, end_step=60, temperature_bias_c=8.0))
    assert r["anomaly"].sum() > 0
    assert summarize(r)["max_anomaly_score"] > 1.0


import pytest
from bmscps.controller import SAFE_STOP


def test_latency_does_not_leak_undelivered_sensor_values():
    r = run_simulation(
        sim=SimulationConfig(steps=6, max_telemetry_age_steps=5),
        network=NetworkConfig(packet_loss_probability=0.0, latency_steps=2),
        attack=AttackConfig(start_step=999, end_step=1000),
    )
    assert r["packet_received"].tolist() == [0, 0, 1, 1, 1, 1]
    assert r["telemetry_valid"].tolist() == [0, 0, 1, 1, 1, 1]
    assert np.isnan(r["measured_soc"][:2]).all()
    assert np.isnan(r["anomaly_score"][:2]).all()
    assert r["controller_state"][:2].tolist() == [SAFE_STOP, SAFE_STOP]
    assert np.all(r["telemetry_age_steps"][2:] == 2)


def test_total_packet_loss_causes_fail_safe_not_local_bypass():
    r = run_simulation(
        sim=SimulationConfig(steps=6),
        network=NetworkConfig(packet_loss_probability=1.0, latency_steps=0),
    )
    assert (r["packet_received"] == 0).all()
    assert (r["telemetry_valid"] == 0).all()
    assert np.isnan(r["measured_temperature_c"]).all()
    assert np.isnan(r["anomaly_score"]).all()
    assert np.all(r["controller_state"] == SAFE_STOP)
    assert np.all(r["applied_current_a"] == 0)
    summary = summarize(r)
    assert summary["max_anomaly_score"] is None
    assert summary["mean_valid_telemetry_age_steps"] is None
    assert summary["telemetry_valid_fraction"] == 0


def test_expired_samples_not_used_for_control():
    r = run_simulation(
        sim=SimulationConfig(steps=8, max_telemetry_age_steps=1),
        network=NetworkConfig(packet_loss_probability=0.0, latency_steps=3),
    )
    assert (r["packet_received"][3:] == 1).all()
    assert (r["telemetry_valid"] == 0).all()
    assert np.all(r["controller_state"] == SAFE_STOP)


def test_applied_actions_match_prior_commands_and_energy_totals():
    r = run_simulation(
        sim=SimulationConfig(steps=10, dt_s=2.0),
        network=NetworkConfig(packet_loss_probability=0.0, latency_steps=0),
        attack=AttackConfig(start_step=999, end_step=1000),
    )
    assert r["applied_current_a"][0] == 0
    assert r["applied_cooling_power_w"][0] == 0
    np.testing.assert_allclose(r["applied_current_a"][1:], r["current_command_a"][:-1])
    np.testing.assert_allclose(r["applied_cooling_power_w"][1:], r["cooling_power_w"][:-1])
    np.testing.assert_allclose(r["time_s"], np.arange(1, 11) * 2.0)
    assert summarize(r)["total_discharge_energy_wh"] == pytest.approx(r["discharge_energy_wh"].sum())
    assert summarize(r)["total_cooling_heat_removed_wh"] == pytest.approx(r["cooling_heat_removed_wh"].sum())


@pytest.mark.parametrize(("field", "value"), [
    ("steps", 0), ("steps", 1.5), ("dt_s", 0),
    ("dt_s", float("nan")), ("sensor_noise_std_soc", -0.1),
    ("sensor_noise_std_v", float("inf")), ("random_seed", -1),
    ("max_telemetry_age_steps", -1),
])
def test_invalid_simulation_configurations_are_rejected(field, value):
    with pytest.raises(ValueError):
        SimulationConfig(**{field: value})
