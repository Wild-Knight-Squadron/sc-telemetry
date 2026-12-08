import pytest

from sc_telemetry.mock import SCENARIO_LENGTH, sample_frame
from sc_telemetry.models import (
    ActorFrame,
    ActorVitals,
    Gauge,
    TelemetryFrame,
    TriggerableAction,
    TriggerGameActionStatus,
)
from sc_telemetry.wire import (
    decode_list_actions_response,
    decode_stream_response,
    decode_trigger_response,
    encode_list_actions_response,
    encode_stream_response,
    encode_trigger_request,
    encode_trigger_response,
    encode_varint,
    iter_fields,
)


def _assert_close(left, right, path: str = "") -> None:
    """Nested equality that tolerates float32 encode/decode."""
    if isinstance(left, float) or isinstance(right, float):
        assert left == pytest.approx(right), path
        return
    if isinstance(left, dict) and isinstance(right, dict):
        assert left.keys() == right.keys(), path
        for key in left:
            _assert_close(left[key], right[key], f"{path}.{key}")
        return
    if isinstance(left, list) and isinstance(right, list):
        assert len(left) == len(right), path
        for i, (a, b) in enumerate(zip(left, right, strict=True)):
            _assert_close(a, b, f"{path}[{i}]")
        return
    assert left == right, path


def test_roundtrip_every_scenario_frame():
    for i in range(SCENARIO_LENGTH):
        frame = sample_frame(i)
        blob = encode_stream_response(frame)
        back = decode_stream_response(blob)
        _assert_close(back.to_dict(), frame.to_dict())


def test_unknown_top_level_field_is_kept():
    frame = sample_frame(0)
    extra = encode_varint((9 << 3) | 0) + encode_varint(42)
    blob = encode_stream_response(frame) + extra
    back = decode_stream_response(blob)
    assert back.to_dict() == frame.to_dict()
    assert back.unknown_fields.get(9) == 42


def test_unknown_nested_field_is_skipped():
    # ActorFrame field 99 (length-delimited junk) inside actor (tag 6)
    inner = encode_varint((99 << 3) | 2) + encode_varint(3) + b"abc"
    actor = encode_varint((1 << 3) | 2) + encode_varint(len(inner)) + inner  # vitals empty-ish
    # wrap as actor on the stream response (field 6)
    blob = encode_varint((6 << 3) | 2) + encode_varint(len(actor)) + actor
    back = decode_stream_response(blob)
    assert back.actor is not None
    assert back.actor.vitals is not None


def test_packed_repeated_floats_roundtrip():
    from sc_telemetry.models import VehicleFrame, VehicleShields, VehicleState

    frame = TelemetryFrame(
        vehicle=VehicleFrame(
            state=VehicleState(shields=VehicleShields(level=0.5, faces=[0.1, 0.2, 0.3, 0.4]))
        )
    )
    back = decode_stream_response(encode_stream_response(frame))
    assert back.vehicle.state.shields.faces == pytest.approx([0.1, 0.2, 0.3, 0.4])


def test_enum_unknown_number_is_preserved():
    from sc_telemetry.wire import _tag
    from sc_telemetry.wire import encode_varint as enc

    # events.events[0].type = 99
    game_event = _tag(1, 0) + enc(99)
    events_frame = _tag(1, 2) + enc(len(game_event)) + game_event
    blob = _tag(5, 2) + enc(len(events_frame)) + events_frame
    back = decode_stream_response(blob)
    assert back.events.events[0].type == "UNKNOWN_99"


def test_presence_none_vs_zero():
    frame = TelemetryFrame(
        actor=ActorFrame(vitals=ActorVitals(heart_rate=0.0, health=Gauge(0.0, 100.0)))
    )
    back = decode_stream_response(encode_stream_response(frame))
    assert back.actor.vitals.heart_rate == 0.0
    assert back.actor.vitals.health.current == 0.0
    assert back.actor.vitals.oxygen is None


def test_action_messages_roundtrip():
    actions = [
        TriggerableAction("v_lights", "lights", False),
        TriggerableAction("v_invoke_ping", "radar", True),
    ]
    back = decode_list_actions_response(encode_list_actions_response(actions))
    assert [(a.action_name, a.category, a.holdable) for a in back] == [
        ("v_lights", "lights", False),
        ("v_invoke_ping", "radar", True),
    ]
    blob = encode_trigger_request("v_lights", 250)
    from sc_telemetry.wire import decode_trigger_request

    name, hold = decode_trigger_request(blob)
    assert name == "v_lights"
    assert hold == 250
    parsed = decode_trigger_response(encode_trigger_response(TriggerGameActionStatus.OK, "ok"))
    assert parsed.status == TriggerGameActionStatus.OK
    assert parsed.message == "ok"


def test_iter_fields_empty():
    assert list(iter_fields(b"")) == []
