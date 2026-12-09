# Field reference

Generated from `sc_telemetry.models` plus notes from 4.10.3 LIVE
captures (on foot and Gladius, Linux/Wine). **Every field is
provisional.** Regenerate with `python scripts/gen_field_ref.py`.

Version: `4.10+` means observed on 4.10.3 LIVE. `5.0+` is absent
on 4.10.3 and expected on 5.0 PTU.

Presence: nested messages that are omitted stay `None`. Implicit
scalars on a **present** parent decode as proto3 defaults
(`False` / `0` / `""` / `_UNSPECIFIED`). Optional scalars
(`gear`, `vtol`, `transformation`) stay `None` when omitted.

## `ActionResult`

Result of ``TriggerGameAction`` (5.0+). Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `status` | `str` | enum | — | 5.0+ |  |
| `message` | `str` | — | — | 5.0+ |  |

Properties: `ok`.

## `ActorEnvironment`

Surroundings of the player. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `external_temperature` | `float` | °C | — | 4.10+ |  |
| `ambient_radiation_rate` | `float` | rate | — | 4.10+ | Implicit float; 0 when none. |
| `breathable_atmosphere` | `bool` | bool | — | 4.10+ |  |

## `ActorFrame`

The player section of a frame. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `vitals` | `ActorVitals` | — | — | 4.10+ | Nested messages have presence; omitted sub-messages stay None. |
| `state` | `ActorState` | — | — | 4.10+ |  |
| `environment` | `ActorEnvironment` | — | — | 4.10+ |  |

## `ActorState`

Player locomotion, seat and wallet. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `locomotion` | `str` | enum | — | 4.10+ | Lags ~5 s after seat exit. Prefer is_seated(). |
| `crew_role` | `str` | enum | — | 4.10+ | Drops immediately on seat exit. Implicit; omitted → UNSPECIFIED. |
| `seat_name` | `str` | string + entity id | — | 4.10+ | Per-session id. Lags ~5 s after exit. |
| `uec_balance` | `int` | aUEC | — | 4.10+ | Account-identifying. Strip with --redact. |

Properties: `entity_id`, `seat_id`.

## `ActorVitals`

Player vitals. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `health` | `Gauge` | 0–100 | 0–100 | 4.10+ | Use health_percent. 0 omits current on the wire. |
| `oxygen` | `Gauge` | fraction 0–1 | 0–1 | 4.10+ | Use oxygen_percent (×100). |
| `hunger` | `Gauge` | 0–100 | 0–100 | 4.10+ |  |
| `thirst` | `Gauge` | 0–100 | 0–100 | 4.10+ |  |
| `body_temperature` | `Gauge` | °C (max reported 100) | — | 4.10+ | Read current; max is always 100. |
| `heart_rate` | `float` | bpm | — | 4.10+ |  |
| `gravity` | `float` | g | ~1.0 at rest on a 1 g pad | 4.10+ |  |
| `pressure` | `float` | likely atm | ~1.0 | 4.10+ |  |
| `intoxication_level` | `int` | int32 | — | 4.10+ | Implicit; omitted → 0. |

Properties: `health_percent`, `hunger_percent`, `oxygen_percent`, `thirst_percent`.

## `Availability`

Whether a flight-assist setting is available and whether it is on.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `enabled` | `bool` | bool | true/false | 4.10+ |  |
| `active` | `bool` | bool | true/false | 4.10+ |  |

## `AxisFeedback`

Resistance and damping for one axis. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `resistance` | `float` | — | — | 4.10+ |  |
| `damping` | `float` | — | — | 4.10+ |  |

## `Countermeasure`

Countermeasure count by type (decoy, noise). Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `type` | `str` | — | — | 4.10+ |  |
| `amount` | `int` | — | — | 4.10+ |  |

## `EventsFrame`

Events carried by a frame. Only present on frames that carry events.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `events` | `list[GameEvent]` | — | — | 4.10+ |  |

## `FeedbackAxes`

