# Concepts

## Stream lifecycle

1. The game process binds `127.0.0.1:2942` (4.10 LIVE always uses 2942).
2. `TelemetryStream` is a server-streaming RPC. The request is empty.
3. **No frames until you spawn.** Sitting at the menu yields a hang, not
   an error.
4. After spawn, frames arrive at roughly 20 Hz as **full snapshots**, not
   deltas.
5. When the game exits, the RPC ends. `TelemetryClient.stream()` reconnects
   with exponential backoff (0.5 s … 10 s) unless `reconnect=False`.
6. A bad protobuf frame is **skipped** (`decode_errors`). That does not
   reconnect. Fatal gRPC codes (`UNAUTHENTICATED`, `PERMISSION_DENIED`,
   `INVALID_ARGUMENT`) do not reconnect; they raise.

## Presence (proto3)

When a **parent message is present**:

| Kind | Omitted on the wire means |
|---|---|
| Implicit scalar (bool, number, string, non-optional enum) | proto3 default: `False`, `0`, `""`, `_UNSPECIFIED` |
| Optional scalar (`gear`, `vtol`, `transformation`) | `None` (has presence) |
| Nested message (`flight`, `power`, `g_meter`, …) | `None` if the tag is absent |
| Nested message with empty payload (`g_meter {}`) | instance with implicit defaults (`Gauge(0, 0)`), **distinct from** `None` |

Do not write `if frame.vehicle.state.flight.state.is_landed is None:
airborne`. After decode, airborne is `is_landed is False`.

`None` on a **nested message** still means "this section was not sent"
(`frame.vehicle is None` → not in a vehicle).

## FLT_MAX altitudes

`altitude` and `radar_altitude` use `FLT_MAX` (~3.4e38) when there is no
reference body. On 4.10.3 LIVE, **`altitude` is FLT_MAX on every vehicle
frame**, including landed. Use:

```python
from sc_telemetry import is_absent_altitude

alt = inst.reported_altitude  # prefers altitude, else radar
# or:
if not is_absent_altitude(inst.radar_altitude):
    alt = inst.radar_altitude
```

## Units (4.10.3 LIVE)

- Oxygen: **0–1** (`oxygen_percent` is 0–100).
- Health, hunger, thirst: **0–100**.
- Body temperature: °C; `max` reported as 100.
- Gravity: **g**. Pressure: ~1.0 (likely atm).
- Speed / VSI: **m/s**. Heading: 0–360°; **north has been observed as 360**.
  Use `heading_normalized` (`360 → 0`). Keep the raw field.
- Hydrogen / quantum fuel: fraction 0–1. Hydrogen omitted (→ 0) while
  engines are off.

## Entity ids

`vehicle.state.name`, `actor.state.seat_name`, and `weapon.name` look
like `AEGS_Gladius_Dunlevy_937825389510`. `class_name` has **no** suffix.
The numeric suffix is **per-session** (changes across launches).

```python
from sc_telemetry import entity_id, strip_entity_id

strip_entity_id(ship.name)  # "AEGS_Gladius_Dunlevy"
ship.vehicle_id  # 937825389510 or None
```

Track ship changes by `vehicle_id` / `class_name`, not by the raw `name`
string alone.

## Seat-exit lag (4.10.3)

On leaving a seat, **immediately**:

- `frame.vehicle` becomes `None`
- `crew_role` drops
- `GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT` is emitted

For **~4.9 s** afterwards, `locomotion` stays `SEATED` and `seat_name`
stays set. Do not use those two fields as "am I in a ship?".

```python
from sc_telemetry import is_seated, in_vehicle, OccupancyTracker
```

## 5.0-only fields

On 4.10.3 LIVE, `VehicleState.shields`, `.health` (hull), and
`.master_mode` are always absent. Hide them when `None`. Action RPCs do
not exist.

## Annunciator flicker

`prox` (and sometimes others) can change dozens of times in a short
flight. Debounce before drawing:

```python
from sc_telemetry import HoldDebouncer

deb = HoldDebouncer(hold=0.2)
stable = deb.update_annunciators(ship.annunciators)
```

## What the stream does not contain

No player position, radar contacts, targets, scan results, location, or
shard. Do not invent them.
