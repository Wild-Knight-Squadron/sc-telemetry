"""Typed data models for Star Citizen local telemetry frames.

.. warning::
   **All models in this module are provisional.** Star Citizen's telemetry
   service is undocumented by CIG. The fields below follow the schema that
   community reverse-engineering has reported for the
   ``sc.game.telemetry.v1`` gRPC API in recent test builds. Field names,
   units and even whole sections may change before or after the 5.0 release.

Conventions used throughout:

* Every field is optional (defaults to ``None``). ``None`` means "not reported
  in this frame", which is distinct from a reported zero or ``False``.
* Enum-like values are kept as plain strings using the schema's enum names
  (for example ``"ACTOR_LOCOMOTION_STATE_SEATED"``). String constants are
  provided so you don't have to type them, but unknown future values are
  preserved rather than rejected.
* The models are plain dataclasses with no third-party dependencies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, fields, is_dataclass
from typing import Any, Union, get_args, get_origin, get_type_hints

__all__ = [
    "ActorCrewRole",
    "ActorEnvironment",
    "ActorFrame",
    "ActorLocomotion",
    "ActorState",
    "ActionResult",
    "ActorVitals",
    "AnnunciatorState",
    "Availability",
    "AxisFeedback",
    "Countermeasure",
    "CountermeasureType",
    "DeploymentState",
    "DoorLockState",
    "DoorOpenState",
    "EventsFrame",
    "FeedbackAxes",
    "ForceFeedbackFrame",
    "GameEvent",
    "GameEventType",
    "Gauge",
    "MasterMode",
    "TelemetryFrame",
    "TriggerableAction",
    "TriggerGameActionStatus",
    "TurretFrame",
    "VehicleAnnunciators",
    "VehicleDoors",
    "VehicleFlight",
    "VehicleFlightInstruments",
    "VehicleFlightSettings",
    "VehicleFlightState",
    "VehicleFrame",
    "VehicleMasterModeState",
    "VehiclePowerState",
    "VehicleShields",
    "VehicleState",
    "VehicleThrusterBoost",
    "VehicleType",
    "WeaponState",
    "WeaponsFrame",
    "WeaponsSettings",
    "is_absent_altitude",
    "strip_entity_id",
]

#: ``altitude`` / ``radar_altitude`` are reported as ``FLT_MAX`` when there is
#: no reference body. Any absolute value above this threshold means "absent".
ABSENT_ALTITUDE_THRESHOLD = 1e30

_ENTITY_ID_SUFFIX = re.compile(r"_\d{9,}$")


def strip_entity_id(name: str | None) -> str | None:
    """Remove a trailing entity id (``_000000000001``) from a reported name.

    Vehicle, seat and weapon names have been observed with a trailing
    underscore plus a long numeric id. Returns ``None`` for ``None``.
    """
    if name is None:
        return None
    return _ENTITY_ID_SUFFIX.sub("", name)


def is_absent_altitude(value: float | None) -> bool:
    """Return ``True`` if an altitude reading means "no reference body"."""
    return value is None or abs(value) > ABSENT_ALTITUDE_THRESHOLD


# ---------------------------------------------------------------------------
# Enum-like string constants (provisional; values are the schema's enum names)
# ---------------------------------------------------------------------------


class ActorLocomotion:
    """Values for :attr:`ActorState.locomotion`."""

    UNSPECIFIED = "ACTOR_LOCOMOTION_STATE_UNSPECIFIED"
    ON_FOOT = "ACTOR_LOCOMOTION_STATE_ON_FOOT"
    EVA = "ACTOR_LOCOMOTION_STATE_EVA"
    SEATED = "ACTOR_LOCOMOTION_STATE_SEATED"


class ActorCrewRole:
    """Values for :attr:`ActorState.crew_role`."""

    UNSPECIFIED = "ACTOR_CREW_ROLE_UNSPECIFIED"
    PILOT = "ACTOR_CREW_ROLE_PILOT"
    GUNNER = "ACTOR_CREW_ROLE_GUNNER"
    CREW = "ACTOR_CREW_ROLE_CREW"


class VehicleType:
    """Values for :attr:`VehicleState.type`."""

    UNSPECIFIED = "VEHICLE_TYPE_UNSPECIFIED"
    SPACESHIP = "VEHICLE_TYPE_SPACESHIP"
    GROUND = "VEHICLE_TYPE_GROUND"
    GRAVLEV = "VEHICLE_TYPE_GRAVLEV"
    BOAT = "VEHICLE_TYPE_BOAT"


class MasterMode:
    """Values for :attr:`VehicleMasterModeState.mode`."""

    UNSPECIFIED = "VEHICLE_MASTER_MODE_UNSPECIFIED"
    NAVIGATION = "VEHICLE_MASTER_MODE_NAVIGATION"
    SCM = "VEHICLE_MASTER_MODE_SCM"
    STEALTH = "VEHICLE_MASTER_MODE_STEALTH"


class DeploymentState:
    """Gear / VTOL / transformation deployment values."""

    UNSPECIFIED = "VEHICLE_COMPONENT_DEPLOYMENT_STATE_UNSPECIFIED"
    RETRACTED = "VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED"
    DEPLOYING = "VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYING"
    DEPLOYED = "VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED"
    RETRACTING = "VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTING"


class DoorOpenState:
    """Values for :attr:`VehicleDoors.open_state`."""

    UNSPECIFIED = "DOOR_OPEN_STATE_UNSPECIFIED"
    OPENED = "DOOR_OPEN_STATE_OPENED"
    CLOSED = "DOOR_OPEN_STATE_CLOSED"


class DoorLockState:
    """Values for :attr:`VehicleDoors.lock_state`."""

    UNSPECIFIED = "DOOR_LOCK_STATE_UNSPECIFIED"
    UNLOCKED = "DOOR_LOCK_STATE_UNLOCKED"
    LOCKED = "DOOR_LOCK_STATE_LOCKED"


class AnnunciatorState:
    """Warning-light values for each field of :class:`VehicleAnnunciators`."""

    UNSPECIFIED = "ANNUNCIATOR_STATE_UNSPECIFIED"
    NOMINAL = "ANNUNCIATOR_STATE_NOMINAL"
    OFF = "ANNUNCIATOR_STATE_OFF"
    MINOR_FLASHING = "ANNUNCIATOR_STATE_MINOR_FLASHING"
    MINOR_ON = "ANNUNCIATOR_STATE_MINOR_ON"
    MAJOR_FLASHING = "ANNUNCIATOR_STATE_MAJOR_FLASHING"
    MAJOR_ON = "ANNUNCIATOR_STATE_MAJOR_ON"


class CountermeasureType:
    """Values for :attr:`Countermeasure.type`."""

    UNSPECIFIED = "COUNTERMEASURE_TYPE_UNSPECIFIED"
    DECOY = "COUNTERMEASURE_TYPE_DECOY"
    NOISE = "COUNTERMEASURE_TYPE_NOISE"


class GameEventType:
    """Values for :attr:`GameEvent.type`."""

    UNSPECIFIED = "GAME_EVENT_TYPE_UNSPECIFIED"
    ACTOR_SPAWN = "GAME_EVENT_TYPE_ACTOR_SPAWN"
    ACTOR_DEAD = "GAME_EVENT_TYPE_ACTOR_DEAD"
    ACTOR_ENTER_SEAT = "GAME_EVENT_TYPE_ACTOR_ENTER_SEAT"
    ACTOR_LEAVE_SEAT = "GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT"
    ACTOR_RESPAWN = "GAME_EVENT_TYPE_ACTOR_RESPAWN"
    ACTOR_DOWNED = "GAME_EVENT_TYPE_ACTOR_DOWNED"


class TriggerGameActionStatus:
    """Values for :attr:`ActionResult.status` (5.0+ ``TriggerGameAction``)."""

    UNSPECIFIED = "TRIGGER_GAME_ACTION_STATUS_UNSPECIFIED"
    OK = "TRIGGER_GAME_ACTION_STATUS_OK"
    UNKNOWN_ACTION = "TRIGGER_GAME_ACTION_STATUS_UNKNOWN_ACTION"
    MAP_INACTIVE = "TRIGGER_GAME_ACTION_STATUS_MAP_INACTIVE"
    RATE_LIMITED = "TRIGGER_GAME_ACTION_STATUS_RATE_LIMITED"
    FAILED = "TRIGGER_GAME_ACTION_STATUS_FAILED"
    HOLD_NOT_ALLOWED = "TRIGGER_GAME_ACTION_STATUS_HOLD_NOT_ALLOWED"
    FILTERED = "TRIGGER_GAME_ACTION_STATUS_FILTERED"


# ---------------------------------------------------------------------------
# Shared small messages
# ---------------------------------------------------------------------------


@dataclass
class Gauge:
    """A current/max pair (health, oxygen, g-meter, ...). Provisional."""

    current: float | None = None
    max: float | None = None

    @property
    def fraction(self) -> float | None:
        """``current / max`` in 0..1, or ``None`` if it can't be computed."""
        if self.current is None or not self.max:
            return None
        return self.current / self.max


