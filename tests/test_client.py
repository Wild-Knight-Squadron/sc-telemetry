import pytest

from sc_telemetry import (
    ActionsDisabled,
    ActionsUnsupported,
    AsyncTelemetryClient,
    TelemetryClient,
    TelemetryConfig,
    mock_stream,
    sample_frame,
)
from sc_telemetry.models import TriggerGameActionStatus

grpc = pytest.importorskip("grpc")

from sc_telemetry.grpc_mock import MockTelemetryServer  # noqa: E402


@pytest.fixture
def server():
    srv = MockTelemetryServer(interval=0.0, loop=True, enable_actions=False)
    srv.start()
    yield srv
    srv.stop()


@pytest.fixture
def action_server():
    srv = MockTelemetryServer(interval=0.0, loop=True, enable_actions=True)
    srv.start()
    yield srv
    srv.stop()


def test_sync_stream_decodes_mock_frames(server):
    cfg = TelemetryConfig(host="127.0.0.1", port=server.bound_port, reconnect=False)
    with TelemetryClient(cfg) as client:
        frames = list(client.stream(count=4, reconnect=False))
    assert len(frames) == 4
    assert frames[0].actor is not None
    assert frames[0].actor.vitals is not None
    assert frames[0].actor.vitals.health is not None
    assert frames[0].actor.vitals.health.current == sample_frame(0).actor.vitals.health.current
    assert frames[2].vehicle is not None
    assert frames[0].raw


def test_callbacks_fire(server):
    seen = []
    events = []
    cfg = TelemetryConfig(host="127.0.0.1", port=server.bound_port, reconnect=False)
    client = TelemetryClient(cfg)
    client.on_snapshot(seen.append)
    client.on_event(lambda ev, frame: events.append(ev.type))
    with client:
        client.run(count=3, reconnect=False)
    assert len(seen) == 3
    assert "GAME_EVENT_TYPE_ACTOR_SPAWN" in events


def test_reconnect_backoff(server):
    delays: list[float] = []
    cfg = TelemetryConfig(
        host="127.0.0.1",
        port=server.bound_port,
        reconnect=True,
        backoff_initial=0.05,
        backoff_max=0.2,
    )
    client = TelemetryClient(cfg, sleep=delays.append)
    # finite frame factory so the stream ends, then reconnects
    server.loop = False
    server._frames_factory = lambda: mock_stream(count=2)
    n = 0
    with client:
        for _frame in client.stream(count=4, reconnect=True):
            n += 1
    assert n == 4
    assert delays  # slept between stream-end and reconnect


def test_actions_disabled_by_default(action_server):
    cfg = TelemetryConfig(host="127.0.0.1", port=action_server.bound_port, enable_actions=False)
    with TelemetryClient(cfg) as client:
        with pytest.raises(ActionsDisabled):
            client.list_actions()


def test_actions_unsupported_on_410_mock(server):
    cfg = TelemetryConfig(host="127.0.0.1", port=server.bound_port, enable_actions=True)
    with TelemetryClient(cfg) as client:
        with pytest.raises(ActionsUnsupported):
            client.list_actions()
        assert client.actions_supported is False


def test_actions_opt_in(action_server):
    cfg = TelemetryConfig(host="127.0.0.1", port=action_server.bound_port, enable_actions=True)
    with TelemetryClient(cfg) as client:
        actions = client.list_actions()
        names = [a.action_name for a in actions]
        assert "v_lights" in names
        result = client.trigger("v_lights")
        assert result.ok
        assert result.status == TriggerGameActionStatus.OK
        unknown = client.trigger("not_a_real_action")
        assert unknown.status == TriggerGameActionStatus.UNKNOWN_ACTION
    assert action_server.triggers[0] == ("v_lights", None)


def test_passphrase_rejected_without_header():
    srv = MockTelemetryServer(enable_actions=True, passphrase="s3cret", loop=True)
    srv.start()
    try:
        cfg = TelemetryConfig(host="127.0.0.1", port=srv.bound_port, reconnect=False)
        with TelemetryClient(cfg) as client:
            with pytest.raises(grpc.RpcError):
                list(client.stream(count=1, reconnect=False))
        cfg.passphrase = "s3cret"
        with TelemetryClient(cfg) as client:
            frames = list(client.stream(count=1, reconnect=False))
        assert frames
    finally:
        srv.stop()


def test_decode_error_skips_without_reconnect():
    srv = MockTelemetryServer(interval=0.0, loop=True, junk=b"\xff\xff")
    srv.start()
    seen = []
    try:
        cfg = TelemetryConfig(host="127.0.0.1", port=srv.bound_port, reconnect=False)
        with TelemetryClient(cfg) as client:
            client.on_decode_error(lambda exc, blob: seen.append(blob))
            frames = list(client.stream(count=3, reconnect=False))
        assert len(frames) == 3
        assert client.decode_errors >= 1
        assert seen
    finally:
        srv.stop()


def test_async_client(action_server):
    import asyncio

    pytest.importorskip("grpc.aio")
    cfg = TelemetryConfig(
        host="127.0.0.1", port=action_server.bound_port, enable_actions=True, reconnect=False
    )

    async def _run():
        async with AsyncTelemetryClient(cfg) as client:
            frames = []
            async for frame in client.stream(count=2, reconnect=False):
                frames.append(frame)
            assert len(frames) == 2
            actions = await client.list_actions()
            assert actions
            result = await client.trigger("v_invoke_ping", hold_ms=100)
            assert result.ok

    asyncio.run(_run())
