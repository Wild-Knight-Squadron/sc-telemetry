"""Record a live stream to JSONL and replay it without the game."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

from .models import TelemetryFrame

__all__ = [
    "RECORDING_TYPE",
    "RECORDING_VERSION",
    "RecordingWriter",
    "iter_recording",
    "paced_replay",
    "read_header",
    "replay_frames",
]

RECORDING_TYPE = "sc-telemetry-recording"
RECORDING_VERSION = 1


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class RecordingWriter:
    """Append frames to a JSONL recording (one object per line)."""

    def __init__(self, path: str | Path, *, source: str = "live") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fp: TextIO = self.path.open("w", encoding="utf-8", newline="\n")
        header = {
            "_type": RECORDING_TYPE,
            "version": RECORDING_VERSION,
            "source": source,
            "created": _now(),
        }
        self._fp.write(json.dumps(header) + "\n")
        self._fp.flush()
        self._t0: float | None = None
        self.frames = 0

    def write(self, frame: TelemetryFrame, *, t: float | None = None) -> None:
        import time

        now = time.monotonic()
        if self._t0 is None:
            self._t0 = now
        rel = t if t is not None else now - self._t0
        record = {"t": rel, "frame": frame.to_dict()}
        self._fp.write(json.dumps(record) + "\n")
        self._fp.flush()
        self.frames += 1

    def close(self) -> None:
        if self._fp is not None:
            self._fp.close()
            self._fp = None  # type: ignore[assignment]

    def __enter__(self) -> RecordingWriter:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def read_header(path: str | Path) -> dict[str, Any] | None:
    with Path(path).open(encoding="utf-8") as fp:
        first = fp.readline()
    if not first:
        return None
    try:
        obj = json.loads(first)
    except json.JSONDecodeError:
        return None
    if isinstance(obj, dict) and obj.get("_type") == RECORDING_TYPE:
        return obj
    return None


def iter_recording(path: str | Path) -> Iterator[tuple[float, TelemetryFrame]]:
    """Yield ``(relative_time, frame)`` from a recording.

    A missing header is tolerated so older one-frame-per-line files still replay.
    Lines that are not frame records are skipped.
    """
    with Path(path).open(encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            if obj.get("_type") == RECORDING_TYPE:
                continue
            frame_data = obj.get("frame", obj)
            if not isinstance(frame_data, dict) or frame_data.get("_type"):
                continue
            t = obj.get("t", 0.0)
            try:
                t_f = float(t)
            except (TypeError, ValueError):
                t_f = 0.0
            yield t_f, TelemetryFrame.from_dict(frame_data)


def replay_frames(
    path: str | Path,
    *,
    loop: bool = False,
    count: int | None = None,
) -> Iterator[TelemetryFrame]:
    """Yield frames from ``path``, optionally looping until ``count`` frames."""
    yielded = 0
    while True:
        n_this_pass = 0
        for _t, frame in iter_recording(path):
            yield frame
            yielded += 1
            n_this_pass += 1
            if count is not None and yielded >= count:
                return
        if not loop or n_this_pass == 0:
            return


def paced_replay(
    records: Iterable[tuple[float, TelemetryFrame]],
    *,
    speed: float = 1.0,
    sleep=None,
) -> Iterator[TelemetryFrame]:
    """Yield frames, sleeping to roughly match recorded pacing."""
    import time as time_mod

    if sleep is None:
        sleep = time_mod.sleep
    if speed <= 0:
        raise ValueError("speed must be > 0")
    last_t: float | None = None
    for t, frame in records:
        if last_t is not None:
            gap = (t - last_t) / speed
            if gap > 0:
                sleep(gap)
        last_t = t
        yield frame