@dataclass
class Availability:
    """Whether a flight-assist setting is available and whether it is on."""

    enabled: bool | None = None
    active: bool | None = None


# ---------------------------------------------------------------------------
# Player (actor)
# ---------------------------------------------------------------------------


@dataclass
class ActorVitals:
    """Player vitals. Provisional.

    Note: ``oxygen`` has been observed on a 0..1 scale while other vitals use
    0..100, and ``body_temperature.max`` is always 100 (use ``current``, in °C).
    """

    health: Gauge | None = None
    oxygen: Gauge | None = None
    hunger: Gauge | None = None
    thirst: Gauge | None = None
    body_temperature: Gauge | None = None
    heart_rate: float | None = None
    gravity: float | None = None
    pressure: float | None = None
    intoxication_level: int | None = None


@dataclass
class ActorState:
    """Player locomotion, seat and wallet. Provisional."""

    locomotion: str | None = None
    crew_role: str | None = None
    seat_name: str | None = None
    #: int64 in the schema; arrives as a JSON string in proto3 JSON.
    uec_balance: int | None = None


@dataclass
class ActorEnvironment:
    """Surroundings of the player. Provisional."""

    external_temperature: float | None = None
    ambient_radiation_rate: float | None = None
    breathable_atmosphere: bool | None = None


