"""Unofficial Python client for Star Citizen's local telemetry gRPC service.

Not affiliated with, endorsed by, or sponsored by Cloud Imperium Games or
Roberts Space Industries. *Star Citizen* is a trademark of Cloud Imperium
Rights LLC.

Canonical imports::

    from sc_telemetry import TelemetryClient, TelemetryConfig, is_seated

See ``AGENTS.md`` and ``docs/`` for presence semantics, units, and pitfalls.
"""

from .aio import AsyncTelemetryClient
from .client import TelemetryClient
from .config import DEFAULT_HOST, DEFAULT_PORT, TelemetryConfig
from .exceptions import (
    ActionsDisabled,
    ActionsUnsupported,
    SchemaNotFound,
    TelemetryDecodeError,
    TelemetryError,
)
from .grpc_mock import MockTelemetryServer
from .mock import SCENARIO_LENGTH, mock_stream, sample_frame
from .models import (
    ActionResult,
    ActorCrewRole,
    ActorEnvironment,
    ActorFrame,
    ActorLocomotion,
    ActorState,
    ActorVitals,
    AnnunciatorState,
    EventsFrame,
    ForceFeedbackFrame,
    GameEvent,
    GameEventType,
    Gauge,
    TelemetryFrame,
    TriggerableAction,
    TriggerGameActionStatus,
    TurretFrame,
    VehicleFrame,
    VehicleState,
    WeaponsFrame,
    entity_id,
    is_absent_altitude,
    short_enum_label,
    strip_entity_id,
)
from .record import (
    RECORDING_VERSION,
    RecordingWriter,
    iter_recording,
    paced_replay,
    redact_frame,
    replay_frames,
)
from .tracking import HoldDebouncer, OccupancyTracker, in_vehicle, is_seated

__version__ = "0.2.0"

__all__ = [
    "DEFAULT_HOST",
    "DEFAULT_PORT",
    "SCENARIO_LENGTH",
    "ActionResult",
    "ActionsDisabled",
    "ActionsUnsupported",
    "ActorCrewRole",
    "ActorEnvironment",
    "ActorFrame",
    "ActorLocomotion",
    "ActorState",
    "ActorVitals",
    "AnnunciatorState",
    "AsyncTelemetryClient",
    "EventsFrame",
    "ForceFeedbackFrame",
    "GameEvent",
    "GameEventType",
    "Gauge",
    "HoldDebouncer",
    "MockTelemetryServer",
    "OccupancyTracker",
    "RECORDING_VERSION",
    "RecordingWriter",
    "SchemaNotFound",
    "TelemetryClient",
    "TelemetryConfig",
    "TelemetryDecodeError",
    "TelemetryError",
    "TelemetryFrame",
    "TriggerGameActionStatus",
    "TriggerableAction",
    "TurretFrame",
    "VehicleFrame",
    "VehicleState",
    "WeaponsFrame",
    "__version__",
    "entity_id",
    "in_vehicle",
    "is_absent_altitude",
    "is_seated",
    "iter_recording",
    "mock_stream",
    "paced_replay",
    "redact_frame",
    "replay_frames",
    "sample_frame",
    "short_enum_label",
    "strip_entity_id",
]
