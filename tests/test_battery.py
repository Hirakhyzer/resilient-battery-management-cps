from bmscps.battery import BatteryParams, initial_state, step_battery, terminal_voltage_v

def test_discharge_reduces_soc():
    p = BatteryParams(); s = initial_state(p); n = step_battery(p, s, 2.0, 0.0, 10.0)
    assert n.soc < s.soc

def test_terminal_voltage_is_finite():
    p = BatteryParams(); s = initial_state(p)
    assert 2.0 < terminal_voltage_v(p, s, 1.0) < 5.0


import pytest


@pytest.mark.parametrize(("name", "value"), [
    ("capacity_ah", float("nan")),
    ("nominal_voltage_v", 0.0),
    ("internal_resistance_ohm", float("inf")),
    ("rc_resistance_ohm", -1.0),
    ("rc_capacitance_f", 0.0),
    ("thermal_capacity_j_k", float("nan")),
    ("thermal_resistance_k_w", float("inf")),
    ("ambient_temperature_c", float("nan")),
    ("initial_temperature_c", float("inf")),
    ("initial_soc", -0.01),
    ("initial_soc", float("nan")),
])
def test_invalid_battery_parameters_rejected(name, value):
    with pytest.raises(ValueError):
        BatteryParams(**{name: value})


@pytest.mark.parametrize(("field", "value"), [
    ("current_a", float("nan")),
    ("current_a", float("inf")),
    ("cooling_power_w", -0.01),
    ("cooling_power_w", float("nan")),
    ("dt_s", 0.0),
    ("dt_s", float("inf")),
    ("dt_s", float("nan")),
])
def test_invalid_plant_step_inputs_rejected(field, value):
    from bmscps.battery import step_battery
    args = dict(params=BatteryParams(), state=initial_state(BatteryParams()),
                current_a=1.0, cooling_power_w=0.0, dt_s=1.0)
    args[field] = value
    with pytest.raises(ValueError):
        step_battery(**args)


def test_invalid_soc_and_battery_state_rejected():
    from bmscps.battery import BatteryState, open_circuit_voltage_v
    with pytest.raises(ValueError, match="soc"):
        open_circuit_voltage_v(float("nan"))
    with pytest.raises(ValueError, match="soc"):
        BatteryState(1.5, 0.0, 25.0)
    with pytest.raises(ValueError, match="v_rc"):
        BatteryState(0.5, float("inf"), 25.0)
