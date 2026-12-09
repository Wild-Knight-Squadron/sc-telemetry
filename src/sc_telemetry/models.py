"""Typed data models for Star Citizen local telemetry frames.

.. warning::
   **All models in this module are provisional.** Star Citizen's telemetry
   service is undocumented by CIG. The fields below follow the schema that
   community reverse-engineering has reported for the
   ``sc.game.telemetry.v1`` gRPC API. Field names, units and even whole
   sections may change before or after the 5.0 release.

Conventions used throughout:

* **Message fields** (nested objects, including optional proto3 messages)
  default to ``None``, meaning the parent did not carry that sub-message.
  An optional message can still arrive *empty* (for example ``g_meter`` as
  ``{}`` while the engines are off). That is represented as an instance
  whose implicit scalars have proto3 defaults (``0`` / ``False`` / ``""``),
  which is distinct from ``None``.
* **Implicit proto3 scalars** (bool, number, string, enum *without*
  ``optional``) have no presence. When the parent message is present and
  the field is omitted on the wire, the decoder fills the proto3 default
  (``False``, ``0``, ``""``, or the enum's ``_UNSPECIFIED`` value). A
  reported ``0`` / ``False`` is therefore indistinguishable from "not sent".
* **Optional scalars** (``optional`` / explicit presence: currently
  ``gear``, ``vtol``, ``transformation``) stay ``None`` when omitted.
* Enum-like values are plain strings using the schema's enum names
  (for example ``"ACTOR_LOCOMOTION_STATE_SEATED"``). Unknown future values
  are preserved rather than rejected.
* The models are plain dataclasses with no third-party dependencies.

Units observed on 4.10.3 LIVE (Wine):

* ``oxygen``: fraction in 0..1 (use :attr:`ActorVitals.oxygen_percent`).
* ``health``, ``hunger``, ``thirst``: 0..100.
* ``body_temperature.current``: °C; ``max`` is reported as 100.
* ``heart_rate``: beats per minute.
* ``gravity``: g (1.0 at rest on a 1 g pad).
* ``pressure``: about 1.0 (likely atmospheres).
* ``ambient_radiation_rate``: 0 when none; omitted (then default 0) in many
  indoor frames.
* ``speed``, ``vertical_speed_indicator``: metres per second.
* ``heading``: 0..360 degrees; north has been observed as **360**. Use
  :attr:`VehicleFlightInstruments.heading_normalized` for 0..360 with 0 =
  north; the raw field is kept as sent.
* ``hydrogen_fuel`` / ``quantum_fuel``: fraction in 0..1; hydrogen is
  absent (omitted → 0) while the engines are off.
* ``altitude`` / ``radar_altitude``: metres, or ``FLT_MAX`` (~3.4e38) when
  there is no reference body. 4.10.3 sends ``FLT_MAX`` for ``altitude`` on
  every vehicle frame, including landed; fall back to ``radar_altitude``.
* ``atmospheric_density``: 0 in vacuum.

Entity ids: vehicle ``name``, ``seat_name`` and weapon ``name`` carry a
trailing ``_<digits>`` suffix (for example
``AEGS_Gladius_Dunlevy_937825389510``). ``class_name`` has no suffix.
These ids look **per-session**, not stable across launches. See
:func:`entity_id` and :func:`strip_entity_id`.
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
    "WireMessage",
    "entity_id",
    "is_absent_altitude",
    "short_enum_label",
    "strip_entity_id",
]

#: ``altitude`` / ``radar_altitude`` are reported as ``FLT_MAX`` when there is
#: no reference body. Any absolute value above this threshold means "absent".
ABSENT_ALTITUDE_THRESHOLD = 1e30

_ENTITY_ID_SUFFIX = re.compile(r"_(\d{9,})$")

# Longest prefixes first so GAME_EVENT_TYPE_ wins over a shorter guess.
_ENUM_PREFIXES = (
    "VEHICLE_COMPONENT_DEPLOYMENT_STATE_",
    "TRIGGER_GAME_ACTION_STATUS_",
    "ACTOR_LOCOMOTION_STATE_",
    "VEHICLE_MASTER_MODE_",
    "ANNUNCIATOR_STATE_",
    "COUNTERMEASURE_TYPE_",
    "ACTOR_CREW_ROLE_",
    "DOOR_OPEN_STATE_",
    "DOOR_LOCK_STATE_",
    "GAME_EVENT_TYPE_",
    "VEHICLE_TYPE_",
)


def entity_id(name: str | None) -> int | None:
    """Return the trailing numeric entity id, or ``None``.

    These ids appear to be **per-session** (they change across launches).
    ``class_name`` is not suffixed.
    """
    if name is None:
        return None
    match = _ENTITY_ID_SUFFIX.search(name)
    return int(match.group(1)) if match else None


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


def short_enum_label(value: str | None) -> str:
    """Strip the schema enum-type prefix for display.

    ``GAME_EVENT_TYPE_ACTOR_ENTER_SEAT`` → ``ACTOR_ENTER_SEAT`` (not ``SEAT``).
    ``ACTOR_LOCOMOTION_STATE_ON_FOOT`` → ``ON_FOOT`` (not ``FOOT``).
    """
    if not value:
        return "—"
    for prefix in _ENUM_PREFIXES:
        if value.startswith(prefix):
            return value[len(prefix) :]
    return value


def _percent_0_1(gauge: Gauge | None) -> float | None:
    if gauge is None or gauge.current is None:
        return None
    return gauge.current * 100.0


def _percent_0_100(gauge: Gauge | None) -> float | None:
    if gauge is None or gauge.current is None:
        return None
    return gauge.current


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
    """Values for :attr:`VehicleMasterModeState.mode`. 5.0-only on the wire."""

    UNSPECIFIED = "VEHICLE_MASTER_MODE_UNSPECIFIED"
    NAVIGATION = "VEHICLE_MASTER_MODE_NAVIGATION"
    SCM = "VEHICLE_MASTER_MODE_SCM"
    STEALTH = "VEHICLE_MASTER_MODE_STEALTH"


class DeploymentState:
    """Gear / VTOL / transformation deployment values (optional on the wire)."""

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
class WireMessage:
    """Base for decoded protobuf messages.

    ``unknown_fields`` maps unrecognized tags to a JSON-friendly value. It is
    keyword-only so existing positional constructors keep working.
    """

    unknown_fields: dict[int, Any] = field(
        default_factory=dict, repr=False, compare=False, kw_only=True
    )


@dataclass
class Gauge(WireMessage):
    """A current/max pair (health, oxygen, g-meter, ...). Provisional.

    proto3: both fields are implicit floats. A present-but-empty ``Gauge``
    (``g_meter {}``) decodes as ``current=0``, ``max=0``, which is distinct
    from the parent leaving the message absent (``None``). A reported health
    of 0 omits ``current`` on the wire and also becomes ``0.0`` once the
    parent ``Gauge`` is present.
    """

    current: float | None = None
    max: float | None = None

    @property
    def fraction(self) -> float | None:
        """``current / max`` in 0..1, or ``None`` if it can't be computed."""
        if self.current is None or not self.max:
            return None
        return self.current / self.max


