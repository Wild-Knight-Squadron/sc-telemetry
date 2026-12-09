"""Derived occupancy and noisy-signal helpers for live frames.

4.10.3 LIVE (Wine, Gladius): after leaving a seat the vehicle section and
``crew_role`` drop immediately and ``GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT`` is
emitted, but ``locomotion`` stays ``SEATED`` and ``seat_name`` stays set for
about 4.9 s. Do not trust those two fields for "am I in a ship?".
"""

from __future__ import annotations

from typing import Any

from .models import GameEventType, TelemetryFrame, VehicleAnnunciators

__all__ = [
    "HoldDebouncer",
    "OccupancyTracker",
    "in_vehicle",
    "is_seated",
]


def in_vehicle(frame: TelemetryFrame) -> bool:
    """True when this snapshot carries a vehicle section.

    The vehicle block disappears as soon as the player leaves the seat.
    """
    return frame.vehicle is not None


def is_seated(frame: TelemetryFrame) -> bool:
    """Reliable seated flag for a single snapshot.

    Uses vehicle presence and seat events. Ignores lagged ``locomotion`` /
    ``seat_name`` (they stay seated for ~5 s after exit on 4.10.3).
    """
    if frame.vehicle is not None:
        return True
    if frame.events is None:
        return False
    types = [event.type for event in frame.events.events]
    if GameEventType.ACTOR_LEAVE_SEAT in types:
        return False
    return GameEventType.ACTOR_ENTER_SEAT in types


class OccupancyTracker:
    """Running seated / in-vehicle flags across a stream of frames."""

    def __init__(self) -> None:
        self.in_vehicle = False
        self.is_seated = False

    def update(self, frame: TelemetryFrame) -> OccupancyTracker:
        leave = enter = False
        if frame.events is not None:
            for event in frame.events.events:
                if event.type == GameEventType.ACTOR_LEAVE_SEAT:
                    leave = True
                elif event.type == GameEventType.ACTOR_ENTER_SEAT:
                    enter = True
        if frame.vehicle is not None:
            self.in_vehicle = True
            self.is_seated = True
        else:
            self.in_vehicle = False
            if leave or not enter:
                self.is_seated = False
            else:
                self.is_seated = True
        if leave:
            self.in_vehicle = False
            self.is_seated = False
        if enter and frame.vehicle is not None:
            self.in_vehicle = True
            self.is_seated = True
        return self


class HoldDebouncer:
    """Hold a noisy value until the new reading lasts ``hold`` seconds.

    Annunciators such as ``prox`` have been seen to flicker dozens of times
    during a short flight; feed each field through :meth:`update` (or
    :meth:`update_annunciators`) before drawing it.
    """

    def __init__(self, hold: float = 0.2, *, min_interval: float = 0.0) -> None:
        if hold < 0:
            raise ValueError("hold must be >= 0")
        if min_interval < 0:
            raise ValueError("min_interval must be >= 0")
        self.hold = hold
        self.min_interval = min_interval
        self._stable: dict[str, Any] = {}
        self._pending: dict[str, tuple[Any, float]] = {}
        self._last_change: dict[str, float] = {}

    def update(self, key: str, value: Any, t: float | None = None) -> Any:
        import time

        now = time.monotonic() if t is None else t
        if key not in self._stable:
            self._stable[key] = value
            self._last_change[key] = now
            return value
        if value == self._stable[key]:
            self._pending.pop(key, None)
            return value
        pending = self._pending.get(key)
        if pending is None or pending[0] != value:
            self._pending[key] = (value, now)
            return self._stable[key]
        if now - pending[1] < self.hold:
            return self._stable[key]
        last = self._last_change.get(key, now)
        if self.min_interval and now - last < self.min_interval:
            return self._stable[key]
        self._stable[key] = value
        self._pending.pop(key, None)
        self._last_change[key] = now
        return value

    def update_many(self, values: dict[str, Any], t: float | None = None) -> dict[str, Any]:
        return {key: self.update(key, val, t) for key, val in values.items()}

    def update_annunciators(
        self, ann: VehicleAnnunciators | None, t: float | None = None
    ) -> dict[str, Any]:
        if ann is None:
            return {}
        keys = ("pwr", "wpn", "thr", "shld", "cool", "qdrv", "radr", "prox", "hit", "misl")
        return self.update_many({k: getattr(ann, k) for k in keys}, t)
