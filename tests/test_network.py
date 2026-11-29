from bmscps.network import NetworkChannel, NetworkConfig

def test_zero_loss_delivery_with_latency():
    c = NetworkChannel(NetworkConfig(packet_loss_probability=0.0, latency_steps=2))
    c.send(0, {"x": 1.0})
    assert c.receive(0) is None
    assert c.receive(1) is None
    assert c.receive(2) == {"x": 1.0}


import pytest


def test_timestamp_api_preserves_source_step_and_latency():
    channel = NetworkChannel(NetworkConfig(packet_loss_probability=0.0, latency_steps=3))
    channel.send(4, {"soc": 0.8})
    assert channel.receive_with_timestamp(6) is None
    assert channel.receive_with_timestamp(7) == (4, {"soc": 0.8})


def test_complete_loss_delivers_nothing():
    channel = NetworkChannel(NetworkConfig(packet_loss_probability=1.0, latency_steps=0))
    for step in range(4):
        channel.send(step, {"soc": 0.9})
        assert channel.receive_with_timestamp(step) is None
    assert not channel.queue


@pytest.mark.parametrize(("name", "value"), [
    ("packet_loss_probability", float("nan")),
    ("packet_loss_probability", float("inf")),
    ("packet_loss_probability", -0.01),
    ("packet_loss_probability", 1.1),
    ("latency_steps", -1),
    ("latency_steps", 1.5),
    ("random_seed", -1),
])
def test_network_rejects_invalid_configuration(name, value):
    kwargs = {name: value}
    with pytest.raises(ValueError):
        NetworkChannel(NetworkConfig(**kwargs))


def test_delivered_packet_is_copy_of_original():
    channel = NetworkChannel(NetworkConfig(packet_loss_probability=0.0, latency_steps=0))
    packet = {"soc": 0.8}
    channel.send(0, packet)
    packet["soc"] = 0.0
    assert channel.receive(0) == {"soc": 0.8}
