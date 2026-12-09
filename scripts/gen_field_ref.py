#!/usr/bin/env python3
"""Generate docs/field-reference.md from sc_telemetry.models plus capture notes."""

from __future__ import annotations

import inspect
from dataclasses import fields, is_dataclass
from pathlib import Path

from sc_telemetry import models

# Live 4.10.3 Wine captures (on foot + Gladius) plus 5.0 notes.
# Keys: "Class.field"
NOTES: dict[str, dict[str, str]] = {}


def n(
    key: str,
    *,
    unit: str = "—",
    range_: str = "—",
    version: str = "4.10+",
    note: str = "",
) -> None:
    NOTES[key] = {"unit": unit, "range": range_, "version": version, "note": note}


n(
    "Gauge.current",
    unit="see parent",
    note="Implicit float. Omitted 0 decodes as 0.0 when Gauge is present.",
)
n(
    "Gauge.max",
    unit="see parent",
    note="Implicit float. Empty Gauge (g_meter {}) is current=0, max=0.",
)
n("Availability.enabled", unit="bool", range_="true/false")
n("Availability.active", unit="bool", range_="true/false")
n(
    "ActorVitals.health",
    unit="0–100",
    range_="0–100",
    note="Use health_percent. 0 omits current on the wire.",
)
n("ActorVitals.oxygen", unit="fraction 0–1", range_="0–1", note="Use oxygen_percent (×100).")
n("ActorVitals.hunger", unit="0–100", range_="0–100")
n("ActorVitals.thirst", unit="0–100", range_="0–100")
n(
    "ActorVitals.body_temperature",
    unit="°C (max reported 100)",
    note="Read current; max is always 100.",
)
n("ActorVitals.heart_rate", unit="bpm")
n("ActorVitals.gravity", unit="g", range_="~1.0 at rest on a 1 g pad")
n("ActorVitals.pressure", unit="likely atm", range_="~1.0")
n("ActorVitals.intoxication_level", unit="int32", note="Implicit; omitted → 0.")
n("ActorState.locomotion", unit="enum", note="Lags ~5 s after seat exit. Prefer is_seated().")
n(
    "ActorState.crew_role",
    unit="enum",
    note="Drops immediately on seat exit. Implicit; omitted → UNSPECIFIED.",
)
n("ActorState.seat_name", unit="string + entity id", note="Per-session id. Lags ~5 s after exit.")
n("ActorState.uec_balance", unit="aUEC", note="Account-identifying. Strip with --redact.")
n("ActorEnvironment.external_temperature", unit="°C")
n("ActorEnvironment.ambient_radiation_rate", unit="rate", note="Implicit float; 0 when none.")
n("ActorEnvironment.breathable_atmosphere", unit="bool")
n("VehicleDoors.open_state", unit="enum", note="Optional message; None if omitted.")
n("VehicleDoors.lock_state", unit="enum")
n("VehicleAnnunciators.prox", unit="enum", note="Flickers in flight; use HoldDebouncer.")
n("VehicleFlightState.is_landed", unit="bool", note="Implicit; False/omitted while airborne.")
n("VehicleFlightState.gear", unit="optional enum", note="None when not sent.")
n("VehicleFlightState.vtol", unit="optional enum", note="None when not sent.")
n("VehicleFlightState.transformation", unit="optional enum", note="None when not sent.")
n("VehicleThrusterBoost.output", unit="fraction 0–1")
n("VehicleThrusterBoost.reserves", unit="fraction 0–1")
n("VehicleFlightInstruments.speed", unit="m/s")
n(
    "VehicleFlightInstruments.hydrogen_fuel",
    unit="fraction 0–1",
    note="Omitted (→ 0) while engines off.",
)
n("VehicleFlightInstruments.quantum_fuel", unit="fraction 0–1")
n(
    "VehicleFlightInstruments.g_meter",
    unit="g",
    note="Optional message. Empty {} vs absent. max is session peak.",
)
n(
    "VehicleFlightInstruments.altitude",
    unit="m or FLT_MAX",
    note="4.10.3 sends FLT_MAX on every vehicle frame. Use reported_altitude.",
)
n(
    "VehicleFlightInstruments.radar_altitude",
    unit="m or FLT_MAX",
    note="Fallback when altitude is FLT_MAX.",
)
n("VehicleFlightInstruments.vertical_speed_indicator", unit="m/s")
n("VehicleFlightInstruments.atmospheric_density", unit="density", note="0 in vacuum.")
n(
    "VehicleFlightInstruments.heading",
    unit="degrees",
    range_="0–360",
    note="North observed as 360. Use heading_normalized for [0, 360).",
)
n("VehiclePowerState.engines", unit="bool", note="Implicit; False when omitted (off).")
n("VehicleShields.level", unit="fraction", version="5.0+", note="Absent on 4.10.3 LIVE.")
n(
    "VehicleShields.faces",
    unit="list of fractions",
    version="5.0+",
    note="Length follows face layout. Order undocumented.",
)
n("VehicleMasterModeState.mode", unit="enum", version="5.0+", note="Absent on 4.10.3 LIVE.")
n("VehicleMasterModeState.spooled", unit="bool", version="5.0+")
n("VehicleState.name", unit="string + entity id", note="Per-session id. class_name has no suffix.")
n("VehicleState.class_name", unit="string", note="No entity-id suffix.")
n(
    "VehicleState.health",
    unit="fraction?",
    version="5.0+",
    note="Hull health. Absent on 4.10.3 LIVE.",
)
n("VehicleState.shields", version="5.0+", note="Absent on 4.10.3 LIVE.")
n("VehicleState.master_mode", version="5.0+", note="Absent on 4.10.3 LIVE.")
n("VehicleState.doors", note="Optional message.")
n("VehicleState.annunciators", note="Optional message. prox flickers.")
n("VehicleState.flight", note="Optional message.")
n("VehicleState.power", note="Optional message. Implicit bools.")
n("WeaponState.name", unit="string + entity id", note="Per-session.")
n("WeaponState.ready_to_fire", unit="bool", note="Implicit; False when omitted.")
n("WeaponsFrame.preset_index", unit="uint32", note="May be omitted; do not print 'preset None'.")
n("GameEvent.type", unit="enum", note="Use short_enum_label(); ENTER_SEAT vs LEAVE_SEAT.")
n("TelemetryFrame.vehicle", note="None when not in a vehicle. Drops immediately on seat exit.")
n("TelemetryFrame.weapons", note="None when not in a vehicle.")
n("TelemetryFrame.events", note="Only present on frames that carry events.")
n(
    "TelemetryFrame.unknown_fields",
    note="Unrecognized tags at this message; nested messages have their own.",
)
n(
    "TelemetryFrame.raw",
    note="Original protobuf bytes from the live client; not on the wire schema.",
)
n("TriggerableAction.action_name", version="5.0+", note="Opt-in API. Unsupported on 4.10.")
n("ActionResult.status", unit="enum", version="5.0+")
n("ActionResult.message", version="5.0+")
n("ActorFrame.vitals", note="Nested messages have presence; omitted sub-messages stay None.")
n("ForceFeedbackFrame.gunfire", note="Rarely observed.")
n("TurretFrame.light_amplification", unit="bool", note="Rarely observed.")