@dataclass
class ActorFrame:
    """The player section of a frame. Provisional."""

    vitals: ActorVitals | None = None
    state: ActorState | None = None
    environment: ActorEnvironment | None = None


# ---------------------------------------------------------------------------
# Vehicle (ship)
# ---------------------------------------------------------------------------


@dataclass
class VehicleDoors:
    """Door open/lock state. Provisional."""

    open_state: str | None = None
    lock_state: str | None = None


@dataclass
class VehicleAnnunciators:
    """Warning lights (PWR, WPN, THR, SHLD, ...). Provisional."""

    pwr: str | None = None
    wpn: str | None = None
    thr: str | None = None
    shld: str | None = None
    cool: str | None = None
    qdrv: str | None = None
    radr: str | None = None
    prox: str | None = None
    hit: str | None = None
    misl: str | None = None


@dataclass
class VehicleFlightState:
    """Landed state and deployable components. Provisional."""

    is_landed: bool | None = None
    gear: str | None = None
    vtol: str | None = None
    transformation: str | None = None


@dataclass
class VehicleThrusterBoost:
    """Boost state. Provisional."""

    engaged: bool | None = None
    output: float | None = None
    reserves: float | None = None
    critical: bool | None = None


@dataclass
class VehicleFlightInstruments:
    """Flight instruments: speed, fuel, altitude, heading, ... Provisional.

    ``g_meter.max`` has been observed to be the session *peak* G, not a limit.
    """

    speed: float | None = None
    hydrogen_fuel: float | None = None
    quantum_fuel: float | None = None
    g_meter: Gauge | None = None
    boost: VehicleThrusterBoost | None = None
    altitude: float | None = None
    radar_altitude: float | None = None
    vertical_speed_indicator: float | None = None
    atmospheric_density: float | None = None
    heading: float | None = None


