from sc_telemetry.models import (
    ActorFrame,
    ActorLocomotion,
    ActorState,
    EventsFrame,
    GameEvent,
    GameEventType,
    TelemetryFrame,
    VehicleAnnunciators,
    VehicleFrame,
    VehicleState,
)
from sc_telemetry.tracking import HoldDebouncer, OccupancyTracker, in_vehicle, is_seated


def _leave_lag_frame() -> TelemetryFrame:
    return TelemetryFrame(
        actor=ActorFrame(
            state=ActorState(
                locomotion=ActorLocomotion.SEATED,
                seat_name="AEGS_Gladius_SCItem_Seat_Pilot_1",
            )
        ),
        events=EventsFrame(events=[GameEvent(type=GameEventType.ACTOR_LEAVE_SEAT)]),
    )


def test_is_seated_ignores_lagged_locomotion():
    seated = TelemetryFrame(
        actor=ActorFrame(state=ActorState(locomotion=ActorLocomotion.SEATED)),
        vehicle=VehicleFrame(state=VehicleState(class_name="AEGS_Gladius")),
    )
    assert in_vehicle(seated) is True
    assert is_seated(seated) is True
    lag = _leave_lag_frame()
    assert in_vehicle(lag) is False
    assert is_seated(lag) is False
    assert lag.actor.state.locomotion == ActorLocomotion.SEATED


def test_occupancy_tracker_follows_events_and_vehicle():
    tracker = OccupancyTracker()
    tracker.update(
        TelemetryFrame(
            vehicle=VehicleFrame(state=VehicleState()),
            events=EventsFrame(events=[GameEvent(type=GameEventType.ACTOR_ENTER_SEAT)]),
        )
    )
    assert tracker.in_vehicle and tracker.is_seated
    tracker.update(_leave_lag_frame())
    assert not tracker.in_vehicle
    assert not tracker.is_seated


def test_hold_debouncer_ignores_brief_flicker():
    deb = HoldDebouncer(hold=0.15)
    ann = VehicleAnnunciators(prox="ANNUNCIATOR_STATE_NOMINAL")
    assert deb.update_annunciators(ann, t=0.0)["prox"] == "ANNUNCIATOR_STATE_NOMINAL"
    ann.prox = "ANNUNCIATOR_STATE_MINOR_ON"
    assert deb.update("prox", ann.prox, t=0.05) == "ANNUNCIATOR_STATE_NOMINAL"
    assert deb.update("prox", "ANNUNCIATOR_STATE_MINOR_ON", t=0.20) == (
        "ANNUNCIATOR_STATE_MINOR_ON"
    )
