"""Command-line interface: doctor, watch, record, replay, extract-schema, mock-server."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from . import __version__
from .config import DEFAULT_HOST, DEFAULT_PORT, TelemetryConfig
from .mock import mock_stream
from .models import is_absent_altitude, strip_entity_id

__all__ = ["main"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sc-telemetry",
        description="Unofficial client for Star Citizen's local telemetry gRPC service.",
    )
    parser.add_argument("--version", action="version", version=f"sc-telemetry {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--host", default=os.environ.get("SC_TELEMETRY_HOST", DEFAULT_HOST))
    parent.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("SC_TELEMETRY_PORT", str(DEFAULT_PORT))),
    )
    parent.add_argument(
        "--passphrase",
        default=os.environ.get("SC_TELEMETRY_PASSPHRASE"),
        help="5.0+ Bearer passphrase (authorization metadata)",
    )
    parent.add_argument(
        "--sc-dir", default=os.environ.get("SC_DIR"), help="StarCitizen install folder"
    )
    parent.add_argument(
        "--channel", default=os.environ.get("SC_TELEMETRY_CHANNEL"), help="LIVE, PTU, ..."
    )

    p_doctor = sub.add_parser(
        "doctor", parents=[parent], help="check the port, Game.log and how to enable telemetry"
    )
    p_doctor.set_defaults(func=_cmd_doctor)

    p_watch = sub.add_parser(
        "watch", parents=[parent], help="pretty live view of the telemetry stream"
    )
    p_watch.add_argument("--no-reconnect", action="store_true")
    p_watch.add_argument("--once", type=int, metavar="N", help="print N frames and exit")
    p_watch.add_argument("--json", action="store_true", help="print one JSON object per frame")
    p_watch.set_defaults(func=_cmd_watch)

    p_record = sub.add_parser(
        "record", parents=[parent], help="record a live stream to a JSONL file"
    )
    p_record.add_argument("file")
    p_record.add_argument("--no-reconnect", action="store_true")
    p_record.add_argument("--count", type=int, help="stop after N frames")
    p_record.set_defaults(func=_cmd_record)

    p_replay = sub.add_parser("replay", help="replay a recorded JSONL file")
    p_replay.add_argument("file")
    p_replay.add_argument("--speed", type=float, default=1.0)
    p_replay.add_argument("--count", type=int)
    p_replay.add_argument("--json", action="store_true")
    p_replay.add_argument("--loop", action="store_true")
    p_replay.set_defaults(func=_cmd_replay)

    p_extract = sub.add_parser(
        "extract-schema",
        parents=[parent],
        help="extract .proto files from StarCitizen.exe into a local directory",
    )
    p_extract.add_argument("--exe", help="path to StarCitizen.exe")
    p_extract.add_argument("--out", required=True, help="output directory")
    p_extract.set_defaults(func=_cmd_extract)

    p_mock = sub.add_parser("mock-server", help="serve the built-in mock scenario over gRPC")
    p_mock.add_argument("--host", default="127.0.0.1")
    p_mock.add_argument("--port", type=int, default=DEFAULT_PORT)
    p_mock.add_argument("--interval", type=float, default=0.05)
    p_mock.add_argument("--actions", action="store_true", help="advertise 5.0-style action RPCs")
    p_mock.add_argument("--passphrase")
    p_mock.set_defaults(func=_cmd_mock_server)

    p_mock_print = sub.add_parser("mock", help="print the built-in mock scenario (no gRPC)")
    p_mock_print.add_argument("--count", type=int, default=8)
    p_mock_print.add_argument("--json", action="store_true")
    p_mock_print.set_defaults(func=_cmd_mock_print)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0


def _config(args: argparse.Namespace, **extra) -> TelemetryConfig:
    return TelemetryConfig(
        host=getattr(args, "host", DEFAULT_HOST),
        port=int(getattr(args, "port", DEFAULT_PORT)),
        passphrase=getattr(args, "passphrase", None) or None,
        reconnect=not getattr(args, "no_reconnect", False),
        **extra,
    )


def _cmd_doctor(args: argparse.Namespace) -> int:
    from .doctor import run_doctor

    report = run_doctor(host=args.host, port=args.port, sc_dir=args.sc_dir, channel=args.channel)
    sys.stdout.write(report.format())
    return 0 if report.listening else 1


def _cmd_watch(args: argparse.Namespace) -> int:
    from .client import TelemetryClient

    client = TelemetryClient(_config(args))
    count = args.once
    pretty = not args.json and sys.stdout.isatty()
    try:
        n = 0
        t0 = time.monotonic()
        last = t0
        with client:
            for frame in client.stream(count=count):
                n += 1
                now = time.monotonic()
                hz = n / max(now - t0, 1e-6)
                if args.json:
                    import json

                    print(json.dumps(frame.to_dict()), flush=True)
                elif pretty:
                    sys.stdout.write("\033[H\033[J")
                    sys.stdout.write(_format_frame(frame, hz=hz, target=client.config.target))
                    sys.stdout.flush()
                else:
                    sys.stdout.write(
                        _format_frame(frame, hz=hz, target=client.config.target, compact=True)
                    )
                    sys.stdout.flush()
                last = now
                if count is not None and n >= count:
                    break
        _ = last
        return 0
    except ImportError as exc:
        print(exc, file=sys.stderr)
        return 2


def _cmd_record(args: argparse.Namespace) -> int:
    from .client import TelemetryClient
    from .record import RecordingWriter

    client = TelemetryClient(_config(args))
    try:
        with client, RecordingWriter(args.file, source="live") as rec:
            print(f"recording {client.config.target} -> {args.file}", flush=True)
            for frame in client.stream(count=args.count):
                rec.write(frame)
                if rec.frames % 50 == 0:
                    print(f"  {rec.frames} frames", flush=True)
        print(f"wrote {args.file}", flush=True)
        return 0
    except ImportError as exc:
        print(exc, file=sys.stderr)
        return 2


def _cmd_replay(args: argparse.Namespace) -> int:
    from .record import iter_recording, paced_replay, replay_frames

    path = Path(args.file)
    if not path.is_file():
        print(f"not found: {path}", file=sys.stderr)
        return 1
    if args.json or not sys.stdout.isatty():
        import json

        n = 0
        for frame in replay_frames(path, loop=args.loop, count=args.count):
            print(json.dumps(frame.to_dict()), flush=True)
            n += 1
        return 0 if n else 1

    def records():
        while True:
            n_pass = 0
            for rec in iter_recording(path):
                yield rec
                n_pass += 1
            if not args.loop or n_pass == 0:
                return

    n = 0
    t0 = time.monotonic()
    for frame in paced_replay(records(), speed=args.speed):
        n += 1
        hz = n / max(time.monotonic() - t0, 1e-6)
        sys.stdout.write("\033[H\033[J" if sys.stdout.isatty() else "")
        sys.stdout.write(_format_frame(frame, hz=hz, target=str(path)))
        sys.stdout.flush()
        if args.count is not None and n >= args.count:
            break
    return 0 if n else 1


def _cmd_extract(args: argparse.Namespace) -> int:
    from .schema import extract_to, resolve_exe

    exe = resolve_exe(args.exe, args.sc_dir, args.channel)
    if exe is None or not Path(exe).is_file():
        print(
            "StarCitizen.exe not found. Pass --exe or --sc-dir / --channel "
            "(or set SC_TELEMETRY_EXE / SC_DIR).",
            file=sys.stderr,
        )
        return 1
    seen = extract_to(exe, args.out)
    print(f"extracted {len(seen)} file(s) from {exe} -> {args.out}")
    for name in sorted(seen):
        print(f"  {name}")
    print("  telemetry.desc  (FileDescriptorSet for grpcurl -protoset)")
    return 0


def _cmd_mock_server(args: argparse.Namespace) -> int:
    from .grpc_mock import serve_forever

    serve_forever(
        host=args.host,
        port=args.port,
        interval=args.interval,
        enable_actions=args.actions,
        passphrase=args.passphrase,
    )
    return 0


def _cmd_mock_print(args: argparse.Namespace) -> int:
    import json

    for i, frame in enumerate(mock_stream(args.count)):
        if args.json:
            print(json.dumps(frame.to_dict()))
        else:
            sys.stdout.write(_format_frame(frame, hz=None, target=f"mock[{i}]"))
    return 0


def _format_frame(frame, *, hz: float | None, target: str, compact: bool = False) -> str:
    actor = frame.actor
    vitals = actor.vitals if actor else None
    state = actor.state if actor else None
    ship = frame.vehicle.state if frame.vehicle else None
    flight = ship.flight if ship else None
    inst = flight.instruments if flight else None
    health = None
    if vitals and vitals.health:
        health = f"{vitals.health.current:.0f}/{vitals.health.max:.0f}"
    oxy = None
    if vitals and vitals.oxygen and vitals.oxygen.current is not None:
        oxy = f"{vitals.oxygen.current * 100:.0f}%"
    loc = state.locomotion.split("_")[-1] if state and state.locomotion else "—"
    role = state.crew_role.split("_")[-1] if state and state.crew_role else "—"
    ship_name = strip_entity_id(ship.class_name or ship.name) if ship else None
    speed = inst.speed if inst else None
    alt = inst.altitude if inst else None
    alt_s = "—" if is_absent_altitude(alt) else (f"{alt:.0f}m" if alt is not None else "—")
    events = []
    if frame.events:
        events = [e.type.split("_")[-1] if e.type else "?" for e in frame.events.events]
    hz_s = f"{hz:.1f} Hz" if hz is not None else ""
    header = f"sc-telemetry  {target}  {hz_s}".rstrip()
    if compact:
        bits = [header, loc, role]
        if health:
            bits.append(f"hp {health}")
        if ship_name:
            bits.append(ship_name)
        if speed is not None:
            bits.append(f"{speed:.0f} m/s")
        if events:
            bits.append("evt " + ",".join(events))
        return "  ".join(bits) + "\n"
    lines = [
        header,
        "",
        f"  actor   {loc:<8} {role:<8}  health {health or '—'}  O2 {oxy or '—'}  "
        f"HR {vitals.heart_rate if vitals and vitals.heart_rate is not None else '—'}",
    ]
    if ship:
        gear = (
            flight.state.gear.split("_")[-1]
            if flight and flight.state and flight.state.gear
            else "—"
        )
        lights = "ON" if ship.lights_enabled else ("OFF" if ship.lights_enabled is False else "—")
        mode = (
            ship.master_mode.mode.split("_")[-1]
            if ship.master_mode and ship.master_mode.mode
            else "—"
        )
        lines.append(
            f"  ship    {ship_name or '—':<16}  {mode:<8}"
            f"  spd {speed if speed is not None else '—'}  "
            f"alt {alt_s}  gear {gear}  lights {lights}"
        )
    else:
        lines.append("  ship    (not in a vehicle)")
    if frame.weapons:
        cms = ", ".join(
            f"{(c.type or '?').split('_')[-1]} {c.amount}" for c in frame.weapons.countermeasures
        )
        lines.append(f"  weapons preset {frame.weapons.preset_index}  {cms or '—'}")
    if events:
        lines.append("  events  " + ", ".join(events))
    lines.append("")
    return "\n".join(lines)