@dataclass
class VehicleFlightSettings:
    """Flight-assist (IFCS) settings and HUD options. Provisional."""

    ifcs_coupled: Availability | None = None
    ifcs_esp: Availability | None = None
    ifcs_gravity_compensation: Availability | None = None
    ifcs_g_safe: Availability | None = None
    ifcs_cruise_mode: Availability | None = None
    ifcs_spacebreak_enables_boost: bool | None = None
    ifcs_speed_limiter: Availability | None = None
    ifcs_proximity_assist: Availability | None = None
    ifcs_proximity_assist_landing: Availability | None = None
    ifcs_stability: Availability | None = None
    ifcs_core: Availability | None = None
    advanced_hud_enabled_scm: bool | None = None
    advanced_hud_enabled_nav: bool | None = None
    advanced_hud_labels: bool | None = None
    course_prediction: bool | None = None
    ifcs_wind_compensation: Availability | None = None
    ifcs_g_safe_disabled_by_boost: bool | None = None
    ifcs_command_behaviour: Availability | None = None
    flight_light_amplification: bool | None = None


@dataclass
class VehicleFlight:
    """Flight state, settings and instruments. Provisional."""

    state: VehicleFlightState | None = None
    settings: VehicleFlightSettings | None = None
    instruments: VehicleFlightInstruments | None = None


@dataclass
class VehiclePowerState:
    """On/off per subsystem. Provisional. No pip or allocation data is reported."""

    powerplants: bool | None = None
    engines: bool | None = None
    weapons: bool | None = None
    coolers: bool | None = None
    life_support: bool | None = None
    gravity_generators: bool | None = None
    sensors: bool | None = None
    shield_generators: bool | None = None
    shield_emitters: bool | None = None


@dataclass
class VehicleShields:
    """Shield level and per-face levels. Provisional.

    ``faces`` length follows the ship's shield face layout (1 = bubble,
    4 = quadrants, ...). Face order is not documented.
    """

    level: float | None = None
    faces: list[float] = field(default_factory=list)


@dataclass
class VehicleMasterModeState:
    """Master mode (SCM / NAV / stealth) and spool state. Provisional."""

    mode: str | None = None
    spooled: bool | None = None


@dataclass
class VehicleState:
    """Ship identity and status. Provisional."""

    name: str | None = None
    class_name: str | None = None
    manufacturer: str | None = None
    type: str | None = None
    lights_enabled: bool | None = None
    doors: VehicleDoors | None = None
    annunciators: VehicleAnnunciators | None = None
    flight: VehicleFlight | None = None
    power: VehiclePowerState | None = None
    shields: VehicleShields | None = None
    health: float | None = None
    master_mode: VehicleMasterModeState | None = None


@dataclass
class VehicleFrame:
    """The vehicle section of a frame. Absent when not in a vehicle. Provisional."""

    state: VehicleState | None = None


# ---------------------------------------------------------------------------
# Weapons
# ---------------------------------------------------------------------------


@dataclass
class WeaponsSettings:
    """Weapon HUD / pip settings. Provisional."""

    fallback_convergence_distance: bool | None = None
    magnified_ui: bool | None = None
    precision_lines: bool | None = None
    staggered_fire: bool | None = None
    use_lag_pips: bool | None = None
    use_single_pips: bool | None = None
    use_fading_pips: bool | None = None
    gimbals_locked: bool | None = None


@dataclass
class WeaponState:
    """One weapon's power / readiness. Provisional."""

    name: str | None = None
    is_powered: bool | None = None
    ready_to_fire: bool | None = None
    contained_in_preset: bool | None = None


@dataclass
class Countermeasure:
    """Countermeasure count by type (decoy, noise). Provisional."""

    type: str | None = None
    amount: int | None = None


@dataclass
class WeaponsFrame:
    """The weapons section of a frame. Provisional."""

    settings: WeaponsSettings | None = None
    preset_index: int | None = None
    preset_name: str | None = None
    weapons: list[WeaponState] = field(default_factory=list)
    countermeasures: list[Countermeasure] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


@dataclass
class GameEvent:
    """A single game event (spawn, death, downed, respawn, seat changes). Provisional."""

    type: str | None = None


