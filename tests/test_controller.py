import pytest

from bmscps.controller import ControllerConfig, control, DERATE, NORMAL


@pytest.mark.parametrize(("name", "value"), [
    ("warm_temperature_c", float("nan")),
    ("hot_temperature_c", float("inf")),
    ("hot_temperature_c", 30.0),
    ("max_temperature_c", 34.0),
    ("nominal_current_a", -0.1),
    ("derated_current_a", 3.0),
    ("cooling_power_w", -0.1),
])
def test_controller_rejects_invalid_threshold_or_action(name, value):
    with pytest.raises(ValueError):
        ControllerConfig(**{name: value})


def test_controller_rejects_missing_or_nonfinite_telemetry():
    with pytest.raises(ValueError, match="measured_temp_c"):
        control(float("nan"), False, ControllerConfig())
    with pytest.raises(ValueError, match="anomaly"):
        control(25.0, 0, ControllerConfig())


def test_valid_controller_state_transitions():
    cfg = ControllerConfig()
    assert control(25.0, False, cfg)[0] == NORMAL
    assert control(33.0, False, cfg)[0] == DERATE
