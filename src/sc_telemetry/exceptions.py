"""Errors raised by the live telemetry client."""

from __future__ import annotations

__all__ = [
    "ActionsDisabled",
    "ActionsUnsupported",
    "SchemaNotFound",
    "TelemetryDecodeError",
    "TelemetryError",
]


class TelemetryError(Exception):
    """Base class for live-client errors."""


class TelemetryDecodeError(TelemetryError):
    """A stream frame could not be decoded as protobuf."""


class ActionsDisabled(TelemetryError):
    """Action RPCs were called without ``enable_actions=True``."""


class ActionsUnsupported(TelemetryError):
    """The connected game build has no action RPCs (typical of 4.10 LIVE)."""


class SchemaNotFound(TelemetryError):
    """No telemetry FileDescriptorProto was found in the given executable."""
