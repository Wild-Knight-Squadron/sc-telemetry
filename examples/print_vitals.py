#!/usr/bin/env python3
"""Print player vitals from each telemetry frame.

Use case: a terminal HUD or a first check that the stream is alive.
Units: health/hunger/thirst 0–100, oxygen 0–1 (shown as percent).

    python examples/print_vitals.py --mock --once 4
    python examples/print_vitals.py --host 127.0.0.1 --port 2942 --once 10
"""

from __future__ import annotations

from _common import example_parser, iter_frames


def main(argv: list[str] | None = None) -> int:
    parser = example_parser(__doc__)
    args = parser.parse_args(argv)
    n = 0
    for frame in iter_frames(args):
        actor = frame.actor
        vitals = actor.vitals if actor else None
        if vitals is None:
            print("frame: no vitals")
            n += 1
            continue
        hp = vitals.health.current if vitals.health else None
        o2 = vitals.oxygen_percent
        print(
            f"hp={hp}  o2={o2:.0f}%" if o2 is not None else f"hp={hp}  o2=—",
            f"hunger={vitals.hunger.current if vitals.hunger else '—'}",
            f"hr={vitals.heart_rate}",
        )
        n += 1
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())
