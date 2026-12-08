"""sc-telemetry: unofficial Python client for Star Citizen's local telemetry service.

Early development. Not affiliated with or endorsed by Cloud Imperium Games.
"""

from .mock import SCENARIO_LENGTH, mock_stream, sample_frame
from .models import (
    ActorEnvironment,
    ActorFrame,
    ActorState,
    ActorVitals,
    EventsFrame,
    ForceFeedbackFrame,
    GameEvent,
    Gauge,
    TelemetryFrame,
    TurretFrame,
    VehicleFrame,
    VehicleState,
    WeaponsFrame,
    is_absent_altitude,
    strip_entity_id,
)

__version__ = "0.0.1"

__all__ = [
    "SCENARIO_LENGTH",
    "ActorEnvironment",
    "ActorFrame",
    "ActorState",
    "ActorVitals",
    "EventsFrame",
    "ForceFeedbackFrame",
    "GameEvent",
    "Gauge",
    "TelemetryFrame",
    "TurretFrame",
    "VehicleFrame",
    "VehicleState",
    "WeaponsFrame",
    "__version__",
    "is_absent_altitude",
    "mock_stream",
    "sample_frame",
    "strip_entity_id",
]
