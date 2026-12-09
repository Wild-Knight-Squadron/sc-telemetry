"""sc-telemetry: unofficial Python client for Star Citizen's local telemetry service.

Early development. Not affiliated with or endorsed by Cloud Imperium Games.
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
    ActorEnvironment,
    ActorFrame,
    ActorState,
    ActorVitals,
    EventsFrame,
    ForceFeedbackFrame,
    GameEvent,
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
from .record import RecordingWriter, iter_recording, redact_frame, replay_frames
from .tracking import HoldDebouncer, OccupancyTracker, in_vehicle, is_seated

__version__ = "0.2.0"

__all__ = [
    "DEFAULT_HOST",
    "DEFAULT_PORT",
    "SCENARIO_LENGTH",
    "ActionResult",
    "ActionsDisabled",
    "ActionsUnsupported",
    "ActorEnvironment",
    "ActorFrame",
    "ActorState",
    "ActorVitals",
    "AsyncTelemetryClient",
    "EventsFrame",
    "ForceFeedbackFrame",
    "GameEvent",
    "Gauge",
    "HoldDebouncer",
    "MockTelemetryServer",
    "OccupancyTracker",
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
    "redact_frame",
    "replay_frames",
    "sample_frame",
    "short_enum_label",
    "strip_entity_id",
]
