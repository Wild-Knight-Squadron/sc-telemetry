# sc-telemetry

**Unofficial** Python client for the **Star Citizen local telemetry gRPC
service**. This project is not affiliated with, endorsed by, or sponsored by
Cloud Imperium Games (CIG) or Roberts Space Industries. *Star Citizen* is a
trademark of Cloud Imperium Rights LLC.

Recent Star Citizen builds include a local gRPC service
(`sc.game.telemetry.v1.GameTelemetryService`) that streams the player's and
ship's state (vitals, ship status, weapons, events, force feedback) to tools
on the same PC. CIG has not published official documentation for it. This
library gives Python tools a small, typed client for that stream — for example
touch-screen MFD panels and SENTRY fleet status views.

> **Status: 0.1.0.** Sync and asyncio clients, a CLI, record/replay, and a mock
> gRPC server. All data models remain **provisional**. The live client does
> **not** ship CIG `.proto` files or generated stubs.

## Install

```bash
pip install "sc-telemetry[grpc]"
```

Requires Python 3.10 or newer. The core package (models + mock stream) has no
runtime dependencies. The `grpc` extra (`grpcio`, `protobuf`) is needed to talk
to the game, to run `sc-telemetry watch` / `record` / `mock-server` /
`extract-schema`, and to run the live-client tests.

## Test against your live game

The stream listens on **loopback only**, with no TLS. Frames start **after you
spawn**, not at the menu. The stream ends when the game exits; the client
reconnects with backoff.

Default endpoint: `127.0.0.1:2942`.

### Linux / Wine / LUG Helper (4.10.3 LIVE)

You already need `GRPC_CLIENT_SERVER_ENABLED=true` in the environment the RSI
Launcher inherits. On 4.10 LIVE the game **ignores** `GRPC_CLIENT_SERVER_PORT`
and always binds **2942**.

If it is not set yet, in the Wine prefix that runs the launcher:

```bash
export WINEPREFIX="${WINEPREFIX:-$HOME/Games/star-citizen}"
wine reg add "HKCU\\Environment" /v GRPC_CLIENT_SERVER_ENABLED /t REG_SZ /d true /f
wineserver -k
```

Fully quit the RSI Launcher and start it again, launch **LIVE 4.10.3**, spawn a
character, then:

```bash
pip install -e ".[grpc]"          # from a clone; or pip install "sc-telemetry[grpc]"
sc-telemetry doctor               # port, Game.log hints, enable steps
sc-telemetry watch                # pretty live view (Ctrl+C to stop)
sc-telemetry record /tmp/sc.jsonl # Ctrl+C when you have enough
sc-telemetry replay /tmp/sc.jsonl
```

Library use:

```python
from sc_telemetry import TelemetryClient

with TelemetryClient() as client:  # 127.0.0.1:2942
    for frame in client.stream():  # reconnects when the game exits
        if frame.actor and frame.actor.vitals and frame.actor.vitals.health:
            print("health:", frame.actor.vitals.health.current)
        if frame.vehicle and frame.vehicle.state:
            print("ship:", frame.vehicle.state.class_name)
```

Async:

```python
import asyncio
from sc_telemetry import AsyncTelemetryClient


async def main():
    async with AsyncTelemetryClient() as client:
        async for frame in client.stream():
            print(frame.to_dict())


asyncio.run(main())
```

### Windows (4.10.3 LIVE)

```powershell
setx GRPC_CLIENT_SERVER_ENABLED true
```

Fully quit the RSI Launcher (**tray icon → Quit**), start it again, launch the
game, spawn, then:

```powershell
pip install "sc-telemetry[grpc]"
sc-telemetry doctor
sc-telemetry watch
```

### 5.0 PTU

4.10 is **read-only** (`TelemetryStream` only). 5.0 adds
`ListTriggerableActions` and `TriggerGameAction`, plus `USER.cfg`:

```ini
server.game.telemetry.enabled = 1
; optional writes (any local process can then press allowlisted keys):
; server.game.telemetry.trigger.actions.enabled = 1
```

Some 5.0 PTU builds (from `5.0.202.35026`) do not start the local API at all.
When the game requires a passphrase (Options → Game Telemetry Passphrase), pass
it as gRPC metadata:

```bash
sc-telemetry watch --passphrase "$SC_TELEMETRY_PASSPHRASE"
```

```python
from sc_telemetry import TelemetryClient, TelemetryConfig

cfg = TelemetryConfig(enable_actions=True, passphrase="...")
with TelemetryClient(cfg) as client:
    for action in client.list_actions():
        print(action.action_name, action.category)
    # client.trigger("v_lights")   # real gameplay input; 4.10 raises ActionsUnsupported
```