@dataclass
class EventsFrame:
    """Events carried by a frame. Only present on frames that carry events."""

    events: list[GameEvent] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Force feedback and turret
# ---------------------------------------------------------------------------


@dataclass
class AxisFeedback:
    """Resistance and damping for one axis. Provisional."""

    resistance: float | None = None
    damping: float | None = None


@dataclass
class FeedbackAxes:
    """Per-axis feedback for x, y and z. Provisional."""

    x: AxisFeedback | None = None
    y: AxisFeedback | None = None
    z: AxisFeedback | None = None


@dataclass
class ForceFeedbackFrame:
    """Force-feedback section (HOTAS / motion rigs). Provisional; rarely observed."""

    angular: FeedbackAxes | None = None
    linear: FeedbackAxes | None = None
    gunfire: float | None = None
    stick_shaker: float | None = None


@dataclass
class TurretFrame:
    """Turret section. Provisional; rarely observed."""

    light_amplification: bool | None = None


# ---------------------------------------------------------------------------
# Top-level frame
# ---------------------------------------------------------------------------


@dataclass
class TriggerableAction:
    """One allowlisted action from ``ListTriggerableActions`` (5.0+). Provisional."""

    action_name: str | None = None
    category: str | None = None
    holdable: bool | None = None


@dataclass
class ActionResult:
    """Result of ``TriggerGameAction`` (5.0+). Provisional."""

    status: str | None = None
    message: str | None = None

    @property
    def ok(self) -> bool:
        return self.status == TriggerGameActionStatus.OK


@dataclass
class TelemetryFrame:
    """One full snapshot from the telemetry stream. Provisional.

    Each frame is a full snapshot, not a delta. ``vehicle`` and ``weapons``
    are absent when the player is not in a vehicle; ``events`` is only present
    on frames that carry events.
    """

    actor: ActorFrame | None = None
    vehicle: VehicleFrame | None = None
    weapons: WeaponsFrame | None = None
    events: EventsFrame | None = None
    force_feedback: ForceFeedbackFrame | None = None
    turret: TurretFrame | None = None
    #: Top-level protobuf tags the decoder did not recognise. Empty on mock frames.
    unknown_fields: dict[int, Any] = field(default_factory=dict)

    def to_dict(self, *, drop_none: bool = True) -> dict[str, Any]:
        """Convert to nested plain dicts/lists.

        With ``drop_none=True`` (default) unreported fields are omitted, which
        roughly matches proto3 JSON output.
        """
        result = _to_plain(self, drop_none=drop_none)
        assert isinstance(result, dict)
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> TelemetryFrame:
        """Build a frame from :meth:`to_dict` output. Unknown keys are ignored."""
        if not data:
            return cls()
        return _from_dict(cls, data)


def _to_plain(value: Any, *, drop_none: bool) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        out: dict[str, Any] = {}
        for f in fields(value):
            if f.name == "unknown_fields":
                continue
            v = getattr(value, f.name)
            if v is None and drop_none:
                continue
            out[f.name] = _to_plain(v, drop_none=drop_none)
        return out
    if isinstance(value, (list, tuple)):
        return [_to_plain(v, drop_none=drop_none) for v in value]
    return value


def _from_dict(cls: type, data: dict[str, Any]) -> Any:
    hints = get_type_hints(cls)
    kwargs: dict[str, Any] = {}
    for f in fields(cls):
        if f.name not in data or f.name == "unknown_fields":
            continue
        kwargs[f.name] = _convert(hints.get(f.name, Any), data[f.name])
    return cls(**kwargs)


def _convert(typ: Any, value: Any) -> Any:
    if value is None:
        return None
    origin = get_origin(typ)
    if origin in (Union, getattr(__import__("types"), "UnionType", Union)):
        args = [a for a in get_args(typ) if a is not type(None)]
        if len(args) == 1:
            return _convert(args[0], value)
    if origin in (list, tuple):
        inner = get_args(typ)[0] if get_args(typ) else Any
        return [_convert(inner, v) for v in value]
    if isinstance(typ, type) and is_dataclass(typ) and isinstance(value, dict):
        return _from_dict(typ, value)
    return value
