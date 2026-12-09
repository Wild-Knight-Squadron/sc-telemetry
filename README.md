# sc-telemetry

**Unofficial** Python client for Star Citizen's **local telemetry gRPC
service** (`sc.game.telemetry.v1.GameTelemetryService`). Use it to build
touch-screen MFD panels and other local tools that read player and ship
state from the running game.

This project is **not affiliated with, endorsed by, or sponsored by**
Cloud Imperium Games or Roberts Space Industries. *Star Citizen* is a
trademark of Cloud Imperium Rights LLC. CIG has not published official
docs for this API. All field names and units are **provisional**.

The library **does not ship** CIG `.proto` files or generated stubs. It
decodes the wire format in pure Python. Do not commit descriptors extracted
from `StarCitizen.exe`.

> **Status: 0.2.0** — tested against 4.10.3 LIVE on Linux/Wine (on foot and
> Gladius). Python 3.10+.

## Install

```bash
pip install "sc-telemetry[grpc]"   # live game, CLI, mock gRPC server
```

From a clone:

```bash
pip install -e ".[dev,grpc]"
```

The core (models + `mock_stream`) has no runtime dependencies. The `grpc`
extra is required to talk to the game.

## 30-second quick start

Frames start **after you spawn**, not at the menu. Default
`127.0.0.1:2942`.

Sync:

```python
from sc_telemetry import TelemetryClient, is_seated

with TelemetryClient() as client:
    for frame in client.stream():
        vitals = frame.actor.vitals if frame.actor else None
        if vitals and vitals.health:
            print("hp", vitals.health.current, "seated", is_seated(frame))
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

Without the game:

```bash
sc-telemetry mock --count 4
sc-telemetry mock-server          # then watch/record against 127.0.0.1:2942
```

## Enable telemetry

| Version | How | Port |
|---|---|---|
| **4.10 LIVE** | `GRPC_CLIENT_SERVER_ENABLED=true` in the **launcher** environment. On Wine/LUG, set it in the prefix registry (`user.reg` `HKCU\Environment`). Port `GRPC_CLIENT_SERVER_PORT` is **ignored**. | always **2942** |
| **5.0 PTU** | `USER.cfg`: `server.game.telemetry.enabled = 1`. Optional passphrase as gRPC `authorization: Bearer`. Optional writes: `server.game.telemetry.trigger.actions.enabled = 1`. | typically 2942 |

Never set `GRPC_CLIENT_SERVER_EXTERNAL` — on 4.10 the API has no password
and would listen off loopback.

Spawn a character, then:

```bash
sc-telemetry doctor               # --prefix for Wine / LUG
sc-telemetry watch --rate 10
```

Full steps: [docs/enabling.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/enabling.md).

## CLI

| Command | Purpose |
|---|---|
| `sc-telemetry doctor` | Port, Wine registry, Game.log, enable hints |
| `sc-telemetry watch` | Live view (`--rate`, `--changes`, `--json`) |
| `sc-telemetry record FILE` | JSONL (`.gz`, `--raw`, `--redact`) |
| `sc-telemetry replay FILE` | Replay a recording |
| `sc-telemetry mock` / `mock-server` | No game |
| `sc-telemetry extract-schema --out DIR` | Optional: descriptors from **your** exe |

See [docs/cli.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/cli.md).

## Docs

| Doc | What |
|---|---|
| [docs/getting-started.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/getting-started.md) | Install, first stream, mock |
| [docs/enabling.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/enabling.md) | Windows / Wine / LUG, 4.10 vs 5.0 |
| [docs/concepts.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/concepts.md) | Snapshots, presence, FLT_MAX, seat lag, units |
| [docs/field-reference.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/field-reference.md) | Every model field |
| [docs/cli.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/cli.md) | Commands and flags |
| [docs/recording.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/recording.md) | JSONL v1/v2, gzip, redact |
| [docs/errors.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/errors.md) | Reconnect vs skip vs fatal |
| [docs/actions.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/actions.md) | 5.0 TriggerGameAction (opt-in) |
| [docs/testing.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/testing.md) | mock, mock-server, replay |
| [docs/troubleshooting.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/troubleshooting.md) | doctor output |
| [docs/faq.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/docs/faq.md) | Short answers |
| [examples/](https://github.com/Wild-Knight-Squadron/sc-telemetry/tree/main/examples) | Runnable cookbooks |
| [AGENTS.md](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/AGENTS.md) | Instructions for coding agents |

## Known gaps

The public telemetry stream does not include player position, radar
contacts, targets, scan results, or location and shard data. 4.10 LIVE
has no `TriggerGameAction`. 5.0 adds shields, hull health and master
mode on the vehicle, plus the action RPCs.

## Updating

```fish
cd ~/Projects/sc-telemetry
git checkout main
git pull
source .venv/bin/activate.fish
pip install -e ".[grpc]"
```

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev,grpc]"
ruff check . && ruff format --check .
pytest -q
python scripts/gen_field_ref.py
python scripts/gen_llms_full.py
```

Tests do not need the game. Cookbook examples run against `mock_stream()`
and the in-process mock gRPC server.

## License

MIT. See [LICENSE](https://github.com/Wild-Knight-Squadron/sc-telemetry/blob/main/LICENSE). Schema extraction / install discovery adapted
from [voidput/sc-telemetry](https://github.com/voidput/sc-telemetry) (MIT).
