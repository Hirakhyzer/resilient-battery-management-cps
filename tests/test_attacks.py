import pytest

from bmscps.attacks import AttackConfig, apply_attack


@pytest.mark.parametrize(("name", "value"), [
    ("start_step", -1),
    ("start_step", 1.5),
    ("end_step", 0),
    ("temperature_bias_c", float("nan")),
    ("voltage_bias_v", float("inf")),
    ("replay_measurements", 1),
])
def test_attack_rejects_invalid_configuration(name, value):
    with pytest.raises(ValueError):
        AttackConfig(**{name: value})


def test_outside_attack_window_measurement_is_unchanged():
    measurement = {"soc": 0.8, "temperature_c": 25.0, "voltage_v": 3.8}
    actual = apply_attack(measurement, 1, AttackConfig(start_step=3, end_step=5, temperature_bias_c=10.0), None)
    assert actual == measurement
    assert actual is not measurement