Per-axis feedback for x, y and z. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `x` | `AxisFeedback` | — | — | 4.10+ |  |
| `y` | `AxisFeedback` | — | — | 4.10+ |  |
| `z` | `AxisFeedback` | — | — | 4.10+ |  |

## `ForceFeedbackFrame`

Force-feedback section (HOTAS / motion rigs). Provisional; rarely observed.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `angular` | `FeedbackAxes` | — | — | 4.10+ |  |
| `linear` | `FeedbackAxes` | — | — | 4.10+ |  |
| `gunfire` | `float` | — | — | 4.10+ | Rarely observed. |
| `stick_shaker` | `float` | — | — | 4.10+ |  |

## `GameEvent`

A single game event (spawn, death, downed, respawn, seat changes). Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `type` | `str` | enum | — | 4.10+ | Use short_enum_label(); ENTER_SEAT vs LEAVE_SEAT. |

## `Gauge`

A current/max pair (health, oxygen, g-meter, ...). Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `current` | `float` | see parent | — | 4.10+ | Implicit float. Omitted 0 decodes as 0.0 when Gauge is present. |
| `max` | `float` | see parent | — | 4.10+ | Implicit float. Empty Gauge (g_meter {}) is current=0, max=0. |

Properties: `fraction`.

## `TelemetryFrame`

One full snapshot from the telemetry stream. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags at this message; nested messages have their own. |
| `actor` | `ActorFrame` | — | — | 4.10+ |  |
| `vehicle` | `VehicleFrame` | — | — | 4.10+ | None when not in a vehicle. Drops immediately on seat exit. |
| `weapons` | `WeaponsFrame` | — | — | 4.10+ | None when not in a vehicle. |
| `events` | `EventsFrame` | — | — | 4.10+ | Only present on frames that carry events. |
| `force_feedback` | `ForceFeedbackFrame` | — | — | 4.10+ |  |
| `turret` | `TurretFrame` | — | — | 4.10+ |  |
| `raw` | `bytes | None` | — | — | 4.10+ | Original protobuf bytes from the live client; not on the wire schema. |

## `TriggerableAction`

One allowlisted action from ``ListTriggerableActions`` (5.0+). Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `action_name` | `str` | — | — | 5.0+ | Opt-in API. Unsupported on 4.10. |
| `category` | `str` | — | — | 4.10+ |  |
| `holdable` | `bool` | — | — | 4.10+ |  |

## `TurretFrame`

Turret section. Provisional; rarely observed.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `light_amplification` | `bool` | bool | — | 4.10+ | Rarely observed. |

## `VehicleAnnunciators`

Warning lights (PWR, WPN, THR, SHLD, ...). Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `pwr` | `str` | — | — | 4.10+ |  |
| `wpn` | `str` | — | — | 4.10+ |  |
| `thr` | `str` | — | — | 4.10+ |  |
| `shld` | `str` | — | — | 4.10+ |  |
| `cool` | `str` | — | — | 4.10+ |  |
| `qdrv` | `str` | — | — | 4.10+ |  |
| `radr` | `str` | — | — | 4.10+ |  |
| `prox` | `str` | enum | — | 4.10+ | Flickers in flight; use HoldDebouncer. |
| `hit` | `str` | — | — | 4.10+ |  |
| `misl` | `str` | — | — | 4.10+ |  |

## `VehicleDoors`

Door open/lock state. Provisional. Optional message (None if omitted).

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `open_state` | `str` | enum | — | 4.10+ | Optional message; None if omitted. |
| `lock_state` | `str` | enum | — | 4.10+ |  |

## `VehicleFlight`

Flight state, settings and instruments. Optional message.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `state` | `VehicleFlightState` | — | — | 4.10+ |  |
| `settings` | `VehicleFlightSettings` | — | — | 4.10+ |  |
| `instruments` | `VehicleFlightInstruments` | — | — | 4.10+ |  |

## `VehicleFlightInstruments`

