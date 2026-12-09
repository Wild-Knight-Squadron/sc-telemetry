#!/usr/bin/env python3
"""Alert when health or oxygen drops below a threshold.

Use case: a local warning beeper / overlay. Oxygen is 0–1 on the wire;
this script compares ``oxygen_percent`` (0–100) and health (0–100).

    python examples/low_vitals_alert.py --mock --once 8 --health-min 50 --oxygen-min 80
"""

from __future__ import annotations

from _common import example_parser, iter_frames


def main(argv: list[str] | None = None) -> int:
    parser = example_parser(__doc__)
    parser.add_argument("--health-min", type=float, default=25.0)
    parser.add_argument("--oxygen-min", type=float, default=20.0)
    args = parser.parse_args(argv)
    alerts = 0
    for frame in iter_frames(args):
        vitals = frame.actor.vitals if frame.actor else None
        if vitals is None:
            continue
        hp = vitals.health.current if vitals.health else None
        o2 = vitals.oxygen_percent
        bits = []
        if hp is not None and hp < args.health_min:
            bits.append(f"LOW HEALTH {hp:.0f}")
        if o2 is not None and o2 < args.oxygen_min:
            bits.append(f"LOW O2 {o2:.0f}%")
        if bits:
            print("ALERT:", "; ".join(bits))
            alerts += 1
        else:
            print("ok", f"hp={hp}", f"o2={o2}")
    print(f"{alerts} alert(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
