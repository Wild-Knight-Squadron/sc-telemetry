"""In-process mock GameTelemetryService for tests and ``sc-telemetry mock-server``."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterable, Iterator

from .config import METHOD_LIST, METHOD_STREAM, METHOD_TRIGGER
from .mock import mock_stream
from .models import TelemetryFrame, TriggerableAction, TriggerGameActionStatus
from .wire import (
    decode_trigger_request,
    encode_list_actions_response,
    encode_stream_response,
    encode_trigger_response,
)

__all__ = ["MockTelemetryServer", "SAMPLE_ACTIONS"]

SAMPLE_ACTIONS = [
    TriggerableAction("v_lights", "lights", False),
    TriggerableAction("v_deploy_landing_system", "landing", False),
    TriggerableAction("v_invoke_ping", "radar", True),
]


def _grpc():
    try:
        import grpc
    except ImportError as exc:
        raise ImportError(
            'Mock gRPC server requires the grpc extra: pip install "sc-telemetry[grpc]"'
        ) from exc
    return grpc


class MockTelemetryServer:
    """Plaintext gRPC server that speaks the game's method paths.

    Serves :func:`~sc_telemetry.mock.mock_stream` frames (or a custom iterator)
    and, when ``enable_actions`` is true, the 5.0 action RPCs.
    """

    def __init__(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 0,
        interval: float = 0.0,
        enable_actions: bool = False,
        passphrase: str | None = None,
        frames: Callable[[], Iterable[TelemetryFrame]] | None = None,
        loop: bool = True,
        junk: bytes | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.interval = interval
        self.enable_actions = enable_actions
        self.passphrase = passphrase
        self._frames_factory = frames or (lambda: mock_stream(count=None if loop else 8))
        self.loop = loop
        self.junk = junk
        self._server = None
        self.bound_port: int | None = None
        self.triggers: list[tuple[str, int | None]] = []

    def start(self) -> int:
        from concurrent.futures import ThreadPoolExecutor

        grpc = _grpc()
        self._pool = ThreadPoolExecutor(max_workers=4)
        self._server = grpc.server(self._pool)
        handler = _make_handler(grpc, self)
        self._server.add_generic_rpc_handlers((handler,))
        self.bound_port = self._server.add_insecure_port(f"{self.host}:{self.port}")
        self._server.start()
        return self.bound_port

    def stop(self, grace: float = 0.5) -> None:
        if self._server is not None:
            self._server.stop(grace)
            self._server = None
        pool = getattr(self, "_pool", None)
        if pool is not None:
            pool.shutdown(wait=False)
            self._pool = None

    def __enter__(self) -> MockTelemetryServer:
        self.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()

    @property
    def target(self) -> str:
        port = self.bound_port if self.bound_port is not None else self.port
        return f"{self.host}:{port}"

    def iter_encoded_frames(self) -> Iterator[bytes]:
        while True:
            n = 0
            for frame in self._frames_factory():
                if self.interval:
                    time.sleep(self.interval)
                yield encode_stream_response(frame)
                n += 1
                if n == 1 and self.junk:
                    yield self.junk
            if not self.loop or n == 0:
                return


def _make_handler(grpc, server: MockTelemetryServer):  # noqa: ANN001
    impl = _RpcImpl(server)

    class Handler(grpc.GenericRpcHandler):
        def service(self, handler_call_details):  # noqa: ANN001
            return impl.service(handler_call_details)

    return Handler()


class _RpcImpl:
    def __init__(self, server: MockTelemetryServer) -> None:
        self.server = server

    def service(self, handler_call_details):  # noqa: ANN001
        grpc = _grpc()
        method = handler_call_details.method
        if method == METHOD_STREAM or method.endswith("/TelemetryStream"):
            return grpc.unary_stream_rpc_method_handler(
                self._stream,
                request_deserializer=lambda b: b,
                response_serializer=lambda b: b,
            )
        if method == METHOD_LIST or method.endswith("/ListTriggerableActions"):
            return grpc.unary_unary_rpc_method_handler(
                self._list,
                request_deserializer=lambda b: b,
                response_serializer=lambda b: b,
            )
        if method == METHOD_TRIGGER or method.endswith("/TriggerGameAction"):
            return grpc.unary_unary_rpc_method_handler(
                self._trigger,
                request_deserializer=lambda b: b,
                response_serializer=lambda b: b,
            )
        return None

    def _check_auth(self, context) -> bool:  # noqa: ANN001
        grpc = _grpc()
        if not self.server.passphrase:
            return True
        md = {k: v for k, v in (context.invocation_metadata() or [])}
        auth = md.get("authorization", "")
        if auth != f"Bearer {self.server.passphrase}":
            context.abort(grpc.StatusCode.UNAUTHENTICATED, "passphrase required")
            return False
        return True

    def _stream(self, _request, context):  # noqa: ANN001
        if not self._check_auth(context):
            return
        yield from self.server.iter_encoded_frames()

    def _list(self, _request, context):  # noqa: ANN001
        grpc = _grpc()
        if not self._check_auth(context):
            return b""
        if not self.server.enable_actions:
            context.abort(grpc.StatusCode.UNIMPLEMENTED, "actions not available")
            return b""
        return encode_list_actions_response(SAMPLE_ACTIONS)

    def _trigger(self, request, context):  # noqa: ANN001
        grpc = _grpc()
        if not self._check_auth(context):
            return b""
        if not self.server.enable_actions:
            context.abort(grpc.StatusCode.UNIMPLEMENTED, "actions not available")
            return b""
        name, hold_ms = decode_trigger_request(request)
        self.server.triggers.append((name, hold_ms))
        known = {a.action_name for a in SAMPLE_ACTIONS}
        if name not in known:
            return encode_trigger_response(TriggerGameActionStatus.UNKNOWN_ACTION, "unknown")
        return encode_trigger_response(TriggerGameActionStatus.OK, "")


def serve_forever(
    *,
    host: str = "127.0.0.1",
    port: int = 2942,
    interval: float = 0.05,
    enable_actions: bool = False,
    passphrase: str | None = None,
) -> None:
    server = MockTelemetryServer(
        host=host,
        port=port,
        interval=interval,
        enable_actions=enable_actions,
        passphrase=passphrase,
    )
    bound = server.start()
    print(f"mock GameTelemetryService on {host}:{bound} (Ctrl+C to stop)", flush=True)
    stop = threading.Event()
    try:
        stop.wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