@dataclass
class Availability(WireMessage):
    """Whether a flight-assist setting is available and whether it is on."""

    enabled: bool | None = None
    active: bool | None = None


# ---------------------------------------------------------------------------
# Player (actor)
# ---------------------------------------------------------------------------


@dataclass
class ActorVitals(WireMessage):
    """Player vitals. Provisional.

    Scales (4.10.3 LIVE): ``oxygen`` 0..1; ``health`` / ``hunger`` /
    ``thirst`` 0..100; ``body_temperature.current`` in °C with ``max``
    reported as 100; ``heart_rate`` bpm; ``gravity`` in g; ``pressure``
    ~1.0 (likely atm); ``intoxication_level`` is an implicit int32 (0 when
    omitted).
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

    @property
    def health_percent(self) -> float | None:
        """Health on a 0..100 scale."""
        return _percent_0_100(self.health)

    @property
    def oxygen_percent(self) -> float | None:
        """Oxygen on a 0..100 scale (wire value is 0..1)."""
        return _percent_0_1(self.oxygen)

    @property
    def hunger_percent(self) -> float | None:
        return _percent_0_100(self.hunger)

    @property
    def thirst_percent(self) -> float | None:
        return _percent_0_100(self.thirst)


@dataclass
class ActorState(WireMessage):
    """Player locomotion, seat and wallet. Provisional.

    ``crew_role`` and ``seat_name`` are implicit: omitted while on foot they
    decode as ``UNSPECIFIED`` / ``""``. After leaving a seat they lag (~5 s)
    behind the vehicle section; prefer :func:`sc_telemetry.tracking.is_seated`.

    ``uec_balance`` is account-identifying; recordings can strip it with
    ``--redact``. Entity ids on ``seat_name`` are per-session.
    """

    locomotion: str | None = None
    crew_role: str | None = None
    seat_name: str | None = None
    #: int64 in the schema; arrives as a JSON string in proto3 JSON.
    uec_balance: int | None = None

    @property
    def entity_id(self) -> int | None:
        """Per-session id parsed from :attr:`seat_name`."""
        return entity_id(self.seat_name)

    @property
    def seat_id(self) -> int | None:
        return self.entity_id


@dataclass
class ActorEnvironment(WireMessage):
    """Surroundings of the player. Provisional.

    ``external_temperature`` °C; ``ambient_radiation_rate`` 0 when none
    (implicit float); ``breathable_atmosphere`` implicit bool.
    """

    external_temperature: float | None = None
    ambient_radiation_rate: float | None = None
    breathable_atmosphere: bool | None = None


@dataclass
class ActorFrame(WireMessage):
    """The player section of a frame. Provisional."""

    vitals: ActorVitals | None = None
    state: ActorState | None = None
    environment: ActorEnvironment | None = None


# ---------------------------------------------------------------------------
# Vehicle (ship)
# ---------------------------------------------------------------------------


@dataclass
class VehicleDoors(WireMessage):
    """Door open/lock state. Provisional. Optional message (None if omitted)."""

    open_state: str | None = None
    lock_state: str | None = None


@dataclass
class VehicleAnnunciators(WireMessage):
    """Warning lights (PWR, WPN, THR, SHLD, ...). Provisional.

    Optional message. ``prox`` has been observed to flicker rapidly in flight;
    see :class:`sc_telemetry.tracking.HoldDebouncer`.
    """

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
class VehicleFlightState(WireMessage):
    """Landed state and deployable components. Provisional.

    ``is_landed`` is an implicit bool (``False`` / omitted while airborne).
    ``gear``, ``vtol`` and ``transformation`` are optional enums and stay
    ``None`` when the ship has no such component or the field was not sent.
    """

    is_landed: bool | None = None
    gear: str | None = None
    vtol: str | None = None
    transformation: str | None = None


@dataclass
class VehicleThrusterBoost(WireMessage):
    """Boost state. Provisional. ``output`` / ``reserves`` are fractions 0..1."""

    engaged: bool | None = None
    output: float | None = None
    reserves: float | None = None
    critical: bool | None = None


@dataclass
class VehicleFlightInstruments(WireMessage):
    """Flight instruments: speed, fuel, altitude, heading, ... Provisional.

    * ``speed`` / ``vertical_speed_indicator``: m/s.
    * ``hydrogen_fuel`` / ``quantum_fuel``: fraction 0..1. Hydrogen is omitted
      (then 0) while the engines are off.
    * ``g_meter`` is an **optional** message. Present-but-empty (engines off)
      is ``Gauge(0, 0)``; absent is ``None``. ``g_meter.max`` is a session
      peak, not a limit.
    * ``altitude`` / ``radar_altitude``: metres, or ``FLT_MAX`` if no
      reference. 4.10.3 sets ``altitude`` to ``FLT_MAX`` on every vehicle
      frame; use :attr:`reported_altitude`.
    * ``heading``: 0..360; north may be 360. See :attr:`heading_normalized`.
    * ``atmospheric_density``: 0 in vacuum.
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

    @property
    def heading_normalized(self) -> float | None:
        """Heading in [0, 360) with north as 0 (raw 360 becomes 0)."""
        if self.heading is None:
            return None
        return float(self.heading) % 360.0

    @property
    def reported_altitude(self) -> float | None:
        """Altitude in metres, falling back to radar when ``altitude`` is FLT_MAX."""
        if not is_absent_altitude(self.altitude):
            return self.altitude
        if not is_absent_altitude(self.radar_altitude):
            return self.radar_altitude
        return None

    @property
    def hydrogen_fuel_percent(self) -> float | None:
        if self.hydrogen_fuel is None:
            return None
        return self.hydrogen_fuel * 100.0

    @property
    def quantum_fuel_percent(self) -> float | None:
        if self.quantum_fuel is None:
            return None
        return self.quantum_fuel * 100.0


