#!/usr/bin/env python3
"""Touch-MFD page skeleton (power + weapons).

Use case: a starting point for a Thrustmaster Cougar (or similar) touch
MFD. This script stays **headless** so CI can run it: it prints an ASCII
page per frame. Swap the ``render()`` body for tkinter or pygame when you
have a display — do not block on a window in tests.

    python examples/mfd_page.py --mock --once 4 --headless
"""

from __future__ import annotations

from _common import example_parser, iter_frames

from sc_telemetry import in_vehicle, short_enum_label, strip_entity_id


def render(frame) -> str:
    lines = ["── MFD  power / weapons ──"]
    if not in_vehicle(frame) or frame.vehicle is None or frame.vehicle.state is None:
        lines.append("not in a vehicle")
        return "\n".join(lines)
    ship = frame.vehicle.state
    lines.append(strip_entity_id(ship.class_name or ship.name) or "ship")
    power = ship.power
    if power:
        for name in (
            "powerplants",
            "engines",
            "weapons",
            "shield_generators",
            "coolers",
        ):
            flag = getattr(power, name)
            mark = "█" if flag else "·"
            lines.append(f"  {mark} {name}")
    weapons = frame.weapons
    if weapons and weapons.weapons:
        for wpn in weapons.weapons:
            ready = "RDY" if wpn.ready_to_fire else "---"
            powered = "PWR" if wpn.is_powered else "off"
            lines.append(f"  {powered} {ready} {strip_entity_id(wpn.name)}")
        if weapons.preset_index is not None:
            lines.append(f"  preset {weapons.preset_index}")
    anns = ship.annunciators
    if anns:
        lines.append(f"  prox {short_enum_label(anns.prox)}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = example_parser(__doc__)
    parser.add_argument(
        "--headless",
        action="store_true",
        help="print ASCII pages (required for CI; default for this skeleton)",
    )
    args = parser.parse_args(argv)
    # tkinter/pygame would open a window here when not headless; we always
    # print so the example stays runnable without extra deps or a DISPLAY.
    _ = args.headless
    n = 0
    for frame in iter_frames(args):
        print(render(frame))
        print()
        n += 1
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())