SKIP = {"WireMessage"}


def type_str(f) -> str:
    t = f.type
    if isinstance(t, str):
        return t.replace(" | None", "").replace("sc_telemetry.models.", "")
    return str(t).replace("typing.", "").replace(" | None", "")


def render() -> str:
    lines = [
        "# Field reference",
        "",
        "Generated from `sc_telemetry.models` plus notes from 4.10.3 LIVE",
        "captures (on foot and Gladius, Linux/Wine). **Every field is",
        "provisional.** Regenerate with `python scripts/gen_field_ref.py`.",
        "",
        "Version: `4.10+` means observed on 4.10.3 LIVE. `5.0+` is absent",
        "on 4.10.3 and expected on 5.0 PTU.",
        "",
        "Presence: nested messages that are omitted stay `None`. Implicit",
        "scalars on a **present** parent decode as proto3 defaults",
        '(`False` / `0` / `""` / `_UNSPECIFIED`). Optional scalars',
        "(`gear`, `vtol`, `transformation`) stay `None` when omitted.",
        "",
    ]
    for name, obj in inspect.getmembers(models):
        if name in SKIP or not inspect.isclass(obj):
            continue
        if obj.__module__ != models.__name__:
            continue
        if not is_dataclass(obj) or obj is models.WireMessage:
            continue
        lines.append(f"## `{name}`")
        lines.append("")
        doc = inspect.getdoc(obj) or ""
        if doc:
            first = doc.split("\n\n", 1)[0].replace("\n", " ")
            lines.append(first)
            lines.append("")
        lines.append("| Field | Type | Unit | Range | Version | Notes |")
        lines.append("|---|---|---|---|---|---|")
        for f in fields(obj):
            if f.name == "unknown_fields" and name != "TelemetryFrame":
                meta = NOTES.get(
                    f"{name}.{f.name}",
                    {
                        "unit": "—",
                        "range": "—",
                        "version": "4.10+",
                        "note": "Unrecognized tags on this message.",
                    },
                )
            else:
                meta = NOTES.get(
                    f"{name}.{f.name}",
                    {"unit": "—", "range": "—", "version": "4.10+", "note": ""},
                )
            typ = (
                "dict[int, Any]"
                if f.name == "unknown_fields"
                else "bytes | None"
                if f.name == "raw"
                else type_str(f)
            )
            note = meta["note"].replace("|", "\\|")
            lines.append(
                f"| `{f.name}` | `{typ}` | {meta['unit']} | {meta['range']} | "
                f"{meta['version']} | {note} |"
            )
        lines.append("")
        props = [
            p
            for p, v in inspect.getmembers(obj, lambda x: isinstance(x, property))
            if p not in {"unknown_fields"}
        ]
        if props:
            lines.append("Properties: " + ", ".join(f"`{p}`" for p in sorted(props)) + ".")
            lines.append("")
    return "\n".join(lines)


def main() -> None:
    out = Path(__file__).resolve().parents[1] / "docs" / "field-reference.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render().rstrip() + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
