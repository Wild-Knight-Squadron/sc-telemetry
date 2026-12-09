from sc_telemetry.cli import _format_frame
from sc_telemetry.models import (
    ActorCrewRole,
    ActorEnvironment,
    ActorFrame,
    ActorLocomotion,
    ActorState,
    ActorVitals,
    EventsFrame,
    GameEvent,
    GameEventType,
    Gauge,
    TelemetryFrame,
    VehicleFlight,
    VehicleFlightInstruments,
    VehicleFlightState,
    VehicleFrame,
    VehicleState,
    WeaponsFrame,
)


def test_format_none_gauge_does_not_crash():
    frame = TelemetryFrame(
        actor=ActorFrame(
            vitals=ActorVitals(health=Gauge(current=None, max=100.0), heart_rate=None),
            state=ActorState(locomotion=ActorLocomotion.ON_FOOT),
        )
    )
    text = _format_frame(frame, hz=20.0, target="127.0.0.1:2942")
    assert "health" in text
    assert "ON_FOOT" in text


def test_format_enter_leave_seat_are_distinct():
    enter = TelemetryFrame(
        actor=ActorFrame(state=ActorState(locomotion=ActorLocomotion.SEATED)),
        events=EventsFrame(events=[GameEvent(type=GameEventType.ACTOR_ENTER_SEAT)]),
    )
    leave = TelemetryFrame(
        actor=ActorFrame(state=ActorState(locomotion=ActorLocomotion.SEATED)),
        events=EventsFrame(events=[GameEvent(type=GameEventType.ACTOR_LEAVE_SEAT)]),
    )
    a = _format_frame(enter, hz=None, target="t")
    b = _format_frame(leave, hz=None, target="t")
    assert "ACTOR_ENTER_SEAT" in a
    assert "ACTOR_LEAVE_SEAT" in b
    assert "ACTOR_ENTER_SEAT" not in b


def test_format_hides_absent_5_0_and_preset_none():
    frame = TelemetryFrame(
        actor=ActorFrame(
            vitals=ActorVitals(
                health=Gauge(100.0, 100.0),
                hunger=Gauge(82.0, 100.0),
                thirst=Gauge(76.0, 100.0),
                body_temperature=Gauge(36.5, 100.0),
                intoxication_level=0,
                gravity=1.0,
                pressure=1.0,
            ),
            state=ActorState(locomotion=ActorLocomotion.SEATED, crew_role=ActorCrewRole.PILOT),
            environment=ActorEnvironment(
                external_temperature=21.0,
                ambient_radiation_rate=0.0,
                breathable_atmosphere=True,
            ),
        ),
        vehicle=VehicleFrame(
            state=VehicleState(
                class_name="AEGS_Gladius",
                flight=VehicleFlight(
                    state=VehicleFlightState(is_landed=True),
                    instruments=VehicleFlightInstruments(
                        speed=12.4,
                        altitude=3.4028235e38,
                        radar_altitude=0.5,
                        atmospheric_density=0.0,
                    ),
                ),
            )
        ),
        weapons=WeaponsFrame(preset_index=None),
    )
    text = _format_frame(frame, hz=None, target="t")
    assert "preset None" not in text
    assert "NAVIGATION" not in text and "SCM" not in text
    assert "alt 0m" in text or "alt 1m" in text or "alt 0.5m" in text
    assert "hunger" in text
    assert "thirst" in text
    assert "body" in text
    assert "out " in text
    assert "atmo dens" in text
    assert "PILOT" in text
