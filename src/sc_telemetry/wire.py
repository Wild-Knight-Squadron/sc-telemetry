"""Pure-Python protobuf codec for ``sc.game.telemetry.v1`` stream frames.

The field numbers, types and enum names below are a community reconstruction of
the wire format (see the project README). This module does **not** ship CIG
``.proto`` files or generated stubs. Unknown tags are recorded on
``unknown_fields`` at every nesting level.
"""

from __future__ import annotations

import struct
from collections.abc import Iterator
from typing import Any

from .exceptions import TelemetryDecodeError
from .models import (
    ActorCrewRole,
    ActorEnvironment,
    ActorFrame,
    ActorLocomotion,
    ActorState,
    ActorVitals,
    AnnunciatorState,
    Availability,
    AxisFeedback,
    Countermeasure,
    CountermeasureType,
    DeploymentState,
    DoorLockState,
    DoorOpenState,
    EventsFrame,
    FeedbackAxes,
    ForceFeedbackFrame,
    GameEvent,
    GameEventType,
    Gauge,
    MasterMode,
    TelemetryFrame,
    TriggerableAction,
    TriggerGameActionStatus,
    TurretFrame,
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
    WeaponsSettings,
    WeaponState,
)

__all__ = [
    "decode_list_actions_response",
    "decode_stream_response",
    "decode_trigger_response",
    "encode_list_actions_response",
    "encode_stream_response",
    "encode_trigger_request",
    "encode_trigger_response",
    "iter_fields",
]

# ---------------------------------------------------------------------------
# Wire primitives
# ---------------------------------------------------------------------------

_WT_VARINT = 0
_WT_FIXED64 = 1
_WT_LEN = 2
_WT_FIXED32 = 5


def encode_varint(value: int) -> bytes:
    if value < 0:
        value &= (1 << 64) - 1
    out = bytearray()
    while value > 0x7F:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value & 0x7F)
    return bytes(out)


