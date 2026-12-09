"""Shared CLI helpers for cookbook examples.

All examples accept ``--mock`` (in-process frames, no gRPC) or
``--host`` / ``--port`` to talk to the game or ``sc-telemetry mock-server``.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator

from sc_telemetry import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    TelemetryClient,
    TelemetryConfig,
    TelemetryFrame,
    mock_stream,
)


def example_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--once", type=int, default=None, help="stop after N frames")
    parser.add_argument("--no-reconnect", action="store_true")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="use in-process mock_stream() (no gRPC, no game)",
    )
    parser.add_argument("--passphrase", default=None)
    return parser


def iter_frames(args: argparse.Namespace) -> Iterator[TelemetryFrame]:
    """Yield frames from ``mock_stream`` or a live/mock gRPC server."""
    count = args.once if args.once is not None else (16 if args.mock else None)
    if args.mock:
        yield from mock_stream(count=count)
        return
    cfg = TelemetryConfig(
        host=args.host,
        port=args.port,
        reconnect=not args.no_reconnect,
        passphrase=args.passphrase or None,
    )
    with TelemetryClient(cfg) as client:
        yield from client.stream(count=args.once, reconnect=not args.no_reconnect)
