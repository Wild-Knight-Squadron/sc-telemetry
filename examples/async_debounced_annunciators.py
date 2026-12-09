#!/usr/bin/env python3
"""Async consumer that debounces vehicle annunciators (prox flicker).

Use case: an overlay that should not redraw 77 times when ``prox``
chatters. ``HoldDebouncer`` holds a new value until it lasts ``--hold``
seconds. With ``--mock``, hold is 0 so the script exits promptly in CI.

    python examples/async_debounced_annunciators.py --mock --once 8
"""

from __future__ import annotations

import argparse
import asyncio

from sc_telemetry import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    AsyncTelemetryClient,
    HoldDebouncer,
    TelemetryConfig,
    mock_stream,
    short_enum_label,
)


async def run_mock(count: int, hold: float) -> int:
    deb = HoldDebouncer(hold=hold)
    n = 0
    for i, frame in enumerate(mock_stream(count=count)):
        ship = frame.vehicle.state if frame.vehicle else None
        anns = ship.annunciators if ship else None
        stable = deb.update_annunciators(anns, t=float(i))
        prox = short_enum_label(stable.get("prox")) if stable else "—"
        print(f"t={i} prox={prox}")
        n += 1
    return 0 if n else 1


async def run_live(args: argparse.Namespace) -> int:
    cfg = TelemetryConfig(
        host=args.host,
        port=args.port,
        reconnect=not args.no_reconnect,
        passphrase=args.passphrase or None,
    )
    deb = HoldDebouncer(hold=args.hold)
    n = 0
    async with AsyncTelemetryClient(cfg) as client:
        async for frame in client.stream(count=args.once, reconnect=not args.no_reconnect):
            ship = frame.vehicle.state if frame.vehicle else None
            anns = ship.annunciators if ship else None
            stable = deb.update_annunciators(anns)
            prox = short_enum_label(stable.get("prox")) if stable else "—"
            print(f"prox={prox}")
            n += 1
    return 0 if n else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--once", type=int, default=None)
    parser.add_argument("--no-reconnect", action="store_true")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--passphrase", default=None)
    parser.add_argument("--hold", type=float, default=0.2)
    args = parser.parse_args(argv)
    if args.mock:
        hold = 0.0
        count = args.once or 8
        return asyncio.run(run_mock(count, hold))
    return asyncio.run(run_live(args))


if __name__ == "__main__":
    raise SystemExit(main())
