"""Deterministic mock telemetry stream.

Yields sample :class:`~sc_telemetry.models.TelemetryFrame` objects so tools
(MFD panels, SENTRY fleet views, tests) can be developed without Star Citizen
running. The values are made up for illustration; they are not a recording.

The scenario loops through four phases:

1. on foot after spawning,
2. seated in the pilot seat of a ship, landed,
3. flying (gear retracted, speed and G building),
4. leaving the seat.
"""

from __future__ import annotations

import math
from collections.abc import Iterator

from .models import (
    ActorCrewRole,
    ActorEnvironment,
    ActorFrame,
    ActorLocomotion,
    ActorState,
    ActorVitals,
    AnnunciatorState,
    Availability,
    Countermeasure,
    CountermeasureType,
    DeploymentState,
    DoorLockState,
    DoorOpenState,
    EventsFrame,
    GameEvent,
    GameEventType,
    Gauge,
    MasterMode,
    TelemetryFrame,
    VehicleAnnunciators,
    VehicleDoors,
    VehicleFlight,
    VehicleFlightInstruments,
    VehicleFlightSettings,
    VehicleFlightState,
    VehicleFrame,
    VehicleMasterModeState,
    VehiclePowerState,
    VehicleShields,
    VehicleState,
    VehicleThrusterBoost,
    VehicleType,
    WeaponsFrame,
    WeaponState,
)

__all__ = ["SCENARIO_LENGTH", "mock_stream", "sample_frame"]

#: Number of frames in one loop of the built-in scenario.
SCENARIO_LENGTH = 8

_SHIP_NAME = "RSI_Perseus_000000000001"
_SHIP_CLASS = "RSI_Perseus"
_SEAT = "RSI_Perseus_Pilot_SeatDashboard_000000000002"


def _player(*, locomotion: str, seated: bool, health: float = 100.0) -> ActorFrame:
    return ActorFrame(
        vitals=ActorVitals(
            health=Gauge(health, 100.0),
            oxygen=Gauge(1.0, 1.0),
            hunger=Gauge(82.0, 100.0),
            thirst=Gauge(76.0, 100.0),
            body_temperature=Gauge(36.5, 100.0),
            heart_rate=68.0 if seated else 74.0,
            gravity=1.0,
            pressure=1.0,
            intoxication_level=0,
        ),
        state=ActorState(
            locomotion=locomotion,
            crew_role=ActorCrewRole.PILOT if seated else None,
            seat_name=_SEAT if seated else None,
            uec_balance=123456,
        ),
        environment=ActorEnvironment(
            external_temperature=21.0,
            ambient_radiation_rate=0.0,
            breathable_atmosphere=True,
        ),
    )


def _ship(*, landed: bool, t: float) -> VehicleFrame:
    speed = 0.0 if landed else 120.0 + 40.0 * t
    gear = DeploymentState.DEPLOYED if landed else DeploymentState.RETRACTED
    return VehicleFrame(
        state=VehicleState(
            name=_SHIP_NAME,
            class_name=_SHIP_CLASS,
            manufacturer=None,
            type=VehicleType.SPACESHIP,
            lights_enabled=True,
            doors=VehicleDoors(
                open_state=DoorOpenState.CLOSED,
                lock_state=DoorLockState.LOCKED,
            ),
            annunciators=VehicleAnnunciators(
                pwr=AnnunciatorState.NOMINAL,
                wpn=AnnunciatorState.NOMINAL,
                thr=AnnunciatorState.NOMINAL,
                shld=AnnunciatorState.NOMINAL,
                cool=AnnunciatorState.NOMINAL,
                qdrv=AnnunciatorState.OFF,
                radr=AnnunciatorState.NOMINAL,
                prox=AnnunciatorState.MINOR_ON if landed else AnnunciatorState.NOMINAL,
                hit=AnnunciatorState.OFF,
                misl=AnnunciatorState.OFF,
            ),
            flight=VehicleFlight(
                state=VehicleFlightState(is_landed=landed, gear=gear),
                settings=VehicleFlightSettings(
                    ifcs_coupled=Availability(enabled=True, active=True),
                    ifcs_esp=Availability(enabled=True, active=False),
                    ifcs_g_safe=Availability(enabled=True, active=True),
                    ifcs_proximity_assist=Availability(enabled=True, active=True),
                ),
                instruments=VehicleFlightInstruments(
                    speed=round(speed, 1),
                    hydrogen_fuel=round(0.99 - 0.001 * t, 3),
                    quantum_fuel=0.87,
                    g_meter=Gauge(1.0 if landed else round(1.0 + 0.3 * t, 2), 12.08),
                    boost=VehicleThrusterBoost(
                        engaged=False, output=0.0, reserves=0.29, critical=False
                    ),
                    altitude=3.4028235e38 if not landed else 0.5,
                    radar_altitude=3.4028235e38 if not landed else 0.5,
                    vertical_speed_indicator=0.0 if landed else round(5.0 * math.sin(t), 2),
                    atmospheric_density=0.0,
                    heading=round((9.1 + 3.0 * t) % 360.0, 1),
                ),
            ),
            power=VehiclePowerState(
                powerplants=True,
                engines=True,
                weapons=True,
                coolers=True,
                life_support=True,
                gravity_generators=True,
                sensors=True,
                shield_generators=True,
                shield_emitters=True,
            ),
            shields=VehicleShields(level=0.83, faces=[0.9, 0.8, 0.8, 0.8]),
            health=1.0,
            master_mode=VehicleMasterModeState(mode=MasterMode.SCM, spooled=False),
        )
    )


