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
        # proto3 implicit defaults fill omitted scalars; a second pass is stable
        blob2 = encode_stream_response(back)
        back2 = decode_stream_response(blob2)
        _assert_close(back.to_dict(), back2.to_dict())
        assert back.actor is not None


def test_unknown_top_level_field_is_kept():
    frame = sample_frame(0)
    extra = encode_varint((9 << 3) | 0) + encode_varint(42)
    blob = encode_stream_response(frame) + extra
    back = decode_stream_response(blob)
    assert back.unknown_fields.get(9) == 42
    assert back.actor is not None


def test_unknown_nested_field_is_skipped():
    # ActorFrame field 99 (length-delimited junk) inside actor (tag 6)
    inner = encode_varint((99 << 3) | 2) + encode_varint(3) + b"abc"
    actor = encode_varint((1 << 3) | 2) + encode_varint(len(inner)) + inner  # vitals empty-ish
    # wrap as actor on the stream response (field 6)
    blob = encode_varint((6 << 3) | 2) + encode_varint(len(actor)) + actor
    back = decode_stream_response(blob)
    assert back.actor is not None
    assert back.actor.vitals is not None
    assert 99 in back.actor.vitals.unknown_fields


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


def test_proto3_implicit_defaults_when_parent_present():
    from sc_telemetry.models import ActorCrewRole, ActorLocomotion
    from sc_telemetry.wire import _tag
    from sc_telemetry.wire import encode_varint as enc

    # actor.state with only locomotion=ON_FOOT (1); crew_role/seat omitted
    state = _tag(1, 0) + enc(1)
    actor = _tag(2, 2) + enc(len(state)) + state
    blob = _tag(6, 2) + enc(len(actor)) + actor
    back = decode_stream_response(blob)
    assert back.actor.state.locomotion == ActorLocomotion.ON_FOOT
    assert back.actor.state.crew_role == ActorCrewRole.UNSPECIFIED
    assert back.actor.state.seat_name == ""
    assert back.actor.state.uec_balance == 0


def test_optional_enums_stay_none_and_empty_g_meter_is_present():
    from sc_telemetry.models import (
        VehicleFlight,
        VehicleFlightInstruments,
        VehicleFlightState,
        VehicleFrame,
        VehicleState,
    )
    from sc_telemetry.wire import _ld, _tag

    # flight.state with only is_landed=false (omitted); gear not sent
    flight_state = b""  # empty: is_landed defaults False, gear stays None
    flight = _tag(1, 2) + _ld(flight_state)
    # instruments.g_meter present but empty (tag 4, empty message)
    g_meter = _tag(4, 2) + _ld(b"")
    instruments = g_meter
    flight += _tag(3, 2) + _ld(instruments)
    vehicle_state = _tag(8, 2) + _ld(flight)
    vehicle = _tag(2, 2) + _ld(vehicle_state)
    blob = _tag(3, 2) + _ld(vehicle)
    back = decode_stream_response(blob)
    st = back.vehicle.state.flight.state
    assert st.is_landed is False
    assert st.gear is None
    assert st.vtol is None
    g = back.vehicle.state.flight.instruments.g_meter
    assert g is not None
    assert g.current == 0.0
    assert g.max == 0.0
    # absent g_meter stays None
    frame = TelemetryFrame(
        vehicle=VehicleFrame(
            state=VehicleState(
                flight=VehicleFlight(
                    state=VehicleFlightState(is_landed=False),
                    instruments=VehicleFlightInstruments(speed=10.0),
                )
            )
        )
    )
    decoded = decode_stream_response(encode_stream_response(frame))
    assert decoded.vehicle.state.flight.instruments.g_meter is None


def test_nested_unknown_fields_roundtrip_to_dict():
    from sc_telemetry.wire import encode_varint

    extra = encode_varint((42 << 3) | 0) + encode_varint(7)
    vitals = extra
    actor = encode_varint((1 << 3) | 2) + encode_varint(len(vitals)) + vitals
    blob = encode_varint((6 << 3) | 2) + encode_varint(len(actor)) + actor
    back = decode_stream_response(blob)
    assert back.actor.vitals.unknown_fields.get(42) == 7
    data = back.to_dict()
    assert data["actor"]["vitals"]["unknown_fields"]["42"] == 7
    restored = TelemetryFrame.from_dict(data)
    assert restored.actor.vitals.unknown_fields.get(42) == 7


def test_truncated_frame_raises_decode_error():
    from sc_telemetry.exceptions import TelemetryDecodeError

    with pytest.raises(TelemetryDecodeError):
        decode_stream_response(b"\x82")  # incomplete tag/varint