@dataclass
class VehicleFlightSettings(WireMessage):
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
class VehicleFlight(WireMessage):
    """Flight state, settings and instruments. Optional message."""

    state: VehicleFlightState | None = None
    settings: VehicleFlightSettings | None = None
    instruments: VehicleFlightInstruments | None = None


@dataclass
class VehiclePowerState(WireMessage):
    """On/off per subsystem. Provisional. Optional message.

    Implicit bools: ``False`` (omitted) means off. No pip or allocation data
    is reported.
    """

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
class VehicleShields(WireMessage):
    """Shield level and per-face levels. **5.0-only**; absent on 4.10.3 LIVE.

    ``faces`` length follows the ship's shield face layout (1 = bubble,
    4 = quadrants, ...). Face order is not documented.
    """

    level: float | None = None
    faces: list[float] = field(default_factory=list)


@dataclass
class VehicleMasterModeState(WireMessage):
    """Master mode (SCM / NAV / stealth). **5.0-only**; absent on 4.10.3 LIVE."""

    mode: str | None = None
    spooled: bool | None = None


@dataclass
class VehicleState(WireMessage):
    """Ship identity and status. Provisional.

    ``name`` includes a per-session entity-id suffix; ``class_name`` does not.
    ``shields``, ``health`` and ``master_mode`` are **5.0-only** (always
    ``None`` on 4.10.3 LIVE). ``doors``, ``annunciators``, ``flight`` and
    ``power`` are optional messages.
    """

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

    @property
    def entity_id(self) -> int | None:
        """Per-session id parsed from :attr:`name`."""
        return entity_id(self.name)

    @property
    def vehicle_id(self) -> int | None:
        return self.entity_id