def decode_varint(data: bytes, i: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while True:
        if i >= len(data):
            raise TelemetryDecodeError("truncated varint")
        b = data[i]
        i += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, i
        shift += 7
        if shift > 63:
            raise TelemetryDecodeError("varint too long")


def _to_int64(n: int) -> int:
    n &= (1 << 64) - 1
    if n >= (1 << 63):
        return n - (1 << 64)
    return n


def _tag(field: int, wire_type: int) -> bytes:
    return encode_varint((field << 3) | wire_type)


def _ld(payload: bytes) -> bytes:
    return encode_varint(len(payload)) + payload


def iter_fields(
    data: bytes, start: int = 0, end: int | None = None
) -> Iterator[tuple[int, int, Any]]:
    """Yield ``(field_number, wire_type, value)`` from a protobuf message blob."""
    i = start
    limit = len(data) if end is None else end
    while i < limit:
        tag, i = decode_varint(data, i)
        field, wt = tag >> 3, tag & 7
        if wt == _WT_VARINT:
            val, i = decode_varint(data, i)
            yield field, wt, val
        elif wt == _WT_FIXED64:
            if i + 8 > limit:
                raise TelemetryDecodeError("truncated fixed64")
            yield field, wt, data[i : i + 8]
            i += 8
        elif wt == _WT_LEN:
            ln, i = decode_varint(data, i)
            if i + ln > limit:
                raise TelemetryDecodeError("truncated length-delimited field")
            yield field, wt, data[i : i + ln]
            i += ln
        elif wt == _WT_FIXED32:
            if i + 4 > limit:
                raise TelemetryDecodeError("truncated fixed32")
            yield field, wt, data[i : i + 4]
            i += 4
        else:
            raise TelemetryDecodeError(f"unsupported wire type {wt} at field {field}")


def _f32(raw: bytes) -> float:
    return struct.unpack("<f", raw)[0]


def _f64(raw: bytes) -> float:
    return struct.unpack("<d", raw)[0]


def _pack_f32(value: float) -> bytes:
    return struct.pack("<f", float(value))


# ---------------------------------------------------------------------------
# Enum maps (number -> schema name)
# ---------------------------------------------------------------------------


def _enum_map(*pairs: tuple[int, str]) -> dict[int, str]:
    return dict(pairs)


def _enum_reverse(fwd: dict[int, str]) -> dict[str, int]:
    return {name: n for n, name in fwd.items()}


LOCOMOTION = _enum_map(
    (0, ActorLocomotion.UNSPECIFIED),
    (1, ActorLocomotion.ON_FOOT),
    (2, ActorLocomotion.EVA),
    (3, ActorLocomotion.SEATED),
)
CREW_ROLE = _enum_map(
    (0, ActorCrewRole.UNSPECIFIED),
    (1, ActorCrewRole.PILOT),
    (2, ActorCrewRole.GUNNER),
    (3, ActorCrewRole.CREW),
)
VEHICLE_TYPE = _enum_map(
    (0, VehicleType.UNSPECIFIED),
    (1, VehicleType.SPACESHIP),
    (2, VehicleType.GROUND),
    (3, VehicleType.GRAVLEV),
    (4, VehicleType.BOAT),
)
MASTER_MODE = _enum_map(
    (0, MasterMode.UNSPECIFIED),
    (1, MasterMode.NAVIGATION),
    (2, MasterMode.SCM),
    (3, MasterMode.STEALTH),
)
DEPLOYMENT = _enum_map(
    (0, DeploymentState.UNSPECIFIED),
    (1, DeploymentState.RETRACTED),
    (2, DeploymentState.DEPLOYING),
    (3, DeploymentState.DEPLOYED),
    (4, DeploymentState.RETRACTING),
)
DOOR_OPEN = _enum_map(
    (0, DoorOpenState.UNSPECIFIED),
    (1, DoorOpenState.OPENED),
    (2, DoorOpenState.CLOSED),
)
DOOR_LOCK = _enum_map(
    (0, DoorLockState.UNSPECIFIED),
    (1, DoorLockState.UNLOCKED),
    (2, DoorLockState.LOCKED),
)
ANNUNCIATOR = _enum_map(
    (0, AnnunciatorState.UNSPECIFIED),
    (1, AnnunciatorState.NOMINAL),
    (2, AnnunciatorState.OFF),
    (3, AnnunciatorState.MINOR_FLASHING),
    (4, AnnunciatorState.MINOR_ON),
    (5, AnnunciatorState.MAJOR_FLASHING),
    (6, AnnunciatorState.MAJOR_ON),
)
CM_TYPE = _enum_map(
    (0, CountermeasureType.UNSPECIFIED),
    (1, CountermeasureType.DECOY),
    (2, CountermeasureType.NOISE),
)
GAME_EVENT = _enum_map(
    (0, GameEventType.UNSPECIFIED),
    (1, GameEventType.ACTOR_SPAWN),
    (2, GameEventType.ACTOR_DEAD),
    (3, GameEventType.ACTOR_ENTER_SEAT),
    (4, GameEventType.ACTOR_LEAVE_SEAT),
    (5, GameEventType.ACTOR_RESPAWN),
    (6, GameEventType.ACTOR_DOWNED),
)
ACTION_STATUS = _enum_map(
    (0, TriggerGameActionStatus.UNSPECIFIED),
    (1, TriggerGameActionStatus.OK),
    (2, TriggerGameActionStatus.UNKNOWN_ACTION),
    (3, TriggerGameActionStatus.MAP_INACTIVE),
    (4, TriggerGameActionStatus.RATE_LIMITED),
    (5, TriggerGameActionStatus.FAILED),
    (6, TriggerGameActionStatus.HOLD_NOT_ALLOWED),
    (7, TriggerGameActionStatus.FILTERED),
)

# ---------------------------------------------------------------------------
# Message specs: field_number -> (attr, kind, extra) or (attr, kind, extra, optional)
# kind: bool, int32, int64, uint32, float, string, enum, msg, repeated_msg, repeated_float
# A 4th True marks proto3 `optional` / presence (keep None when omitted).
# Nested messages always have presence.
# ---------------------------------------------------------------------------

GAUGE = {
    1: ("current", "float", None),
    2: ("max", "float", None),
}
AVAIL = {
    1: ("enabled", "bool", None),
    2: ("active", "bool", None),
}
ACTOR_VITALS = {
    1: ("health", "msg", (GAUGE, Gauge)),
    2: ("oxygen", "msg", (GAUGE, Gauge)),
    3: ("hunger", "msg", (GAUGE, Gauge)),
    4: ("thirst", "msg", (GAUGE, Gauge)),
    5: ("body_temperature", "msg", (GAUGE, Gauge)),
    7: ("heart_rate", "float", None),
    8: ("gravity", "float", None),
    9: ("pressure", "float", None),
    10: ("intoxication_level", "int32", None),
}
ACTOR_STATE = {
    1: ("locomotion", "enum", LOCOMOTION),
    2: ("crew_role", "enum", CREW_ROLE),
    3: ("seat_name", "string", None),
    4: ("uec_balance", "int64", None),
}
ACTOR_ENV = {
    1: ("external_temperature", "float", None),
    2: ("ambient_radiation_rate", "float", None),
    3: ("breathable_atmosphere", "bool", None),
}
ACTOR_FRAME = {
    1: ("vitals", "msg", (ACTOR_VITALS, ActorVitals)),
    2: ("state", "msg", (ACTOR_STATE, ActorState)),
    3: ("environment", "msg", (ACTOR_ENV, ActorEnvironment)),
}
DOORS = {
    1: ("open_state", "enum", DOOR_OPEN),
    2: ("lock_state", "enum", DOOR_LOCK),
}
ANNUNCIATORS = {
    1: ("pwr", "enum", ANNUNCIATOR),
    2: ("wpn", "enum", ANNUNCIATOR),
    3: ("thr", "enum", ANNUNCIATOR),
    4: ("shld", "enum", ANNUNCIATOR),
    5: ("cool", "enum", ANNUNCIATOR),
    6: ("qdrv", "enum", ANNUNCIATOR),
    7: ("radr", "enum", ANNUNCIATOR),
    8: ("prox", "enum", ANNUNCIATOR),
    9: ("hit", "enum", ANNUNCIATOR),
    10: ("misl", "enum", ANNUNCIATOR),
}
FLIGHT_STATE = {
    1: ("is_landed", "bool", None),
    2: ("gear", "enum", DEPLOYMENT, True),
    3: ("vtol", "enum", DEPLOYMENT, True),
    4: ("transformation", "enum", DEPLOYMENT, True),
}
BOOST = {
    1: ("engaged", "bool", None),
    2: ("output", "float", None),
    3: ("reserves", "float", None),
    4: ("critical", "bool", None),
}
INSTRUMENTS = {
    1: ("speed", "float", None),
    2: ("hydrogen_fuel", "float", None),
    3: ("quantum_fuel", "float", None),
    4: ("g_meter", "msg", (GAUGE, Gauge)),
    5: ("boost", "msg", (BOOST, VehicleThrusterBoost)),
    6: ("altitude", "float", None),
    7: ("radar_altitude", "float", None),
    8: ("vertical_speed_indicator", "float", None),
    9: ("atmospheric_density", "float", None),
    10: ("heading", "float", None),
}
FLIGHT_SETTINGS = {
    1: ("ifcs_coupled", "msg", (AVAIL, Availability)),
    2: ("ifcs_esp", "msg", (AVAIL, Availability)),
    3: ("ifcs_gravity_compensation", "msg", (AVAIL, Availability)),
    4: ("ifcs_g_safe", "msg", (AVAIL, Availability)),
    5: ("ifcs_cruise_mode", "msg", (AVAIL, Availability)),
    6: ("ifcs_spacebreak_enables_boost", "bool", None),
    7: ("ifcs_speed_limiter", "msg", (AVAIL, Availability)),
    8: ("ifcs_proximity_assist", "msg", (AVAIL, Availability)),
    9: ("ifcs_proximity_assist_landing", "msg", (AVAIL, Availability)),
    10: ("ifcs_stability", "msg", (AVAIL, Availability)),
    11: ("ifcs_core", "msg", (AVAIL, Availability)),
    12: ("advanced_hud_enabled_scm", "bool", None),
    13: ("advanced_hud_enabled_nav", "bool", None),
    14: ("advanced_hud_labels", "bool", None),
    15: ("course_prediction", "bool", None),
    16: ("ifcs_wind_compensation", "msg", (AVAIL, Availability)),
    17: ("ifcs_g_safe_disabled_by_boost", "bool", None),
    18: ("ifcs_command_behaviour", "msg", (AVAIL, Availability)),
    19: ("flight_light_amplification", "bool", None),
}
FLIGHT = {
    1: ("state", "msg", (FLIGHT_STATE, VehicleFlightState)),
    2: ("settings", "msg", (FLIGHT_SETTINGS, VehicleFlightSettings)),
    3: ("instruments", "msg", (INSTRUMENTS, VehicleFlightInstruments)),
}
POWER = {
    1: ("powerplants", "bool", None),
    2: ("engines", "bool", None),
    3: ("weapons", "bool", None),
    4: ("coolers", "bool", None),
    5: ("life_support", "bool", None),
    6: ("gravity_generators", "bool", None),
    7: ("sensors", "bool", None),
    8: ("shield_generators", "bool", None),
    9: ("shield_emitters", "bool", None),
}
SHIELDS = {
    1: ("level", "float", None),
    2: ("faces", "repeated_float", None),
}
MASTER_MODE_STATE = {
    1: ("mode", "enum", MASTER_MODE),
    2: ("spooled", "bool", None),
}
VEHICLE_STATE = {
    1: ("name", "string", None),
    2: ("class_name", "string", None),
    3: ("manufacturer", "string", None),
    4: ("type", "enum", VEHICLE_TYPE),
    5: ("lights_enabled", "bool", None),
    6: ("doors", "msg", (DOORS, VehicleDoors)),
    7: ("annunciators", "msg", (ANNUNCIATORS, VehicleAnnunciators)),
    8: ("flight", "msg", (FLIGHT, VehicleFlight)),
    9: ("power", "msg", (POWER, VehiclePowerState)),
    10: ("shields", "msg", (SHIELDS, VehicleShields)),
    11: ("health", "float", None),
    12: ("master_mode", "msg", (MASTER_MODE_STATE, VehicleMasterModeState)),
}
VEHICLE_FRAME = {
    2: ("state", "msg", (VEHICLE_STATE, VehicleState)),
}
WEAPON_SETTINGS = {
    1: ("fallback_convergence_distance", "bool", None),
    2: ("magnified_ui", "bool", None),
    3: ("precision_lines", "bool", None),
    4: ("staggered_fire", "bool", None),
    5: ("use_lag_pips", "bool", None),
    6: ("use_single_pips", "bool", None),
    7: ("use_fading_pips", "bool", None),
    8: ("gimbals_locked", "bool", None),
}
WEAPON_STATE = {
    1: ("name", "string", None),
    2: ("is_powered", "bool", None),
    3: ("ready_to_fire", "bool", None),
    4: ("contained_in_preset", "bool", None),
}
COUNTERMEASURE = {
    1: ("type", "enum", CM_TYPE),
    2: ("amount", "uint32", None),
}
WEAPONS_FRAME = {
    1: ("settings", "msg", (WEAPON_SETTINGS, WeaponsSettings)),
    2: ("preset_index", "uint32", None),
    3: ("preset_name", "string", None),
    4: ("weapons", "repeated_msg", (WEAPON_STATE, WeaponState)),
    5: ("countermeasures", "repeated_msg", (COUNTERMEASURE, Countermeasure)),
}
GAME_EVENT_MSG = {
    1: ("type", "enum", GAME_EVENT),
}
EVENTS_FRAME = {
    1: ("events", "repeated_msg", (GAME_EVENT_MSG, GameEvent)),
}
AXIS = {
    1: ("resistance", "float", None),
    2: ("damping", "float", None),
}
AXES = {
    1: ("x", "msg", (AXIS, AxisFeedback)),
    2: ("y", "msg", (AXIS, AxisFeedback)),
    3: ("z", "msg", (AXIS, AxisFeedback)),
}
FFB = {
    2: ("angular", "msg", (AXES, FeedbackAxes)),
    3: ("linear", "msg", (AXES, FeedbackAxes)),
    4: ("gunfire", "float", None),
    5: ("stick_shaker", "float", None),
}
TURRET = {
    1: ("light_amplification", "bool", None),
}
STREAM_RESPONSE = {
    3: ("vehicle", "msg", (VEHICLE_FRAME, VehicleFrame)),
    4: ("weapons", "msg", (WEAPONS_FRAME, WeaponsFrame)),
    5: ("events", "msg", (EVENTS_FRAME, EventsFrame)),
    6: ("actor", "msg", (ACTOR_FRAME, ActorFrame)),
    7: ("force_feedback", "msg", (FFB, ForceFeedbackFrame)),
    8: ("turret", "msg", (TURRET, TurretFrame)),
}
TRIGGERABLE_ACTION = {
    1: ("action_name", "string", None),
    2: ("category", "string", None),
    3: ("holdable", "bool", None),
}
LIST_ACTIONS_RESPONSE = {
    1: ("actions", "repeated_msg", (TRIGGERABLE_ACTION, TriggerableAction)),
}
TRIGGER_REQUEST = {
    1: ("action_name", "string", None),
    2: ("hold_ms", "uint32", None, True),
}
TRIGGER_RESPONSE = {
    1: ("status", "enum", ACTION_STATUS),
    2: ("message", "string", None),
}


# ---------------------------------------------------------------------------
# Decode / encode
# ---------------------------------------------------------------------------


def _decode_enum(number: int, mapping: dict[int, str]) -> str:
    name = mapping.get(number)
    if name is not None:
        return name
    return f"UNKNOWN_{number}"


def _encode_enum(value: str | int, mapping: dict[int, str]) -> int:
    if isinstance(value, int):
        return value
    rev = _enum_reverse(mapping)
    if value in rev:
        return rev[value]
    if value.startswith("UNKNOWN_"):
        try:
            return int(value.split("_", 1)[1])
        except ValueError:
            return 0
    return 0


def _decode_scalar(kind: str, wt: int, raw: Any, extra: Any) -> Any:
    if kind == "bool":
        return bool(raw) if wt == _WT_VARINT else bool(raw)
    if kind == "int32":
        n = raw if wt == _WT_VARINT else 0
        n &= (1 << 32) - 1
        if n >= (1 << 31):
            n -= 1 << 32
        return n
    if kind == "int64":
        return _to_int64(raw if wt == _WT_VARINT else 0)
    if kind == "uint32":
        return (raw if wt == _WT_VARINT else 0) & 0xFFFFFFFF
    if kind == "float":
        if wt == _WT_FIXED32:
            return _f32(raw)
        if wt == _WT_FIXED64:
            return _f64(raw)
        return 0.0
    if kind == "string":
        if wt == _WT_LEN:
            return raw.decode("utf-8", errors="replace")
        return ""
    if kind == "enum":
        number = raw if wt == _WT_VARINT else 0
        return _decode_enum(number, extra)
    raise TelemetryDecodeError(f"unknown scalar kind {kind}")


def _field_info(entry: tuple) -> tuple[str, str, Any, bool]:
    name, kind, extra = entry[0], entry[1], entry[2]
    if len(entry) > 3:
        optional = bool(entry[3])
    else:
        optional = kind in ("msg", "repeated_msg", "repeated_float")
    return name, kind, extra, optional


def _proto3_default(kind: str, extra: Any) -> Any:
    if kind == "bool":
        return False
    if kind in ("int32", "int64", "uint32"):
        return 0
    if kind == "float":
        return 0.0
    if kind == "string":
        return ""
    if kind == "enum":
        return extra.get(0, "UNSPECIFIED")
    return None


def _is_proto3_default(kind: str, value: Any, extra: Any) -> bool:
    if kind == "bool":
        return value is False
    if kind in ("int32", "int64", "uint32"):
        return value == 0
    if kind == "float":
        return value == 0.0
    if kind == "string":
        return value == ""
    if kind == "enum":
        return _encode_enum(value, extra) == 0
    return False


def _decode_message(data: bytes, spec: dict, cls: type, *, capture_unknown: bool = True) -> Any:
    kwargs: dict[str, Any] = {}
    unknown: dict[int, Any] = {}
    try:
        fields_iter = list(iter_fields(data))
    except TelemetryDecodeError:
        raise
    except (ValueError, struct.error) as exc:
        raise TelemetryDecodeError(str(exc)) from exc
    for fn, wt, raw in fields_iter:
        info = spec.get(fn)
        if info is None:
            if capture_unknown:
                unknown[fn] = _unknown_value(wt, raw)
            continue
        name, kind, extra, _optional = _field_info(info)
        if kind == "msg":
            nspec, ncls = extra
            kwargs[name] = _decode_message(raw, nspec, ncls, capture_unknown=capture_unknown)
        elif kind == "repeated_msg":
            nspec, ncls = extra
            kwargs.setdefault(name, []).append(
                _decode_message(raw, nspec, ncls, capture_unknown=capture_unknown)
            )
        elif kind == "repeated_float":
            values = kwargs.setdefault(name, [])
            if wt == _WT_LEN:
                for j in range(0, len(raw), 4):
                    if j + 4 <= len(raw):
                        values.append(_f32(raw[j : j + 4]))
            elif wt == _WT_FIXED32:
                values.append(_f32(raw))
            elif wt == _WT_FIXED64:
                values.append(_f64(raw))
        else:
            kwargs[name] = _decode_scalar(kind, wt, raw, extra)
    for _fn, entry in spec.items():
        name, kind, extra, optional = _field_info(entry)
        if name in kwargs or optional:
            continue
        default = _proto3_default(kind, extra)
        if default is not None:
            kwargs[name] = default
    try:
        obj = cls(**kwargs)
    except TypeError as exc:
        raise TelemetryDecodeError(f"cannot build {cls.__name__}: {exc}") from exc
    if capture_unknown and unknown and hasattr(obj, "unknown_fields"):
        obj.unknown_fields = unknown
    return obj


def _unknown_value(wt: int, raw: Any) -> Any:
    if wt == _WT_VARINT:
        return raw
    if wt == _WT_FIXED32:
        try:
            return _f32(raw)
        except struct.error:
            return raw
    if wt == _WT_FIXED64:
        try:
            return _f64(raw)
        except struct.error:
            return raw
    if wt == _WT_LEN:
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw
    return raw


def _encode_scalar(field: int, kind: str, value: Any, extra: Any) -> bytes:
    if kind == "bool":
        return _tag(field, _WT_VARINT) + encode_varint(1 if value else 0)
    if kind in ("int32", "int64", "uint32"):
        return _tag(field, _WT_VARINT) + encode_varint(int(value))
    if kind == "float":
        return _tag(field, _WT_FIXED32) + _pack_f32(value)
    if kind == "string":
        payload = str(value).encode("utf-8")
        return _tag(field, _WT_LEN) + _ld(payload)
    if kind == "enum":
        return _tag(field, _WT_VARINT) + encode_varint(_encode_enum(value, extra))
    raise TelemetryDecodeError(f"unknown scalar kind {kind}")


def _encode_message(obj: Any, spec: dict) -> bytes:
    parts: list[bytes] = []
    for fn, entry in sorted(spec.items()):
        name, kind, extra, optional = _field_info(entry)
        val = getattr(obj, name, None)
        if val is None:
            continue
        if kind == "msg":
            nspec, _ncls = extra
            blob = _encode_message(val, nspec)
            parts.append(_tag(fn, _WT_LEN) + _ld(blob))
        elif kind == "repeated_msg":
            if not val:
                continue
            nspec, _ncls = extra
            for item in val:
                blob = _encode_message(item, nspec)
                parts.append(_tag(fn, _WT_LEN) + _ld(blob))
        elif kind == "repeated_float":
            if not val:
                continue
            packed = b"".join(_pack_f32(x) for x in val)
            parts.append(_tag(fn, _WT_LEN) + _ld(packed))
        else:
            if not optional and _is_proto3_default(kind, val, extra):
                continue
            parts.append(_encode_scalar(fn, kind, val, extra))
    return b"".join(parts)


def decode_stream_response(data: bytes) -> TelemetryFrame:
    """Decode one ``TelemetryStreamResponse`` into a :class:`TelemetryFrame`."""
    try:
        return _decode_message(data, STREAM_RESPONSE, TelemetryFrame, capture_unknown=True)
    except TelemetryDecodeError:
        raise
    except (ValueError, struct.error) as exc:
        raise TelemetryDecodeError(str(exc)) from exc


def encode_stream_response(frame: TelemetryFrame) -> bytes:
    """Encode a :class:`TelemetryFrame` as a ``TelemetryStreamResponse`` blob."""
    return _encode_message(frame, STREAM_RESPONSE)


class _ActionList:
    def __init__(self, actions: list[TriggerableAction] | None = None):
        self.actions = actions or []


def decode_list_actions_response(data: bytes) -> list[TriggerableAction]:
    parsed = _decode_message(data, LIST_ACTIONS_RESPONSE, _ActionList)
    return list(parsed.actions)


def encode_list_actions_response(actions: list[TriggerableAction]) -> bytes:
    return _encode_message(_ActionList(actions), LIST_ACTIONS_RESPONSE)


class _TriggerRequest:
    def __init__(self, action_name: str | None = None, hold_ms: int | None = None):
        self.action_name = action_name
        self.hold_ms = hold_ms


def encode_trigger_request(action_name: str, hold_ms: int | None = None) -> bytes:
    return _encode_message(_TriggerRequest(action_name, hold_ms), TRIGGER_REQUEST)


def decode_trigger_request(data: bytes) -> tuple[str, int | None]:
    parsed = _decode_message(data, TRIGGER_REQUEST, _TriggerRequest)
    return parsed.action_name or "", parsed.hold_ms


class _TriggerResponse:
    def __init__(self, status: str | None = None, message: str | None = None):
        self.status = status
        self.message = message


def encode_trigger_response(status: str, message: str | None = None) -> bytes:
    return _encode_message(_TriggerResponse(status, message), TRIGGER_RESPONSE)


def decode_trigger_response(data: bytes) -> _TriggerResponse:
    return _decode_message(data, TRIGGER_RESPONSE, _TriggerResponse)