Flight instruments: speed, fuel, altitude, heading, ... Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `speed` | `float` | m/s | — | 4.10+ |  |
| `hydrogen_fuel` | `float` | fraction 0–1 | — | 4.10+ | Omitted (→ 0) while engines off. |
| `quantum_fuel` | `float` | fraction 0–1 | — | 4.10+ |  |
| `g_meter` | `Gauge` | g | — | 4.10+ | Optional message. Empty {} vs absent. max is session peak. |
| `boost` | `VehicleThrusterBoost` | — | — | 4.10+ |  |
| `altitude` | `float` | m or FLT_MAX | — | 4.10+ | 4.10.3 sends FLT_MAX on every vehicle frame. Use reported_altitude. |
| `radar_altitude` | `float` | m or FLT_MAX | — | 4.10+ | Fallback when altitude is FLT_MAX. |
| `vertical_speed_indicator` | `float` | m/s | — | 4.10+ |  |
| `atmospheric_density` | `float` | density | — | 4.10+ | 0 in vacuum. |
| `heading` | `float` | degrees | 0–360 | 4.10+ | North observed as 360. Use heading_normalized for [0, 360). |

Properties: `heading_normalized`, `hydrogen_fuel_percent`, `quantum_fuel_percent`, `reported_altitude`.

## `VehicleFlightSettings`

Flight-assist (IFCS) settings and HUD options. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `ifcs_coupled` | `Availability` | — | — | 4.10+ |  |
| `ifcs_esp` | `Availability` | — | — | 4.10+ |  |
| `ifcs_gravity_compensation` | `Availability` | — | — | 4.10+ |  |
| `ifcs_g_safe` | `Availability` | — | — | 4.10+ |  |
| `ifcs_cruise_mode` | `Availability` | — | — | 4.10+ |  |
| `ifcs_spacebreak_enables_boost` | `bool` | — | — | 4.10+ |  |
| `ifcs_speed_limiter` | `Availability` | — | — | 4.10+ |  |
| `ifcs_proximity_assist` | `Availability` | — | — | 4.10+ |  |
| `ifcs_proximity_assist_landing` | `Availability` | — | — | 4.10+ |  |
| `ifcs_stability` | `Availability` | — | — | 4.10+ |  |
| `ifcs_core` | `Availability` | — | — | 4.10+ |  |
| `advanced_hud_enabled_scm` | `bool` | — | — | 4.10+ |  |
| `advanced_hud_enabled_nav` | `bool` | — | — | 4.10+ |  |
| `advanced_hud_labels` | `bool` | — | — | 4.10+ |  |
| `course_prediction` | `bool` | — | — | 4.10+ |  |
| `ifcs_wind_compensation` | `Availability` | — | — | 4.10+ |  |
| `ifcs_g_safe_disabled_by_boost` | `bool` | — | — | 4.10+ |  |
| `ifcs_command_behaviour` | `Availability` | — | — | 4.10+ |  |
| `flight_light_amplification` | `bool` | — | — | 4.10+ |  |

## `VehicleFlightState`

Landed state and deployable components. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `is_landed` | `bool` | bool | — | 4.10+ | Implicit; False/omitted while airborne. |
| `gear` | `str` | optional enum | — | 4.10+ | None when not sent. |
| `vtol` | `str` | optional enum | — | 4.10+ | None when not sent. |
| `transformation` | `str` | optional enum | — | 4.10+ | None when not sent. |

## `VehicleFrame`

The vehicle section of a frame. Absent when not in a vehicle. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `state` | `VehicleState` | — | — | 4.10+ |  |

## `VehicleMasterModeState`

Master mode (SCM / NAV / stealth). **5.0-only**; absent on 4.10.3 LIVE.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `mode` | `str` | enum | — | 5.0+ | Absent on 4.10.3 LIVE. |
| `spooled` | `bool` | bool | — | 5.0+ |  |

## `VehiclePowerState`

On/off per subsystem. Provisional. Optional message.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `powerplants` | `bool` | — | — | 4.10+ |  |
| `engines` | `bool` | bool | — | 4.10+ | Implicit; False when omitted (off). |
| `weapons` | `bool` | — | — | 4.10+ |  |
| `coolers` | `bool` | — | — | 4.10+ |  |
| `life_support` | `bool` | — | — | 4.10+ |  |
| `gravity_generators` | `bool` | — | — | 4.10+ |  |
| `sensors` | `bool` | — | — | 4.10+ |  |
| `shield_generators` | `bool` | — | — | 4.10+ |  |
| `shield_emitters` | `bool` | — | — | 4.10+ |  |

