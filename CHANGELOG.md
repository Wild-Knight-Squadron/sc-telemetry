# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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

[Unreleased]: https://github.com/Wild-Knight-Squadron/sc-telemetry/compare/v0.0.1...HEAD
[0.0.1]: https://github.com/Wild-Knight-Squadron/sc-telemetry/releases/tag/v0.0.1
