#!/usr/bin/env python3
"""5.0 TriggerGameAction demo (opt-in; unsupported on 4.10 LIVE).

Use case: a Stream Deck / macro pad that fires allowlisted actions such as
``v_lights``. This is a **real gameplay input**. Review CIG's terms before
automating. 4.10 has no action RPCs — the client raises
``ActionsUnsupported``.

Requires ``enable_actions=True``. Against ``mock-server --actions`` this
lists sample actions and can trigger ``v_lights``.

    python examples/action_trigger.py --mock-actions
    python examples/action_trigger.py --host 127.0.0.1 --port 2942 --list-only
"""

from __future__ import annotations

import argparse

from sc_telemetry import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    ActionsDisabled,
    ActionsUnsupported,
    MockTelemetryServer,
    TelemetryClient,
    TelemetryConfig,
)


def run_against(cfg: TelemetryConfig, *, list_only: bool, action: str) -> int:
    try:
        with TelemetryClient(cfg) as client:
            names = [a.action_name for a in client.list_actions()]
            print("actions:", ", ".join(n for n in names if n) or "(none)")
            if list_only:
                return 0
            result = client.trigger(action)
            print("trigger", action, result.status, "ok" if result.ok else "fail")
            return 0 if result.ok else 1
    except ActionsDisabled as exc:
        print("disabled:", exc)
        return 2
    except ActionsUnsupported as exc:
        print("unsupported (expected on 4.10 LIVE):", exc)
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--passphrase", default=None)
    parser.add_argument(
        "--mock-actions",
        action="store_true",
        help="start an in-process mock server with 5.0 action RPCs",
    )
    parser.add_argument("--list-only", action="store_true")
    parser.add_argument("--action", default="v_lights")
    parser.add_argument(
        "--enable-actions",
        action="store_true",
        default=True,
        help="opt in to TriggerGameAction (default on for this example)",
    )
    args = parser.parse_args(argv)
    cfg = TelemetryConfig(
        host=args.host,
        port=args.port,
        passphrase=args.passphrase or None,
        enable_actions=bool(args.enable_actions),
        reconnect=False,
    )
    if args.mock_actions:
        with MockTelemetryServer(loop=True, enable_actions=True) as srv:
            cfg.port = srv.bound_port or cfg.port
            cfg.host = "127.0.0.1"
            return run_against(cfg, list_only=args.list_only, action=args.action)
    return run_against(cfg, list_only=args.list_only, action=args.action)


if __name__ == "__main__":
    raise SystemExit(main())
