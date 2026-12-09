# Agent instructions for sc-telemetry

Unofficial Python client for Star Citizen's **local** telemetry gRPC
service (`sc.game.telemetry.v1.GameTelemetryService`). Not affiliated
with Cloud Imperium Games.

Read this file before changing the library, docs, or examples. Human docs
live in `docs/` and `README.md`. Field list: `docs/field-reference.md`
(regenerate with `python scripts/gen_field_ref.py`).

## Hard rules

- Do **not** commit CIG `.proto` files, FileDescriptorSets, or generated
  `*_pb2` stubs. `extract-schema` writes those locally from the user's
  own `StarCitizen.exe`.
- Do **not** tag a release or publish to PyPI unless a human explicitly
  asks.
- Bind examples and docs to **`127.0.0.1`**. Never tell people to set
  `GRPC_CLIENT_SERVER_EXTERNAL`. 4.10 has no passphrase.
- Keep examples local (stdout, files on disk, or a mock server on
  loopback). Tests must run **without the game**. Use `mock_stream()`
  and `MockTelemetryServer`.
- Keep public models **provisional**. Capture-based units and presence
  notes belong in docstrings and `docs/concepts.md`.

## Layout

| Path | Role |
|---|---|
| `src/sc_telemetry/models.py` | Dataclasses + helpers (`entity_id`, `reported_altitude`, …) |
| `src/sc_telemetry/wire.py` | Pure-Python protobuf codec (no stubs) |
| `src/sc_telemetry/client.py` / `aio.py` | Sync / asyncio gRPC clients |
| `src/sc_telemetry/tracking.py` | `is_seated`, `in_vehicle`, `OccupancyTracker`, `HoldDebouncer` |
| `src/sc_telemetry/record.py` | JSONL v1/v2, gzip, `--redact` |
| `src/sc_telemetry/grpc_mock.py` | In-process mock GameTelemetryService |
| `src/sc_telemetry/cli.py` | `doctor`, `watch`, `record`, `replay`, `mock`, `mock-server`, `extract-schema` |
| `examples/` | Runnable cookbooks (CI-tested) |
| `docs/` | Human documentation |

Canonical import:

```python
from sc_telemetry import TelemetryClient, TelemetryConfig, is_seated
```

## 4.10 vs 5.0

| | 4.10 LIVE | 5.0 |
|---|---|---|
| Enable | Launcher env `GRPC_CLIENT_SERVER_ENABLED=true` (Wine: `user.reg` `HKCU\Environment`) | `USER.cfg` `server.game.telemetry.enabled = 1` |
| Port | **Always 2942** (`GRPC_CLIENT_SERVER_PORT` ignored) | typically 2942 |
| Auth | none | optional Bearer passphrase |
| Stream | read-only after spawn | same + optional `TriggerGameAction` |
| Extra vehicle fields | no shields / hull health / master_mode | those fields present |

`enable_actions=True` is required before `list_actions` / `trigger`.
4.10 raises `ActionsUnsupported`. Triggering an action is a **real
gameplay input** — mention CIG's terms; do not encourage ToS evasion.

## Presence, units, pitfalls

- Frames are **full snapshots**, ~20 Hz, **after spawn**. Menu = hang.
- Proto3: implicit scalars on a **present** parent decode as `False` /
  `0` / `""` / `_UNSPECIFIED`. Optional `gear` / `vtol` /
  `transformation` stay `None`. Empty optional messages (`g_meter {}`)
  are distinct from absent (`None`).
- `altitude` is `FLT_MAX` on every 4.10.3 vehicle frame. Use
  `instruments.reported_altitude` (falls back to `radar_altitude`).
- Oxygen is 0–1 on the wire (`oxygen_percent` is 0–100). Health /
  hunger / thirst are 0–100.
- Heading 0–360; north may be **360**. Use `heading_normalized`.
- After seat exit (~4.9 s on 4.10.3) `locomotion` / `seat_name` stay
  seated. Use `is_seated()` / `in_vehicle()` and
  `GAME_EVENT_TYPE_ACTOR_*_SEAT`.
- Vehicle / seat / weapon `name` suffixes are **per-session** entity
  ids. `class_name` has no suffix. Use `entity_id()` / `strip_entity_id()`.
- Annunciator `prox` flickers; wrap with `HoldDebouncer`.
- `uec_balance` is account-identifying. Recordings: `--redact`.
- Unknown protobuf tags land in `unknown_fields` at every level.

## Examples (must stay runnable in CI)

`print_vitals.py`, `low_vitals_alert.py`, `ship_status_panel.py`,
`mfd_page.py --headless`, `async_debounced_annunciators.py`,
`record_and_analyze.py`, `action_trigger.py --mock-actions`,
`seat_and_ship_changes.py`. Shared flags live in `examples/_common.py`.
`--mock` uses `mock_stream()` (no gRPC).

## Commands

```bash
pip install -e ".[dev,grpc]"
ruff check . && ruff format --check .
pytest -q
python scripts/gen_field_ref.py
python scripts/gen_llms_full.py
```

Python 3.10–3.13. Version stays `0.2.0` unless a human asks to bump it.
