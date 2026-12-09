# Getting started

## Install

```bash
pip install "sc-telemetry[grpc]"
```

From a git clone (recommended while the package is pre-alpha):

```bash
python -m venv .venv
. .venv/bin/activate          # fish: source .venv/bin/activate.fish
pip install -e ".[dev,grpc]"
```

Requires Python 3.10+. The `grpc` extra (`grpcio`, `protobuf`) is needed
to talk to the game, run `watch` / `record` / `mock-server`, and run
live-client tests.

## Enable the game API

See [enabling.md](enabling.md). Short version for 4.10.3 LIVE:

- Windows: `setx GRPC_CLIENT_SERVER_ENABLED true`, fully quit the RSI
  Launcher, relaunch, spawn.
- Linux/Wine/LUG: set the same value in the Wine prefix
  `HKCU\Environment`, `wineserver -k`, fully quit the launcher, spawn.
- Default listen address: `127.0.0.1:2942`. Frames start **after spawn**.

```bash
sc-telemetry doctor
sc-telemetry watch --rate 10
```

## Minimal sync client

```python
from sc_telemetry import TelemetryClient, is_seated

with TelemetryClient() as client:  # 127.0.0.1:2942
    for frame in client.stream():  # reconnects when the game exits
        if frame.actor and frame.actor.vitals and frame.actor.vitals.health:
            print("hp", frame.actor.vitals.health.current, "seated", is_seated(frame))
```

## Minimal async client

```python
import asyncio
from sc_telemetry import AsyncTelemetryClient


async def main():
    async with AsyncTelemetryClient() as client:
        async for frame in client.stream():
            ship = frame.vehicle.state if frame.vehicle else None
            print(ship.class_name if ship else "on foot")


asyncio.run(main())
```

## Without the game

```python
from sc_telemetry import mock_stream

for frame in mock_stream(count=8):
    print(frame.to_dict())
```

```bash
sc-telemetry mock-server --port 2942
# other terminal:
sc-telemetry watch --port 2942 --once 5 --json
```

Next: [concepts.md](concepts.md) (presence, FLT_MAX, seat lag) and the
[examples/](../examples/README.md) cookbook.
