import json

from sc_telemetry import (
    ActorFrame,
    ActorState,
    ActorVitals,
    Gauge,
    TelemetryFrame,
    VehicleFrame,
    VehicleState,
    is_absent_altitude,
    strip_entity_id,
)
from sc_telemetry.models import GameEvent, GameEventType


def test_defaults_are_none_meaning_not_reported():
    frame = TelemetryFrame()
    assert frame.actor is None
    assert frame.vehicle is None
    assert frame.weapons is None
    assert frame.events is None
    assert frame.force_feedback is None
    assert frame.turret is None
    assert frame.to_dict() == {}


def test_zero_is_kept_distinct_from_not_reported():
    frame = TelemetryFrame(actor=ActorFrame(vitals=ActorVitals(heart_rate=0.0)))
    data = frame.to_dict()
    assert data["actor"]["vitals"]["heart_rate"] == 0.0
    assert "oxygen" not in data["actor"]["vitals"]


def test_to_dict_is_json_serialisable_and_nested():
    frame = TelemetryFrame(
        actor=ActorFrame(
            vitals=ActorVitals(health=Gauge(100.0, 100.0)),
            state=ActorState(uec_balance=123456),
        ),
        vehicle=VehicleFrame(state=VehicleState(class_name="RSI_Perseus")),
    )
    text = json.dumps(frame.to_dict())
    loaded = json.loads(text)
    assert loaded["actor"]["vitals"]["health"] == {"current": 100.0, "max": 100.0}
    assert loaded["actor"]["state"]["uec_balance"] == 123456
    assert loaded["vehicle"]["state"]["class_name"] == "RSI_Perseus"


def test_gauge_fraction():
    assert Gauge(50.0, 100.0).fraction == 0.5
    assert Gauge(1.0, 1.0).fraction == 1.0
    assert Gauge(1.0, 0.0).fraction is None
    assert Gauge(None, 100.0).fraction is None


def test_strip_entity_id():
    assert strip_entity_id("RSI_Perseus_000000000001") == "RSI_Perseus"
    assert (
        strip_entity_id("RSI_Perseus_Pilot_SeatDashboard_000000000002")
        == "RSI_Perseus_Pilot_SeatDashboard"
    )
    assert strip_entity_id("S3") == "S3"
    assert strip_entity_id(None) is None


def test_absent_altitude_sentinel():
    assert is_absent_altitude(3.4028235e38)
    assert is_absent_altitude(None)
    assert not is_absent_altitude(1234.5)


def test_unknown_event_types_are_preserved():
    ev = GameEvent(type="GAME_EVENT_TYPE_SOMETHING_NEW")
    assert ev.type == "GAME_EVENT_TYPE_SOMETHING_NEW"
    assert GameEvent(type=GameEventType.ACTOR_DOWNED).type == "GAME_EVENT_TYPE_ACTOR_DOWNED"