@dataclass
class VehicleFrame(WireMessage):
    """The vehicle section of a frame. Absent when not in a vehicle. Provisional."""

    state: VehicleState | None = None


# ---------------------------------------------------------------------------
# Weapons
# ---------------------------------------------------------------------------


@dataclass
class WeaponsSettings(WireMessage):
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
class WeaponState(WireMessage):
    """One weapon's power / readiness. Provisional.

    ``name`` carries a per-session entity-id suffix. ``ready_to_fire`` is an
    implicit bool (``False`` when omitted).
    """

    name: str | None = None
    is_powered: bool | None = None
    ready_to_fire: bool | None = None
    contained_in_preset: bool | None = None

    @property
    def entity_id(self) -> int | None:
        return entity_id(self.name)


@dataclass
class Countermeasure(WireMessage):
    """Countermeasure count by type (decoy, noise). Provisional."""

    type: str | None = None
    amount: int | None = None


@dataclass
class WeaponsFrame(WireMessage):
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
class GameEvent(WireMessage):
    """A single game event (spawn, death, downed, respawn, seat changes). Provisional."""

    type: str | None = None


@dataclass
class EventsFrame(WireMessage):
    """Events carried by a frame. Only present on frames that carry events."""

    events: list[GameEvent] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Force feedback and turret
