import itertools

import pytest

from sc_telemetry import SCENARIO_LENGTH, TelemetryFrame, mock_stream, sample_frame
from sc_telemetry.models import ActorLocomotion, GameEventType


def test_mock_stream_count():
    frames = list(mock_stream(5))
    assert len(frames) == 5
    assert all(isinstance(f, TelemetryFrame) for f in frames)


def test_mock_stream_zero():
    assert list(mock_stream(0)) == []


def test_mock_stream_negative_raises():
    with pytest.raises(ValueError):
        list(mock_stream(-1))


def test_mock_stream_is_deterministic_and_loops():
    a = [f.to_dict() for f in mock_stream(SCENARIO_LENGTH * 2)]
    b = [f.to_dict() for f in mock_stream(SCENARIO_LENGTH * 2)]
    assert a == b
    assert a[:SCENARIO_LENGTH] == a[SCENARIO_LENGTH:]


def test_infinite_stream_can_be_sliced():
    frames = list(itertools.islice(mock_stream(), 20))
    assert len(frames) == 20


def test_scenario_phases():
    spawn = sample_frame(0)
    assert spawn.events is not None
    assert spawn.events.events[0].type == GameEventType.ACTOR_SPAWN
    assert spawn.vehicle is None

    seated = sample_frame(2)
    assert seated.actor.state.locomotion == ActorLocomotion.SEATED
    assert seated.vehicle is not None
    assert seated.vehicle.state.flight.state.is_landed is True

    flying = sample_frame(4)
    assert flying.vehicle.state.flight.state.is_landed is False
    assert flying.vehicle.state.flight.instruments.speed > 0
    assert flying.weapons is not None
    assert len(flying.weapons.countermeasures) == 2


def test_start_offset():
    frames = list(mock_stream(2, start=2))
    assert frames[0].to_dict() == sample_frame(2).to_dict()
    assert frames[1].to_dict() == sample_frame(3).to_dict()