Action RPCs are **opt-in** (`enable_actions=True`). On 4.10 they raise
`ActionsUnsupported` instead of failing the stream.

Never set `GRPC_CLIENT_SERVER_EXTERNAL`: the API has no password on 4.10 and
would be reachable on the LAN.

## CLI

| Command | What it does |
|---|---|
| `sc-telemetry doctor` | Checks `127.0.0.1:2942`, `Game.log` hints, `USER.cfg`, and prints enable steps for Windows, Wine and PTU |
| `sc-telemetry watch` | Pretty live view (`--json`, `--once N`, `--no-reconnect`) |
| `sc-telemetry record FILE` | Write a JSONL recording |
| `sc-telemetry replay FILE` | Play a recording (`--speed`, `--loop`) |
| `sc-telemetry mock` | Print the built-in mock scenario (no game, no gRPC) |
| `sc-telemetry mock-server` | Serve that scenario on gRPC (`--actions` for 5.0 RPCs) |
| `sc-telemetry extract-schema --out DIR` | Optional: pull `.proto` / `telemetry.desc` out of **your** `StarCitizen.exe` |

`--host`, `--port` and `--passphrase` (or `SC_TELEMETRY_HOST` /
`SC_TELEMETRY_PORT` / `SC_TELEMETRY_PASSPHRASE`) apply to the live commands.
`--sc-dir` / `SC_DIR` and `--channel` select the install for doctor and
extract-schema.

## Schema: why this library ships no `.proto` files

CIG's telemetry descriptors are embedded in `StarCitizen.exe`. This repo does
**not** vendor those files or generated `*_pb2.py` stubs.

The live client instead:

1. Speaks gRPC with **generic** stubs (`unary_stream` / `unary_unary` on the
   documented method paths).
2. Decodes protobuf **wire bytes** with a field-number map in
   `sc_telemetry.wire`, authored from public community documentation (not from
   copied `.proto` sources). Unknown tags are skipped; new 5.0-only sections
   such as shields simply appear when present.
3. Optionally, `sc-telemetry extract-schema` reads FileDescriptorProtos out of
   **your** install and writes `.proto` + a `telemetry.desc` for grpcurl. That
   is for inspection, not required to stream.

That combination works on 4.10.3 LIVE this week without a multi-gigabyte exe
scan or `protoc`, and it stays legal to ship under MIT.

## Mock stream (no game)

```python
from sc_telemetry import mock_stream

for frame in mock_stream(count=10):
    if frame.actor and frame.actor.vitals and frame.actor.vitals.health:
        print("health:", frame.actor.vitals.health.current)
```

`mock_stream()` loops a small made-up scenario. `sc-telemetry mock-server`
serves the same frames over gRPC so you can test a client without Star Citizen.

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

Each frame is a full snapshot, not a delta. `vehicle` and `weapons` are absent
when the player is not in a vehicle. proto3 omits default scalars on the wire,
so a reported `false`/`0` may arrive as `None`.

Helpers: `strip_entity_id()`, `is_absent_altitude()` (the `FLT_MAX` sentinel),
`TelemetryFrame.to_dict()` / `from_dict()`.

### Known gaps

The public telemetry stream does not include player position, radar contacts,
targets, scan results, or location and shard data. 4.10 LIVE has no
`TriggerGameAction`. 5.0 adds shields, hull health and master mode on the
vehicle, plus the action RPCs.

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[grpc]" pytest ruff build twine
ruff check . && ruff format --check .
pytest -q
python -m build && twine check dist/*
```

Tests do not need the game. Live-client tests use the in-process mock gRPC
server.

## Credits and licences

- Schema extraction and install discovery are adapted from
  [voidput/sc-telemetry](https://github.com/voidput/sc-telemetry) (MIT).
- Field numbers follow public community write-ups, especially
  [zolij's stream format gist](https://gist.github.com/zolij/5191b9c4ca28c6b476bb679dca34e2a9)
  and voidput's API reference. No CIG `.proto` files are copied into this repo.
- Other community projects studied (API shape only; see the changelog / PR):
  greenygh0st/sc-telemetry, Sokren/sc-telemetry-deck, ROBdk97/star-citizen-local-telemetry,
  Purzifal/sc_make_proto, dembadger/star-citizen-telemetry-simulator,
  TheBanjolorian/7hills-link, pinadesignjp/sc-telemetry, city028/sc-telemetry,
  theseuscz-cmyk/sc-telemetry, Oshamata/SC-Telemetry.

## License

MIT. See [LICENSE](LICENSE).