## `VehicleShields`

Shield level and per-face levels. **5.0-only**; absent on 4.10.3 LIVE.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `level` | `float` | fraction | — | 5.0+ | Absent on 4.10.3 LIVE. |
| `faces` | `list[float]` | list of fractions | — | 5.0+ | Length follows face layout. Order undocumented. |

## `VehicleState`

Ship identity and status. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `name` | `str` | string + entity id | — | 4.10+ | Per-session id. class_name has no suffix. |
| `class_name` | `str` | string | — | 4.10+ | No entity-id suffix. |
| `manufacturer` | `str` | — | — | 4.10+ |  |
| `type` | `str` | — | — | 4.10+ |  |
| `lights_enabled` | `bool` | — | — | 4.10+ |  |
| `doors` | `VehicleDoors` | — | — | 4.10+ | Optional message. |
| `annunciators` | `VehicleAnnunciators` | — | — | 4.10+ | Optional message. prox flickers. |
| `flight` | `VehicleFlight` | — | — | 4.10+ | Optional message. |
| `power` | `VehiclePowerState` | — | — | 4.10+ | Optional message. Implicit bools. |
| `shields` | `VehicleShields` | — | — | 5.0+ | Absent on 4.10.3 LIVE. |
| `health` | `float` | fraction? | — | 5.0+ | Hull health. Absent on 4.10.3 LIVE. |
| `master_mode` | `VehicleMasterModeState` | — | — | 5.0+ | Absent on 4.10.3 LIVE. |

Properties: `entity_id`, `vehicle_id`.

## `VehicleThrusterBoost`

Boost state. Provisional. ``output`` / ``reserves`` are fractions 0..1.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `engaged` | `bool` | — | — | 4.10+ |  |
| `output` | `float` | fraction 0–1 | — | 4.10+ |  |
| `reserves` | `float` | fraction 0–1 | — | 4.10+ |  |
| `critical` | `bool` | — | — | 4.10+ |  |

## `WeaponState`

One weapon's power / readiness. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `name` | `str` | string + entity id | — | 4.10+ | Per-session. |
| `is_powered` | `bool` | — | — | 4.10+ |  |
| `ready_to_fire` | `bool` | bool | — | 4.10+ | Implicit; False when omitted. |
| `contained_in_preset` | `bool` | — | — | 4.10+ |  |

Properties: `entity_id`.

## `WeaponsFrame`

The weapons section of a frame. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `settings` | `WeaponsSettings` | — | — | 4.10+ |  |
| `preset_index` | `int` | uint32 | — | 4.10+ | May be omitted; do not print 'preset None'. |
| `preset_name` | `str` | — | — | 4.10+ |  |
| `weapons` | `list[WeaponState]` | — | — | 4.10+ |  |
| `countermeasures` | `list[Countermeasure]` | — | — | 4.10+ |  |

## `WeaponsSettings`

Weapon HUD / pip settings. Provisional.

| Field | Type | Unit | Range | Version | Notes |
|---|---|---|---|---|---|
| `unknown_fields` | `dict[int, Any]` | — | — | 4.10+ | Unrecognized tags on this message. |
| `fallback_convergence_distance` | `bool` | — | — | 4.10+ |  |
| `magnified_ui` | `bool` | — | — | 4.10+ |  |
| `precision_lines` | `bool` | — | — | 4.10+ |  |
| `staggered_fire` | `bool` | — | — | 4.10+ |  |
| `use_lag_pips` | `bool` | — | — | 4.10+ |  |
| `use_single_pips` | `bool` | — | — | 4.10+ |  |
| `use_fading_pips` | `bool` | — | — | 4.10+ |  |
| `gimbals_locked` | `bool` | — | — | 4.10+ |  |