# ---------------------------------------------------------------------------


@dataclass
class AxisFeedback(WireMessage):
    """Resistance and damping for one axis. Provisional."""

    resistance: float | None = None
    damping: float | None = None


@dataclass
class FeedbackAxes(WireMessage):
    """Per-axis feedback for x, y and z. Provisional."""

    x: AxisFeedback | None = None
    y: AxisFeedback | None = None
    z: AxisFeedback | None = None


@dataclass
class ForceFeedbackFrame(WireMessage):
    """Force-feedback section (HOTAS / motion rigs). Provisional; rarely observed."""

    angular: FeedbackAxes | None = None
    linear: FeedbackAxes | None = None
    gunfire: float | None = None
    stick_shaker: float | None = None


@dataclass
class TurretFrame(WireMessage):
    """Turret section. Provisional; rarely observed."""

    light_amplification: bool | None = None


# ---------------------------------------------------------------------------
# Top-level frame
# ---------------------------------------------------------------------------


@dataclass
class TriggerableAction(WireMessage):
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
class TelemetryFrame(WireMessage):
    """One full snapshot from the telemetry stream. Provisional.

    Each frame is a full snapshot, not a delta. ``vehicle`` and ``weapons``
    are absent when the player is not in a vehicle; ``events`` is only present
    on frames that carry events.

    ``raw`` holds the original protobuf bytes when the live client (or a
    recording with ``raw=True``) provided them. It is not part of the schema
    and is omitted from :meth:`to_dict` unless ``include_raw`` is set.
    """

    actor: ActorFrame | None = None
    vehicle: VehicleFrame | None = None
    weapons: WeaponsFrame | None = None
    events: EventsFrame | None = None
    force_feedback: ForceFeedbackFrame | None = None
    turret: TurretFrame | None = None
    raw: bytes | None = field(default=None, repr=False, compare=False, kw_only=True)

    def to_dict(self, *, drop_none: bool = True, include_raw: bool = False) -> dict[str, Any]:
        """Convert to nested plain dicts/lists.

        With ``drop_none=True`` (default) unreported optional fields are
        omitted. ``unknown_fields`` is included when non-empty.
        """
        result = _to_plain(self, drop_none=drop_none, include_raw=include_raw)
        assert isinstance(result, dict)
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> TelemetryFrame:
        """Build a frame from :meth:`to_dict` output. Unknown keys are ignored."""
        if not data:
            return cls()
        return _from_dict(cls, data)


def _to_plain(value: Any, *, drop_none: bool, include_raw: bool = False) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        out: dict[str, Any] = {}
        for f in fields(value):
            if f.name == "raw" and not include_raw:
                continue
            v = getattr(value, f.name)
            if f.name == "unknown_fields":
                if v:
                    out[f.name] = {str(k): _to_plain(x, drop_none=drop_none) for k, x in v.items()}
                continue
            if v is None and drop_none:
                continue
            out[f.name] = _to_plain(v, drop_none=drop_none, include_raw=include_raw)
        return out
    if isinstance(value, (list, tuple)):
        return [_to_plain(v, drop_none=drop_none, include_raw=include_raw) for v in value]
    if isinstance(value, bytes):
        import base64

        return base64.b64encode(value).decode("ascii")
    return value


def _from_dict(cls: type, data: dict[str, Any]) -> Any:
    hints = get_type_hints(cls)
    kwargs: dict[str, Any] = {}
    for f in fields(cls):
        if f.name not in data:
            continue
        if f.name == "raw":
            raw = data[f.name]
            if isinstance(raw, str):
                import base64

                kwargs[f.name] = base64.b64decode(raw)
            elif isinstance(raw, bytes):
                kwargs[f.name] = raw
            continue
        if f.name == "unknown_fields":
            raw_u = data[f.name]
            if isinstance(raw_u, dict):
                kwargs[f.name] = {int(k): v for k, v in raw_u.items()}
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
