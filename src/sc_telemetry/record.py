"""Record a live stream to JSONL (optionally gzipped) and replay it.

Format version 2 adds optional base64 ``raw`` protobuf bytes per frame so a
capture can be re-decoded after codec fixes. Version 1 files still replay.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

from .models import ActorFrame, ActorState, TelemetryFrame

__all__ = [
    "RECORDING_TYPE",
    "RECORDING_VERSION",
    "REDACT_FIELDS",
    "RecordingWriter",
    "iter_recording",
    "paced_replay",
    "read_header",
    "redact_frame",
    "replay_frames",
]

RECORDING_TYPE = "sc-telemetry-recording"
RECORDING_VERSION = 2

#: Account-identifying fields stripped by ``--redact`` / :func:`redact_frame`.
REDACT_FIELDS = ("uec_balance",)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _is_gzip_path(path: Path) -> bool:
    name = path.name.lower()
    return name.endswith(".gz") or name.endswith(".jsonl.gz")


def open_recording(path: str | Path, mode: str = "rt") -> TextIO:
    """Open a recording path, using gzip when the name ends with ``.gz``."""
    path = Path(path)
    if _is_gzip_path(path):
        import gzip

        return gzip.open(path, mode, encoding="utf-8", newline="\n")  # type: ignore[return-value]
    return path.open(mode, encoding="utf-8", newline="\n")


def redact_frame(frame: TelemetryFrame) -> TelemetryFrame:
    """Return a copy with account-identifying fields cleared.

    Currently strips :attr:`~sc_telemetry.models.ActorState.uec_balance`
    (the only account-identifying scalar in the 4.10.3 stream). Entity ids on
    vehicle / seat / weapon names are per-session and are left intact.
    """
    data = frame.to_dict(drop_none=False)
    actor = data.get("actor")
    if isinstance(actor, dict):
        state = actor.get("state")
        if isinstance(state, dict):
            state.pop("uec_balance", None)
            state["uec_balance"] = None
    copy = TelemetryFrame.from_dict(data)
    copy.raw = frame.raw
    if copy.actor is None:
        copy.actor = ActorFrame(state=ActorState(uec_balance=None))
    elif copy.actor.state is None:
        copy.actor.state = ActorState(uec_balance=None)
    else:
        copy.actor.state.uec_balance = None
    return copy


class RecordingWriter:
    """Append frames to a JSONL recording (one object per line).

    Pass a ``.jsonl.gz`` path to write gzip. ``raw=True`` stores base64
    protobuf bytes next to the decoded frame (format version 2).
    ``redact=True`` strips :data:`REDACT_FIELDS` before writing.
    ``flush_interval`` batches flushes (``0`` flushes every frame).
    """

    def __init__(
        self,
        path: str | Path,
        *,
        source: str = "live",
        raw: bool = False,
        redact: bool = False,
        flush_interval: float = 0.0,
    ) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.raw = raw
        self.redact = redact
        self.flush_interval = flush_interval
        self._fp: TextIO = open_recording(self.path, "wt")
        header = {
            "_type": RECORDING_TYPE,
            "version": RECORDING_VERSION,
            "source": source,
            "created": _now(),
            "raw": bool(raw),
            "redact": bool(redact),
            "gzip": _is_gzip_path(self.path),
        }
        self._fp.write(json.dumps(header) + "\n")
        if flush_interval <= 0:
            self._fp.flush()
        self._t0: float | None = None
        self._last_flush: float | None = None
        self.frames = 0

    def write(
        self,
        frame: TelemetryFrame,
        *,
        t: float | None = None,
        raw: bytes | None = None,
    ) -> None:
        import time

        now = time.monotonic()
        if self._t0 is None:
            self._t0 = now
            self._last_flush = now
        rel = t if t is not None else now - self._t0
        out = redact_frame(frame) if self.redact else frame
        record: dict[str, Any] = {"t": rel, "frame": out.to_dict()}
        blob = raw if raw is not None else frame.raw
        if self.raw and blob:
            record["raw"] = base64.b64encode(blob).decode("ascii")
        self._fp.write(json.dumps(record) + "\n")
        self.frames += 1
        if self.flush_interval <= 0 or now - (self._last_flush or now) >= self.flush_interval:
            self._fp.flush()
            self._last_flush = now

    def close(self) -> None:
        if self._fp is not None:
            try:
                self._fp.flush()
            except Exception:
                pass
            self._fp.close()
            self._fp = None  # type: ignore[assignment]

    def __enter__(self) -> RecordingWriter:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def read_header(path: str | Path) -> dict[str, Any] | None:
    with open_recording(path, "rt") as fp:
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


def iter_recording(
    path: str | Path, *, prefer_raw: bool = False
) -> Iterator[tuple[float, TelemetryFrame]]:
    """Yield ``(relative_time, frame)`` from a recording.

    A missing header is tolerated so older one-frame-per-line files still replay.
    Version 1 files (no ``raw``) keep working. When ``prefer_raw`` is true and
    a frame has base64 protobuf bytes, the frame is re-decoded from those bytes.
    """
    with open_recording(path, "rt") as fp:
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
            frame: TelemetryFrame | None = None
            raw_b64 = obj.get("raw")
            blob: bytes | None = None
            if isinstance(raw_b64, str):
                try:
                    blob = base64.b64decode(raw_b64)
                except Exception:
                    blob = None
            if prefer_raw and blob:
                from .wire import decode_stream_response

                try:
                    frame = decode_stream_response(blob)
                except Exception:
                    frame = None
            if frame is None:
                frame_data = obj.get("frame", obj)
                if not isinstance(frame_data, dict) or frame_data.get("_type"):
                    continue
                frame = TelemetryFrame.from_dict(frame_data)
            if blob is not None:
                frame.raw = blob
            t = obj.get("t", 0.0)
            try:
                t_f = float(t)
            except (TypeError, ValueError):
                t_f = 0.0
            yield t_f, frame


def replay_frames(
    path: str | Path,
    *,
    loop: bool = False,
    count: int | None = None,
    prefer_raw: bool = False,
) -> Iterator[TelemetryFrame]:
    """Yield frames from ``path``, optionally looping until ``count`` frames."""
    yielded = 0
    while True:
        n_this_pass = 0
        for _t, frame in iter_recording(path, prefer_raw=prefer_raw):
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
