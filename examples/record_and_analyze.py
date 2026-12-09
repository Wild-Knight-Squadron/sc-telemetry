#!/usr/bin/env python3
"""Record frames to JSONL (optionally gzipped) and summarize on replay.

Use case: capture a session, then compute min health, time in a vehicle,
and event counts without the game. Uses ``--redact`` so ``uec_balance`` is
not written. ``--raw`` stores protobuf bytes for later re-decode.

    python examples/record_and_analyze.py --mock --once 8 --out /tmp/sc.jsonl.gz
"""

from __future__ import annotations

from pathlib import Path

from _common import example_parser, iter_frames

from sc_telemetry import (
    GameEventType,
    RecordingWriter,
    in_vehicle,
    iter_recording,
    redact_frame,
)
from sc_telemetry.wire import encode_stream_response


def analyze(path: Path) -> None:
    n = 0
    in_ship = 0
    hp_min: float | None = None
    events: dict[str, int] = {}
    for _t, frame in iter_recording(path):
        n += 1
        if in_vehicle(frame):
            in_ship += 1
        vitals = frame.actor.vitals if frame.actor else None
        hp = vitals.health.current if vitals and vitals.health else None
        if hp is not None:
            hp_min = hp if hp_min is None else min(hp_min, hp)
        if frame.events:
            for event in frame.events.events:
                key = event.type or "?"
                events[key] = events.get(key, 0) + 1
    print(f"frames={n} in_vehicle={in_ship} min_hp={hp_min}")
    for name, count in sorted(events.items()):
        print(f"  event {name}: {count}")
    if GameEventType.ACTOR_ENTER_SEAT in events:
        print("saw ENTER_SEAT")
    if GameEventType.ACTOR_LEAVE_SEAT in events:
        print("saw LEAVE_SEAT")


def main(argv: list[str] | None = None) -> int:
    parser = example_parser(__doc__)
    parser.add_argument("--out", default="session.jsonl.gz")
    parser.add_argument("--raw", action="store_true")
    args = parser.parse_args(argv)
    path = Path(args.out)
    with RecordingWriter(path, source="example", raw=args.raw, redact=True) as rec:
        for frame in iter_frames(args):
            raw = frame.raw or encode_stream_response(frame)
            rec.write(redact_frame(frame), raw=raw)
    print(f"wrote {path}")
    analyze(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
