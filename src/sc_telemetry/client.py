"""Synchronous gRPC client for Star Citizen's local telemetry service.

Uses a generic gRPC stub and :mod:`sc_telemetry.wire` so this package never
needs CIG ``.proto`` files or generated Python stubs.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterator
from typing import Any

from .config import METHOD_LIST, METHOD_STREAM, METHOD_TRIGGER, TelemetryConfig
from .exceptions import (
    ActionsDisabled,
    ActionsUnsupported,
    TelemetryDecodeError,
    TelemetryError,
)
from .models import ActionResult, TelemetryFrame, TriggerableAction, TriggerGameActionStatus
from .wire import (
    decode_list_actions_response,
    decode_stream_response,
    decode_trigger_response,
    encode_trigger_request,
)

__all__ = ["TelemetryClient"]

log = logging.getLogger("sc_telemetry")

OnSnapshot = Callable[[TelemetryFrame], None]
OnEvent = Callable[[Any, TelemetryFrame], None]
OnStatus = Callable[[str], None]
OnDecodeError = Callable[[TelemetryDecodeError, bytes], None]


def _grpc():
    try:
        import grpc
    except ImportError as exc:
        raise ImportError(
            'Live gRPC support requires the grpc extra: pip install "sc-telemetry[grpc]"'
        ) from exc
    return grpc


def _is_fatal_rpc(exc: BaseException) -> bool:
    grpc = _grpc()
    code = getattr(exc, "code", None)
    if not callable(code):
        return False
    try:
        status = code()
    except Exception:
        return False
    return status in (
        grpc.StatusCode.UNAUTHENTICATED,
        grpc.StatusCode.PERMISSION_DENIED,
        grpc.StatusCode.INVALID_ARGUMENT,
    )


def _is_actions_missing(exc: BaseException) -> bool:
    grpc = _grpc()
    code = getattr(exc, "code", None)
    if callable(code):
        try:
            status = code()
        except Exception:
            return False
        return status in (grpc.StatusCode.UNIMPLEMENTED, grpc.StatusCode.NOT_FOUND)
    return False


class TelemetryClient:
    """Synchronous client for ``sc.game.telemetry.v1.GameTelemetryService``.

    Connects over plaintext gRPC to ``127.0.0.1:2942`` by default. Frames
    start **after spawn**. The RPC ends when the game exits; :meth:`stream`
    reconnects with exponential backoff unless ``reconnect=False``.

    Undecodable protobuf blobs are skipped (see :attr:`decode_errors`) so a
    bad frame does not trigger a reconnect loop.

    Iteration::

        with TelemetryClient() as client:
            for frame in client.stream():
                print(frame.actor)

    Callbacks::

        client = TelemetryClient()
        client.on_snapshot(print)
        client.run()

    Action RPCs (5.0 only) require ``TelemetryConfig(enable_actions=True)``.
    On 4.10 LIVE they raise :class:`~sc_telemetry.exceptions.ActionsUnsupported`.
    """

    def __init__(
        self,
        config: TelemetryConfig | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        **overrides: Any,
    ) -> None:
        if config is None:
            config = TelemetryConfig.from_env(**overrides)
        elif overrides:
            for key, value in overrides.items():
                setattr(config, key, value)
        self.config = config
        self._sleep = sleep
        self._channel = None
        self._snapshot_cbs: list[OnSnapshot] = []
        self._event_cbs: list[OnEvent] = []
        self._connect_cbs: list[OnStatus] = []
        self._disconnect_cbs: list[OnStatus] = []
        self._decode_error_cbs: list[OnDecodeError] = []
        self._stop = False
        self._actions_ok: bool | None = None
        self.decode_errors = 0

    # -- lifecycle ----------------------------------------------------------

    def connect(self) -> None:
        """Open a plaintext channel to :attr:`TelemetryConfig.target`."""
        grpc = _grpc()
        if self._channel is not None:
            return
        self._channel = grpc.insecure_channel(self.config.target)

    def close(self) -> None:
        """Close the gRPC channel if open."""
        if self._channel is not None:
            self._channel.close()
            self._channel = None

    def __enter__(self) -> TelemetryClient:
        self.connect()
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def stop(self) -> None:
        """Ask :meth:`stream` / :meth:`run` to exit after the current frame."""
        self._stop = True

    # -- callbacks ----------------------------------------------------------

    def on_snapshot(self, callback: OnSnapshot) -> None:
        """Register ``callback(frame)`` for every decoded snapshot."""
        self._snapshot_cbs.append(callback)

    def on_event(self, callback: OnEvent) -> None:
        """Register ``callback(event, frame)`` for each :class:`GameEvent`."""
        self._event_cbs.append(callback)

    def on_connect(self, callback: OnStatus) -> None:
        """Register ``callback(reason)`` when a stream RPC is about to start."""
        self._connect_cbs.append(callback)

    def on_disconnect(self, callback: OnStatus) -> None:
        """Register ``callback(reason)`` when the stream ends before reconnect."""
        self._disconnect_cbs.append(callback)

    def on_decode_error(self, callback: OnDecodeError) -> None:
        """Register ``callback(exc, raw_bytes)`` when a frame fails to decode."""
        self._decode_error_cbs.append(callback)

    def _notify_snapshots(self, frame: TelemetryFrame) -> None:
        for cb in self._snapshot_cbs:
            cb(frame)
        if frame.events is not None:
            for event in frame.events.events:
                for cb in self._event_cbs:
                    cb(event, frame)

    # -- stream -------------------------------------------------------------

    def stream(
        self, *, reconnect: bool | None = None, count: int | None = None
    ) -> Iterator[TelemetryFrame]:
        """Yield frames from the live stream.

        Reconnects with exponential backoff when the stream ends (the game
        exits) or the server is down. Frames typically start only after the
        local player has spawned.
        """
        grpc = _grpc()
        self._stop = False
        self.connect()
        do_reconnect = self.config.reconnect if reconnect is None else reconnect
        delay = self.config.backoff_initial
        yielded = 0
        while not self._stop:
            reason = "stream ended"
            saw_frame = False
            try:
                call = self._channel.unary_stream(  # type: ignore[union-attr]
                    METHOD_STREAM,
                    request_serializer=lambda _msg: b"",
                    response_deserializer=lambda blob: blob,
                )
                log.debug("connecting to telemetry at %s", self.config.target)
                for cb in self._connect_cbs:
                    cb("connecting")
                for blob in call(b"", metadata=self.config.metadata()):
                    if self._stop:
                        return
                    try:
                        frame = decode_stream_response(blob)
                    except TelemetryDecodeError as exc:
                        self.decode_errors += 1
                        log.warning("skipping undecodable telemetry frame (%s)", exc)
                        for cb in self._decode_error_cbs:
                            cb(exc, blob)
                        continue
                    frame.raw = blob
                    if not saw_frame:
                        saw_frame = True
                        delay = self.config.backoff_initial
                        log.info("receiving telemetry from %s", self.config.target)
                    yield frame
                    self._notify_snapshots(frame)
                    yielded += 1
                    if count is not None and yielded >= count:
                        return
            except grpc.RpcError as exc:
                if self._stop:
                    return
                if _is_fatal_rpc(exc):
                    raise
                reason = _rpc_reason(exc)
                log.info("telemetry disconnected (%s)", reason)
            except OSError as exc:
                reason = str(exc) or type(exc).__name__
                log.info("telemetry disconnected (%s)", reason)

            if not do_reconnect or self._stop:
                return
            for cb in self._disconnect_cbs:
                cb(reason)
            self._sleep(delay)
            delay = min(delay * 2, self.config.backoff_max)

    def run(self, *, reconnect: bool | None = None, count: int | None = None) -> None:
        """Consume the stream, firing snapshot/event callbacks until stopped."""
        for _frame in self.stream(reconnect=reconnect, count=count):
            pass

    # -- actions (5.0+, opt-in) ---------------------------------------------

    @property
    def actions_supported(self) -> bool | None:
        """``True``/``False`` after a probe, or ``None`` if not yet attempted."""
        return self._actions_ok

    def list_actions(self) -> list[TriggerableAction]:
        """Return allowlisted 5.0 actions. Raises if actions are off or missing."""
        self._require_actions()
        grpc = _grpc()
        self.connect()
        call = self._channel.unary_unary(  # type: ignore[union-attr]
            METHOD_LIST,
            request_serializer=lambda _msg: b"",
            response_deserializer=decode_list_actions_response,
        )
        try:
            actions = call(b"", metadata=self.config.metadata())
        except grpc.RpcError as exc:
            if _is_actions_missing(exc):
                self._actions_ok = False
                raise ActionsUnsupported(
                    "this game build has no ListTriggerableActions RPC (4.10 is read-only)"
                ) from exc
            raise TelemetryError(_rpc_reason(exc)) from exc
        self._actions_ok = True
        return list(actions)

    def trigger(self, action_name: str, hold_ms: int | None = None) -> ActionResult:
        """Fire a 5.0 ``TriggerGameAction``. This is a real gameplay input."""
        self._require_actions()
        if not action_name:
            raise ValueError("action_name is required")
        grpc = _grpc()
        self.connect()
        call = self._channel.unary_unary(  # type: ignore[union-attr]
            METHOD_TRIGGER,
            request_serializer=lambda _msg: _msg,
            response_deserializer=decode_trigger_response,
        )
        try:
            parsed = call(
                encode_trigger_request(action_name, hold_ms),
                metadata=self.config.metadata(),
            )
        except grpc.RpcError as exc:
            if _is_actions_missing(exc):
                self._actions_ok = False
                raise ActionsUnsupported(
                    "this game build has no TriggerGameAction RPC (4.10 is read-only)"
                ) from exc
            raise TelemetryError(_rpc_reason(exc)) from exc
        self._actions_ok = True
        return ActionResult(
            status=parsed.status or TriggerGameActionStatus.UNSPECIFIED, message=parsed.message
        )

    def _require_actions(self) -> None:
        if not self.config.enable_actions:
            raise ActionsDisabled(
                "action RPCs are opt-in; construct TelemetryClient with enable_actions=True"
            )
        if self._actions_ok is False:
            raise ActionsUnsupported("this game build has no action RPCs (4.10 is read-only)")


def _rpc_reason(exc: BaseException) -> str:
    code = getattr(exc, "code", None)
    details = getattr(exc, "details", None)
    bits = []
    if callable(code):
        try:
            bits.append(str(code()))
        except Exception:
            pass
    if callable(details):
        try:
            text = details()
            if text:
                bits.append(text)
        except Exception:
            pass
    return ": ".join(bits) if bits else type(exc).__name__
