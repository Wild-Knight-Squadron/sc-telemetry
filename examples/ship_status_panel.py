#!/usr/bin/env python3
"""Print a compact ship status panel (power, annunciators, gear, fuel).

Use case: a text MFD column. Uses ``is_seated`` / ``in_vehicle`` instead of
lagged locomotion, ``reported_altitude`` instead of FLT_MAX ``altitude``,
and ``heading_normalized`` so north is 0 not 360.

    python examples/ship_status_panel.py --mock --once 8
"""

from __future__ import annotations

from _common import example_parser, iter_frames

from sc_telemetry import HoldDebouncer, in_vehicle, is_seated, short_enum_label, strip_entity_id


def _onoff(value: bool | None) -> str:
    if value is True:
        return "ON"
    if value is False:
        return "off"
    return "—"


def main(argv: list[str] | None = None) -> int:
    parser = example_parser(__doc__)
    args = parser.parse_args(argv)
    deb = HoldDebouncer(hold=0.0)  # hold=0 still rate-limits identical redraws via --once
    n = 0
    for frame in iter_frames(args):
        n += 1
        if not in_vehicle(frame):
            print(f"[{n}] on foot  seated={is_seated(frame)}")
            continue
        ship = frame.vehicle.state if frame.vehicle else None
        if ship is None:
            continue
        flight = ship.flight
        inst = flight.instruments if flight else None
        power = ship.power
        gear = short_enum_label(flight.state.gear) if flight and flight.state else "—"
        name = strip_entity_id(ship.class_name or ship.name) or "—"
        alt = inst.reported_altitude if inst else None
        hdg = inst.heading_normalized if inst else None
        h2 = inst.hydrogen_fuel_percent if inst else None
        anns = deb.update_annunciators(ship.annunciators)
        prox = short_enum_label(anns.get("prox")) if anns else "—"
        print(
            f"[{n}] {name}  gear={gear}  eng={_onoff(power.engines if power else None)}  "
            f"spd={inst.speed if inst else '—'}  alt={alt}  hdg={hdg}  "
            f"H2={h2}  prox={prox}  seated={is_seated(frame)}"
        )
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())