def _weapons() -> WeaponsFrame:
    return WeaponsFrame(
        preset_index=0,
        preset_name=None,
        weapons=[
            WeaponState(
                name="GATS_BallisticGatling_S3_000000000003",
                is_powered=True,
                ready_to_fire=True,
                contained_in_preset=True,
            ),
            WeaponState(
                name="GATS_BallisticGatling_S3_000000000004",
                is_powered=True,
                ready_to_fire=True,
                contained_in_preset=True,
            ),
        ],
        countermeasures=[
            Countermeasure(CountermeasureType.DECOY, 48),
            Countermeasure(CountermeasureType.NOISE, 20),
        ],
    )


def _events(*types: str) -> EventsFrame | None:
    if not types:
        return None
    return EventsFrame(events=[GameEvent(type=t) for t in types])


def sample_frame(index: int) -> TelemetryFrame:
    """Return the sample frame at ``index`` in the looping scenario."""
    step = index % SCENARIO_LENGTH
    if step == 0:  # spawn, on foot
        return TelemetryFrame(
            actor=_player(locomotion=ActorLocomotion.ON_FOOT, seated=False),
            events=_events(GameEventType.ACTOR_SPAWN),
        )
    if step == 1:  # on foot
        return TelemetryFrame(actor=_player(locomotion=ActorLocomotion.ON_FOOT, seated=False))
    if step == 2:  # enter pilot seat, landed
        return TelemetryFrame(
            actor=_player(locomotion=ActorLocomotion.SEATED, seated=True),
            vehicle=_ship(landed=True, t=0.0),
            weapons=_weapons(),
            events=_events(GameEventType.ACTOR_ENTER_SEAT),
        )
    if step in (3, 4, 5):  # flying
        return TelemetryFrame(
            actor=_player(locomotion=ActorLocomotion.SEATED, seated=True),
            vehicle=_ship(landed=False, t=float(step - 2)),
            weapons=_weapons(),
        )
    if step == 6:  # landed again
        return TelemetryFrame(
            actor=_player(locomotion=ActorLocomotion.SEATED, seated=True),
            vehicle=_ship(landed=True, t=0.0),
            weapons=_weapons(),
        )
    # step == 7: leave seat
    return TelemetryFrame(
        actor=_player(locomotion=ActorLocomotion.ON_FOOT, seated=False),
        events=_events(GameEventType.ACTOR_LEAVE_SEAT),
    )


def mock_stream(count: int | None = None, *, start: int = 0) -> Iterator[TelemetryFrame]:
    """Yield sample frames, looping the scenario.

    :param count: number of frames to yield; ``None`` yields forever.
    :param start: index of the first frame in the scenario.
    """
    if count is not None and count < 0:
        raise ValueError("count must be >= 0 or None")
    i = start
    while count is None or i - start < count:
        yield sample_frame(i)
        i += 1
