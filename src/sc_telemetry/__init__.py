"""sc-telemetry: unofficial Python client for Star Citizen's local telemetry service.

Early development. Not affiliated with or endorsed by Cloud Imperium Games.
"""

from .aio import AsyncTelemetryClient
from .client import TelemetryClient
from .config import DEFAULT_HOST, DEFAULT_PORT, TelemetryConfig
from .exceptions import ActionsDisabled, ActionsUnsupported, SchemaNotFound, TelemetryError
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
    is_absent_altitude,
    strip_entity_id,
)
from .record import RecordingWriter, iter_recording, replay_frames

__version__ = "0.1.0"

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
    "MockTelemetryServer",
    "RecordingWriter",
    "SchemaNotFound",
    "TelemetryClient",
    "TelemetryConfig",
    "TelemetryError",
    "TelemetryFrame",
    "TriggerGameActionStatus",
    "TriggerableAction",
    "TurretFrame",
    "VehicleFrame",
    "VehicleState",
    "WeaponsFrame",
    "__version__",
    "is_absent_altitude",
    "iter_recording",
    "mock_stream",
    "replay_frames",
    "sample_frame",
    "strip_entity_id",
]
