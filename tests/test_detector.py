from bmscps.detector import DetectorConfig, ResidualDetector

def test_persistent_residual_triggers():
    d = ResidualDetector(DetectorConfig(persistence_steps=2))
    r = {"voltage_v": 0.2, "temperature_c": 0.0, "soc": 0.0}
    assert d.update(r)[0] is False
    assert d.update(r)[0] is True

def test_normal_residual_does_not_trigger():
    d = ResidualDetector(DetectorConfig())
    for _ in range(10):
        assert d.update({"voltage_v": 0.01, "temperature_c": 0.1, "soc": 0.001})[0] is False


import pytest


@pytest.mark.parametrize(("name", "value"), [
    ("voltage_threshold_v", float("nan")),
    ("temperature_threshold_c", float("inf")),
    ("soc_threshold", 0.0),
    ("persistence_steps", 0),
    ("persistence_steps", 2.5),
    ("persistence_steps", True),
])
def test_detector_rejects_invalid_settings(name, value):
    with pytest.raises(ValueError):
        DetectorConfig(**{name: value})


@pytest.mark.parametrize(("name", "value"), [
    ("voltage_v", float("nan")),
    ("temperature_c", float("inf")),
    ("soc", float("-inf")),
])
def test_invalid_residuals_cannot_be_misclassified_as_normal(name, value):
    detector = ResidualDetector(DetectorConfig())
    r = {"voltage_v": 0.0, "temperature_c": 0.0, "soc": 0.0}
    r[name] = value
    with pytest.raises(ValueError):
        detector.update(r)


def test_detector_reset_breaks_persistence_streak():
    detector = ResidualDetector(DetectorConfig(persistence_steps=2))
    fault = {"voltage_v": 0.2, "temperature_c": 0.0, "soc": 0.0}
    assert detector.update(fault)[0] is False
    detector.reset()
    assert detector.update(fault)[0] is False
