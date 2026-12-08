# sc-telemetry

**Unofficial** Python client for the **Star Citizen local telemetry gRPC
service**. **Early development.** This project is not affiliated with,
endorsed by, or sponsored by Cloud Imperium Games (CIG) or Roberts Space
Industries. *Star Citizen* is a trademark of Cloud Imperium Rights LLC.

Recent Star Citizen builds include a local gRPC service
(`sc.game.telemetry.v1.GameTelemetryService`) that streams the player's and
ship's state (vitals, ship status, weapons, events, force feedback) to tools
on the same PC. CIG has not published official documentation for it. This
library aims to give Python tools a small, typed, dependency-light way to
consume that stream, for example touch-screen MFD panels and SENTRY fleet
status views.

> **Status: 0.0.1 skeleton.** This release provides the data models and a
> mock stream so downstream projects can start. It does **not** yet connect
> to the game. A real gRPC client will follow once the schema is confirmed
> against the released build.

## Install

```bash
pip install sc-telemetry
```

Requires Python 3.10 or newer. The core package has no runtime dependencies.
The optional `grpc` extra (`pip install "sc-telemetry[grpc]"`) pulls in
`grpcio` and `protobuf` for the upcoming live client.

## Quick start (mock stream)

```python
from sc_telemetry import mock_stream

for frame in mock_stream(count=10):
    if frame.actor and frame.actor.vitals and frame.actor.vitals.health:
        print("health:", frame.actor.vitals.health.current)
    if frame.vehicle and frame.vehicle.state:
        print("ship:", frame.vehicle.state.class_name)
```

`mock_stream()` loops through a small made-up scenario: spawning on foot,
sitting in the pilot seat, flying, and leaving the seat. Pass `count=None`
for an endless stream.

## Data model

All models are plain, typed dataclasses in `sc_telemetry.models`. **Every
field is provisional** and may change as the game's schema evolves. Every
field defaults to `None`, which means "not reported in this frame". That is
different from a reported `0` or `False`. Enum-like values are plain strings
using the schema's names (for example `"ACTOR_LOCOMOTION_STATE_SEATED"`), so
unknown future values are kept as-is.

| Category | Model(s) | Examples of reported data |
|---|---|---|
| Player | `ActorFrame` (`vitals`, `state`, `environment`) | health, oxygen, hunger, thirst, body temperature, heart rate, gravity, pressure, intoxication, on foot / EVA / seated, crew role, seat, UEC balance, outside temperature, radiation, breathable air |
| Ship | `VehicleFrame` → `VehicleState` | name, class, manufacturer, type, lights, doors, warning lights, power per subsystem, shields and faces, master mode, landed / gear / VTOL, flight-assist settings, speed, fuel, G-meter, boost, altitude, vertical speed, heading |
| Weapons | `WeaponsFrame` | fire preset, each weapon powered / ready, countermeasure counts |
| Events | `EventsFrame` → `GameEvent` | spawn, death, downed, respawn, entering or leaving a seat |
| Force feedback | `ForceFeedbackFrame` | stick resistance and damping per axis, gunfire, stick shaker |
| Turret | `TurretFrame` | turret light-amplification flag |

The top-level snapshot is `TelemetryFrame`. Each frame is a full snapshot,
not a delta. The `vehicle` and `weapons` sections are absent when the player
is not in a vehicle, and `events` is only present on frames that carry events.

Helpers:

- `strip_entity_id(name)` removes trailing entity ids such as
  `_000000000001` from vehicle, seat and weapon names.
- `is_absent_altitude(value)` detects the `FLT_MAX` sentinel used when there
  is no reference body.
- `TelemetryFrame.to_dict()` converts a frame to plain nested dicts (JSON-ready).

### Known gaps

Based on community findings so far, the public telemetry stream does not
include player position, radar contacts, targets, scan results, or location
and shard data. Pages that depend on those (radar, scanning, navigation) may
not be reproducible from telemetry alone.

## Planned

- Live gRPC client for `TelemetryStream`, with reconnect and backoff.
- Mapping from protobuf messages to these dataclasses (protobuf code is
  generated from the schema in the user's own game install; it is not
  vendored here).
- Recorded-frame replay for tests.

Sending actions to the game (`TriggerGameAction`) is **not** planned for the
core library for now.

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e . pytest ruff build twine
ruff check . && ruff format --check .
pytest -q
python -m build && twine check dist/*
```

## License

MIT. See [LICENSE](LICENSE).
