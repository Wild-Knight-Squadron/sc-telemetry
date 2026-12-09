#!/usr/bin/env python3
"""Detect seat enter/leave and ship changes via events + entity ids.

Use case: know when the player boards, leaves, or swaps ships. Do **not**
trust lagged ``locomotion`` / ``seat_name`` after exit (~5 s on 4.10.3).
Use ``is_seated`` / ``in_vehicle`` and ``GAME_EVENT_TYPE_ACTOR_*_SEAT``.
Ship ``name`` carries a per-session entity id; ``class_name`` does not.

    python examples/seat_and_ship_changes.py --mock --once 16
"""

from __future__ import annotations

from _common import example_parser, iter_frames

from sc_telemetry import (
    GameEventType,
    OccupancyTracker,
    entity_id,
    in_vehicle,
    strip_entity_id,
)


def main(argv: list[str] | None = None) -> int:
    parser = example_parser(__doc__)
    args = parser.parse_args(argv)
    tracker = OccupancyTracker()
    last_vid: int | None = None
    last_class: str | None = None
    n = 0
    for frame in iter_frames(args):
        n += 1
        tracker.update(frame)
        if frame.events:
            for event in frame.events.events:
                if event.type == GameEventType.ACTOR_ENTER_SEAT:
                    print(f"[{n}] ENTER_SEAT")
                elif event.type == GameEventType.ACTOR_LEAVE_SEAT:
                    print(f"[{n}] LEAVE_SEAT")
        if in_vehicle(frame) and frame.vehicle and frame.vehicle.state:
            ship = frame.vehicle.state
            vid = entity_id(ship.name)
            cls = ship.class_name
            if vid != last_vid or cls != last_class:
                print(
                    f"[{n}] ship {strip_entity_id(ship.name) or cls}  "
                    f"class={cls}  vehicle_id={vid}  (per-session id)"
                )
                last_vid, last_class = vid, cls
        elif last_vid is not None or last_class is not None:
            print(f"[{n}] left vehicle  seated={tracker.is_seated}")
            last_vid = last_class = None
    print(f"done frames={n} seated={tracker.is_seated} in_vehicle={tracker.in_vehicle}")
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())
