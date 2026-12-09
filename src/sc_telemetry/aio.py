"""Asyncio gRPC client for Star Citizen's local telemetry service."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from typing import Any

from .client import _is_actions_missing, _is_fatal_rpc, _rpc_reason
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

__all__ = ["AsyncTelemetryClient"]

log = logging.getLogger("sc_telemetry")

OnSnapshot = Callable[[TelemetryFrame], Any]
OnEvent = Callable[[Any, TelemetryFrame], Any]
OnStatus = Callable[[str], Any]
OnDecodeError = Callable[[TelemetryDecodeError, bytes], Any]


def _grpc():
    try:
        import grpc
        from grpc import aio as grpc_aio
    except ImportError as exc:
        raise ImportError(
            'Live gRPC support requires the grpc extra: pip install "sc-telemetry[grpc]"'
        ) from exc
    return grpc, grpc_aio


class AsyncTelemetryClient:
    """Asyncio counterpart of :class:`~sc_telemetry.client.TelemetryClient`.

    Same reconnect, decode-skip, and opt-in action behaviour as the sync
    client. Use ``async with`` / ``async for``::

        async with AsyncTelemetryClient() as client:
            async for frame in client.stream():
                print(frame.actor)
    """

    def __init__(self, config: TelemetryConfig | None = None, **overrides: Any) -> None:
        if config is None:
            config = TelemetryConfig.from_env(**overrides)
        elif overrides:
            for key, value in overrides.items():
                setattr(config, key, value)
        self.config = config
        self._channel = None
        self._snapshot_cbs: list[OnSnapshot] = []
        self._event_cbs: list[OnEvent] = []
        self._connect_cbs: list[OnStatus] = []
        self._disconnect_cbs: list[OnStatus] = []
        self._decode_error_cbs: list[OnDecodeError] = []
        self._stop = False
        self._actions_ok: bool | None = None
        self.decode_errors = 0

    async def connect(self) -> None:
        _grpc_mod, grpc_aio = _grpc()
        if self._channel is not None:
            return
        self._channel = grpc_aio.insecure_channel(self.config.target)

    async def close(self) -> None:
        if self._channel is not None:
            await self._channel.close()
            self._channel = None

    async def __aenter__(self) -> AsyncTelemetryClient:
        await self.connect()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    def stop(self) -> None:
        self._stop = True

    def on_snapshot(self, callback: OnSnapshot) -> None:
        self._snapshot_cbs.append(callback)

    def on_event(self, callback: OnEvent) -> None:
        self._event_cbs.append(callback)

    def on_connect(self, callback: OnStatus) -> None:
        self._connect_cbs.append(callback)

    def on_disconnect(self, callback: OnStatus) -> None:
        self._disconnect_cbs.append(callback)

    def on_decode_error(self, callback: OnDecodeError) -> None:
        self._decode_error_cbs.append(callback)

    async def _notify_snapshots(self, frame: TelemetryFrame) -> None:
        for cb in self._snapshot_cbs:
            result = cb(frame)
            if asyncio.iscoroutine(result):
                await result
        if frame.events is not None:
            for event in frame.events.events:
                for cb in self._event_cbs:
                    result = cb(event, frame)
                    if asyncio.iscoroutine(result):
                        await result

    async def stream(
        self, *, reconnect: bool | None = None, count: int | None = None
    ) -> AsyncIterator[TelemetryFrame]:
        """Yield frames from the live stream (async).

        Same reconnect / decode-skip behaviour as
        :meth:`sc_telemetry.client.TelemetryClient.stream`.
        """
        grpc, _grpc_aio = _grpc()
        self._stop = False
        await self.connect()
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
                    result = cb("connecting")
                    if asyncio.iscoroutine(result):
                        await result
                async for blob in call(b"", metadata=self.config.metadata()):
                    if self._stop:
                        return
                    try:
                        frame = decode_stream_response(blob)
                    except TelemetryDecodeError as exc:
                        self.decode_errors += 1
                        log.warning("skipping undecodable telemetry frame (%s)", exc)
                        for cb in self._decode_error_cbs:
                            result = cb(exc, blob)
                            if asyncio.iscoroutine(result):
                                await result
                        continue
                    frame.raw = blob
                    if not saw_frame:
                        saw_frame = True
                        delay = self.config.backoff_initial
                        log.info("receiving telemetry from %s", self.config.target)
                    yield frame
                    await self._notify_snapshots(frame)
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
                result = cb(reason)
                if asyncio.iscoroutine(result):
                    await result
            await asyncio.sleep(delay)
            delay = min(delay * 2, self.config.backoff_max)

    async def run(self, *, reconnect: bool | None = None, count: int | None = None) -> None:
        async for _frame in self.stream(reconnect=reconnect, count=count):
            pass

    @property
    def actions_supported(self) -> bool | None:
        return self._actions_ok

    async def list_actions(self) -> list[TriggerableAction]:
        self._require_actions()
        grpc, _grpc_aio = _grpc()
        await self.connect()
        call = self._channel.unary_unary(  # type: ignore[union-attr]
            METHOD_LIST,
            request_serializer=lambda _msg: b"",
            response_deserializer=decode_list_actions_response,
        )
        try:
            actions = await call(b"", metadata=self.config.metadata())
        except grpc.RpcError as exc:
            if _is_actions_missing(exc):
                self._actions_ok = False
                raise ActionsUnsupported(
                    "this game build has no ListTriggerableActions RPC (4.10 is read-only)"
                ) from exc
            raise TelemetryError(_rpc_reason(exc)) from exc
        self._actions_ok = True
        return list(actions)

    async def trigger(self, action_name: str, hold_ms: int | None = None) -> ActionResult:
        self._require_actions()
        if not action_name:
            raise ValueError("action_name is required")
        grpc, _grpc_aio = _grpc()
        await self.connect()
        call = self._channel.unary_unary(  # type: ignore[union-attr]
            METHOD_TRIGGER,
            request_serializer=lambda _msg: _msg,
            response_deserializer=decode_trigger_response,
        )
        try:
            parsed = await call(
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
                "action RPCs are opt-in; construct AsyncTelemetryClient with enable_actions=True"
            )
        if self._actions_ok is False:
            raise ActionsUnsupported("this game build has no action RPCs (4.10 is read-only)")
