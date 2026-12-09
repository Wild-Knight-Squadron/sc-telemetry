# Testing without the game

## `mock_stream()` — no gRPC

Deterministic 8-frame loop: spawn on foot, enter a landed ship, fly, leave.

```python
from sc_telemetry import mock_stream, sample_frame

assert sample_frame(0).events is not None
for frame in mock_stream(count=16):
    ...
```

`sc-telemetry mock --count 8 --json`

## `MockTelemetryServer` — real gRPC, fake game

```python
from sc_telemetry import MockTelemetryServer, TelemetryClient, TelemetryConfig

with MockTelemetryServer(interval=0.0, loop=True) as srv:
    cfg = TelemetryConfig(host="127.0.0.1", port=srv.bound_port, reconnect=False)
    with TelemetryClient(cfg) as client:
        frames = list(client.stream(count=4, reconnect=False))
```

CLI: `sc-telemetry mock-server --port 2942 --actions`

Pytest uses this server; you do not need Star Citizen for CI.

## Recordings

Write JSONL from mock frames or a live session, then `replay_frames()` /
`sc-telemetry replay`. See [recording.md](recording.md).

## Schema round-trip (optional)

`tests/test_schema_roundtrip.py` runs 300 random encode/decode passes
**only** when a local `telemetry.desc` exists (`SC_TELEMETRY_DESC` or
`~/.cache/sc-telemetry/telemetry.desc`). Skipped in CI. Do not commit that
file.

```bash
ruff check . && ruff format --check .
pytest -q
```
