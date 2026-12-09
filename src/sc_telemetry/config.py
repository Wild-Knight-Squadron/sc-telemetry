"""Connection settings for the local Game Telemetry gRPC service."""

from __future__ import annotations

import os
from dataclasses import dataclass

__all__ = [
    "DEFAULT_HOST",
    "DEFAULT_PORT",
    "METHOD_LIST",
    "METHOD_STREAM",
    "METHOD_TRIGGER",
    "SERVICE_NAME",
    "TelemetryConfig",
]

DEFAULT_HOST = "127.0.0.1"
#: Observed default on LIVE 4.10 (the game ignores ``GRPC_CLIENT_SERVER_PORT`` there).
DEFAULT_PORT = 2942

SERVICE_NAME = "sc.game.telemetry.v1.GameTelemetryService"
METHOD_STREAM = f"/{SERVICE_NAME}/TelemetryStream"
METHOD_TRIGGER = f"/{SERVICE_NAME}/TriggerGameAction"
METHOD_LIST = f"/{SERVICE_NAME}/ListTriggerableActions"


def _env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    return value


@dataclass
class TelemetryConfig:
    """Where and how to talk to the game's local telemetry server.

    Environment overrides (used by the CLI, and by :meth:`from_env`):

    * ``SC_TELEMETRY_HOST``
    * ``SC_TELEMETRY_PORT``
    * ``SC_TELEMETRY_PASSPHRASE``
    """

    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    #: Optional 5.0+ passphrase, sent as ``authorization: Bearer <passphrase>``.
    passphrase: str | None = None
    #: Expose ``ListTriggerableActions`` / ``TriggerGameAction``. Off by default:
    #: 4.10 is read-only, and triggering inputs is a real gameplay side-effect.
    enable_actions: bool = False
    #: Reconnect with backoff when the stream ends (game exit) or the port is down.
    reconnect: bool = True
    backoff_initial: float = 0.5
    backoff_max: float = 10.0
    #: Seconds to wait for a TCP/gRPC connect. ``None`` uses grpc's default.
    connect_timeout: float | None = 5.0

    @property
    def target(self) -> str:
        """``host:port`` string passed to gRPC."""
        return f"{self.host}:{self.port}"

    def metadata(self) -> tuple[tuple[str, str], ...]:
        """gRPC metadata tuples, including Bearer passphrase when set."""
        if not self.passphrase:
            return ()
        return (("authorization", f"Bearer {self.passphrase}"),)

    @classmethod
    def from_env(cls, **overrides: object) -> TelemetryConfig:
        host = _env("SC_TELEMETRY_HOST", DEFAULT_HOST) or DEFAULT_HOST
        port_raw = _env("SC_TELEMETRY_PORT")
        port = int(port_raw) if port_raw else DEFAULT_PORT
        passphrase = _env("SC_TELEMETRY_PASSPHRASE")
        data: dict[str, object] = {"host": host, "port": port, "passphrase": passphrase}
        data.update(overrides)
        return cls(**data)  # type: ignore[arg-type]
