# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- README links are now absolute GitHub URLs so they work on PyPI.

## [0.2.0] - 2026-12-09

### Added

- proto3 defaults for implicit scalars when the parent message is present;
  optional fields (`gear`, `vtol`, `transformation`, nested messages) keep
  `None`. Empty optional messages (e.g. `g_meter {}`) are distinct from absent.
- `unknown_fields` at every nesting level, included in `to_dict()` / recordings.
- `TelemetryDecodeError`; bad frames are skipped and counted (`decode_errors`,
  `on_decode_error`) instead of reconnect-looping.
- Units, percentage helpers, `heading_normalized`, `reported_altitude`,
  `entity_id()` / `.vehicle_id` / `.seat_id`, `is_seated()` / `in_vehicle()`,
  `OccupancyTracker`, `HoldDebouncer`.
- Recording v2: optional base64 raw protobuf, `.jsonl.gz`, `--redact`
  (`uec_balance`), `--duration`, `--flush-interval`, clean SIGINT/SIGTERM.
- Wine prefix discovery (`--prefix`, `WINEPREFIX`, LUG `winedir.conf`);
  doctor reads `GRPC_CLIENT_SERVER_ENABLED` from `user.reg`.
- `watch --rate` / `--changes`; more vitals and environment in the live view.
- mmap-based `extract-schema`. Schema-driven random round-trip test (skipped
  in CI unless a local `telemetry.desc` is present).
- Markdown docs under `docs/` (getting started, enabling, concepts,
  generated field reference, CLI, recording, errors, actions, testing,
  troubleshooting, FAQ).
- Cookbook examples: vitals HUD, low-vitals alert, ship status panel,
  headless MFD skeleton, async debounced annunciators, record/analyze,
  5.0 action trigger, seat/ship change detection.
- AI-tool files: `AGENTS.md`, `llms.txt`, `llms-full.txt`, `CLAUDE.md`,
  `.cursor/rules`.
- CI runs the cookbook examples against the mock stream / mock gRPC
  server and checks relative Markdown links.

### Fixed

- `watch` crash on a `Gauge` with `current=None` (health 0 omitted by proto3).
- Event labels: `ACTOR_ENTER_SEAT` / `ACTOR_LEAVE_SEAT` no longer both print
  as `SEAT`; `ON_FOOT` no longer prints as `FOOT`.
- Ship line uses `radar_altitude` when `altitude` is `FLT_MAX`; hides 5.0-only
  fields and `preset None` on 4.10.3.

### Changed

- Package version 0.2.0. Models remain provisional.

## 0.1.0 - 2026-12-08

Internal milestone; not published to PyPI and not tagged in git.

### Added

- Sync `TelemetryClient` and asyncio `AsyncTelemetryClient` that connect to
  `sc.game.telemetry.v1.GameTelemetryService` with generic gRPC stubs (no
  vendored CIG `.proto` files or generated `*_pb2` modules).
- Pure-Python protobuf decoder/encoder (`sc_telemetry.wire`) that maps frames
  onto the existing dataclasses and skips unknown tags.
- Reconnect with exponential backoff; frames are expected only after spawn.
- Configurable host, port and optional 5.0 passphrase (`authorization: Bearer`).
- Action API (`list_actions` / `trigger`) behind `enable_actions=True`; 4.10
  builds raise `ActionsUnsupported`.
- JSONL record/replay (`RecordingWriter`, `sc-telemetry record` / `replay`).
- Mock gRPC server (`sc-telemetry mock-server`) for tests and local development.
- CLI: `doctor`, `watch`, `record`, `replay`, `mock`, `mock-server`,
  `extract-schema`.
- Optional schema extractor that reads FileDescriptorProtos from the user's
  own `StarCitizen.exe` (adapted from voidput/sc-telemetry, MIT).

### Changed

- Package version 0.1.0. Models remain provisional.

## [0.0.1] - 2026-12-08

### Added

- Initial skeleton release.
- Typed, provisional dataclass models for the documented telemetry categories:
  player (vitals, state, environment), vehicle (ship) status, weapons, events,
  force feedback and turret.
- `TelemetryFrame`, the top-level snapshot for one stream frame.
- `mock_stream()` generator that yields deterministic sample frames for
  development and testing without the game running.
- `strip_entity_id()` helper for names that carry a trailing entity id.
- Test suite and CI (lint + tests on Python 3.10-3.13).

[Unreleased]: https://github.com/Wild-Knight-Squadron/sc-telemetry/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/Wild-Knight-Squadron/sc-telemetry/releases/tag/v0.2.0
[0.0.1]: https://pypi.org/project/sc-telemetry/0.0.1/
