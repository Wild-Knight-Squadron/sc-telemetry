import json

import pytest

from sc_telemetry import (
    ActorFrame,
    ActorState,
    ActorVitals,
    Gauge,
    TelemetryFrame,
    VehicleFrame,
    VehicleState,
    entity_id,
    is_absent_altitude,
    short_enum_label,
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
    gladius = "AEGS_Gladius_Dunlevy_937825389510"
    assert strip_entity_id(gladius) == "AEGS_Gladius_Dunlevy"
    assert entity_id(gladius) == 937825389510
    assert entity_id("AEGS_Gladius_SCItem_Seat_Pilot_937825389536") == 937825389536
    assert entity_id("KBAR_BallisticCannon_S3_937825389557") == 937825389557
    assert entity_id("AEGS_Gladius") is None
    ship = VehicleState(name=gladius, class_name="AEGS_Gladius")
    assert ship.entity_id == 937825389510
    assert ship.vehicle_id == 937825389510
    seat = ActorState(seat_name="AEGS_Gladius_SCItem_Seat_Pilot_937825389536")
    assert seat.entity_id == 937825389536
    assert seat.seat_id == 937825389536


def test_short_enum_label_keeps_enter_vs_leave():
    from sc_telemetry.models import ActorLocomotion, GameEventType

    assert short_enum_label(GameEventType.ACTOR_ENTER_SEAT) == "ACTOR_ENTER_SEAT"
    assert short_enum_label(GameEventType.ACTOR_LEAVE_SEAT) == "ACTOR_LEAVE_SEAT"
    assert short_enum_label(ActorLocomotion.ON_FOOT) == "ON_FOOT"
    assert short_enum_label(None) == "—"


def test_heading_normalized_maps_360_to_0():
    from sc_telemetry.models import VehicleFlightInstruments

    inst = VehicleFlightInstruments(heading=360.0)
    assert inst.heading == 360.0
    assert inst.heading_normalized == 0.0
    assert VehicleFlightInstruments(heading=0.0).heading_normalized == 0.0
    assert VehicleFlightInstruments(heading=9.1).heading_normalized == pytest.approx(9.1)


def test_percent_helpers_and_5_0_fields():
    vitals = ActorVitals(
        health=Gauge(80.0, 100.0), oxygen=Gauge(0.5, 1.0), hunger=Gauge(40.0, 100.0)
    )
    assert vitals.health_percent == 80.0
    assert vitals.oxygen_percent == 50.0
    assert vitals.hunger_percent == 40.0
    ship = VehicleState(class_name="AEGS_Gladius")
    assert ship.shields is None
    assert ship.health is None
    assert ship.master_mode is None


def test_absent_altitude_sentinel():
    assert is_absent_altitude(3.4028235e38)
    assert is_absent_altitude(None)
    assert not is_absent_altitude(1234.5)


def test_unknown_event_types_are_preserved():
    ev = GameEvent(type="GAME_EVENT_TYPE_SOMETHING_NEW")
    assert ev.type == "GAME_EVENT_TYPE_SOMETHING_NEW"
    assert GameEvent(type=GameEventType.ACTOR_DOWNED).type == "GAME_EVENT_TYPE_ACTOR_DOWNED"
