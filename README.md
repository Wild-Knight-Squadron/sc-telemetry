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

> **Status: 0.2.0.** Sync and asyncio clients, a CLI, record/replay, and a mock
> gRPC server. All data models remain **provisional**. The live client does
> **not** ship CIG `.proto` files or generated stubs. 0.2.0 incorporates
> findings from live 4.10.3 LIVE captures (on foot + Gladius).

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
sc-telemetry doctor               # port, Wine registry, Game.log, enable steps
sc-telemetry watch --rate 10      # pretty live view (Ctrl+C to stop)
sc-telemetry record /tmp/sc.jsonl.gz --raw --redact
sc-telemetry replay /tmp/sc.jsonl.gz
```

`doctor` and `extract-schema` find the Wine prefix from `--prefix`,
`WINEPREFIX`, or LUG Helper's `~/.config/starcitizen-lug/winedir.conf`
(for example `/games/star-citizen`). `doctor` checks
`GRPC_CLIENT_SERVER_ENABLED` in that prefix's `user.reg`, not in this
process's environment.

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
| `sc-telemetry doctor` | Checks `127.0.0.1:2942`, Wine `user.reg`, `Game.log`, `USER.cfg`, enable steps |
| `sc-telemetry watch` | Pretty live view (`--json`, `--once N`, `--rate Hz`, `--changes`) |
| `sc-telemetry record FILE` | JSONL recording (`.jsonl.gz` is gzip). `--raw`, `--redact`, `--duration`, `--flush-interval` |
| `sc-telemetry replay FILE` | Play a recording (`--speed`, `--loop`, `--prefer-raw`) |
| `sc-telemetry mock` | Print the built-in mock scenario (no game, no gRPC) |
| `sc-telemetry mock-server` | Serve that scenario on gRPC (`--actions` for 5.0 RPCs) |
| `sc-telemetry extract-schema --out DIR` | Optional: pull `.proto` / `telemetry.desc` out of **your** `StarCitizen.exe` |

`--host`, `--port` and `--passphrase` (or `SC_TELEMETRY_HOST` /
`SC_TELEMETRY_PORT` / `SC_TELEMETRY_PASSPHRASE`) apply to the live commands.
`--prefix` / `WINEPREFIX`, `--sc-dir` / `SC_DIR` and `--channel` select the
install for doctor and extract-schema.

Recordings: v2 JSONL may include base64 protobuf bytes (`--raw`) so old
captures can be re-decoded after codec fixes. `--redact` strips
`uec_balance` (the only account-identifying field in the 4.10.3 stream)
so a file can be shared. v1 files still replay. Gzip is used automatically
when the path ends in `.gz` (about 30× smaller on ship frames). Ctrl+C /
SIGTERM print `wrote N frames` and exit.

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
field is provisional** and may change as the game's schema evolves.

**proto3 presence (4.10.3 LIVE):** when a *parent message* is present,
implicit scalars that were omitted on the wire decode as proto3 defaults
(`False` / `0` / `""` / `_UNSPECIFIED`). `None` is kept for proto3
`optional` scalars (`gear`, `vtol`, `transformation`) and for nested
messages that were not sent. An optional message can arrive empty (for
example `g_meter {}` with the engines off) — that is an instance with
default scalars, distinct from `None`.

Enum-like values are plain strings using the schema's names. Unknown
future values are kept as-is.

| Category | Model(s) | Units / notes (4.10.3 LIVE) |
|---|---|---|
| Player | `ActorFrame` | health / hunger / thirst 0..100; oxygen 0..1 (`oxygen_percent`); body temperature °C (`max` reported 100); heart rate bpm; gravity in g; pressure ~1.0 (likely atm) |
| Seat | `ActorState` | `locomotion`, `crew_role`, `seat_name` (entity-id suffix, per-session). After leaving a seat, locomotion/seat_name lag ~5 s; use `is_seated()` / `in_vehicle()` |
| Environment | `ActorEnvironment` | outside temperature °C, radiation, breathable, pressure |
| Ship | `VehicleState` | `name` has a per-session entity id; `class_name` does not. Speed m/s. Heading 0..360 (north may be 360; `heading_normalized` maps that to 0). Hydrogen fuel fraction, omitted while engines off. `altitude` is `FLT_MAX` on every 4.10.3 vehicle frame — use `reported_altitude` (falls back to radar). |
| 5.0-only | `shields`, `health`, `master_mode` | Absent on 4.10.3 LIVE. 5.0 also adds action RPCs. |
| Weapons | `WeaponsFrame` | preset, per-weapon power/ready (entity-id suffix on `name`) |
| Events | `GameEvent` | spawn, death, downed, respawn, `ACTOR_ENTER_SEAT` / `ACTOR_LEAVE_SEAT` |
| Force feedback | `ForceFeedbackFrame` | stick resistance/damping, gunfire, stick shaker |
| Turret | `TurretFrame` | turret light-amplification flag |

Each frame is a full snapshot, not a delta. `vehicle` and `weapons` are
absent when the player is not in a vehicle.

Helpers: `strip_entity_id()`, `entity_id()`, `is_absent_altitude()`,
`short_enum_label()`, `is_seated()` / `in_vehicle()` /
`OccupancyTracker`, `HoldDebouncer` (annunciators such as `prox` flicker),
`TelemetryFrame.to_dict()` / `from_dict()`. Unknown protobuf tags are
kept on `unknown_fields` at every nesting level and survive recordings.

### Known gaps

The public telemetry stream does not include player position, radar contacts,
targets, scan results, or location and shard data. 4.10 LIVE has no
`TriggerGameAction`. 5.0 adds shields, hull health and master mode on the
vehicle, plus the action RPCs.

## Updating

From an existing editable install on the PR branch (fish, Linux):

```fish
cd ~/Projects/sc-telemetry
git fetch origin
git checkout cursor/python-telemetry-client-f5fc
git pull origin cursor/python-telemetry-client-f5fc
source .venv/bin/activate.fish
pip install -e ".[grpc]"
sc-telemetry --version   # 0.2.0
```

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev,grpc]" build twine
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
