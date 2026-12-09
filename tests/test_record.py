import json
from pathlib import Path

from sc_telemetry.mock import mock_stream, sample_frame
from sc_telemetry.models import TelemetryFrame
from sc_telemetry.record import (
    RECORDING_TYPE,
    RecordingWriter,
    iter_recording,
    paced_replay,
    read_header,
    replay_frames,
)


def test_record_and_replay_roundtrip(tmp_path: Path):
    path = tmp_path / "session.jsonl"
    original = list(mock_stream(8))
    with RecordingWriter(path, source="mock") as rec:
        for i, frame in enumerate(original):
            rec.write(frame, t=i * 0.05)
    header = read_header(path)
    assert header is not None
    assert header["_type"] == RECORDING_TYPE
    assert header["source"] == "mock"
    replayed = [frame for _t, frame in iter_recording(path)]
    assert [f.to_dict() for f in replayed] == [f.to_dict() for f in original]


def test_from_dict_ignores_unknown_keys():
    data = sample_frame(2).to_dict()
    data["not_a_field"] = 1
    data["actor"]["nope"] = True
    frame = TelemetryFrame.from_dict(data)
    assert frame.actor is not None
    assert frame.vehicle is not None


def test_replay_frames_count_and_loop(tmp_path: Path):
    path = tmp_path / "s.jsonl"
    with RecordingWriter(path) as rec:
        rec.write(sample_frame(0), t=0)
        rec.write(sample_frame(1), t=0.05)
    frames = list(replay_frames(path, loop=True, count=5))
    assert len(frames) == 5
    assert frames[0].to_dict() == sample_frame(0).to_dict()
    assert frames[2].to_dict() == sample_frame(0).to_dict()


def test_headerless_jsonl_still_replays(tmp_path: Path):
    path = tmp_path / "old.jsonl"
    path.write_text(json.dumps(sample_frame(0).to_dict()) + "\n", encoding="utf-8")
    frames = list(replay_frames(path))
    assert len(frames) == 1
    assert frames[0].actor is not None


def test_paced_replay_sleeps(tmp_path: Path):
    slept: list[float] = []
    records = [(0.0, sample_frame(0)), (0.2, sample_frame(1))]
    out = list(paced_replay(records, speed=2.0, sleep=slept.append))
    assert len(out) == 2
    assert slept == [0.1]


def test_gzip_and_raw_roundtrip(tmp_path: Path):
    from sc_telemetry.record import RECORDING_VERSION
    from sc_telemetry.wire import encode_stream_response

    path = tmp_path / "session.jsonl.gz"
    frame = sample_frame(2)
    blob = encode_stream_response(frame)
    frame.raw = blob
    with RecordingWriter(path, source="mock", raw=True) as rec:
        rec.write(frame, t=0.0, raw=blob)
    header = read_header(path)
    assert header["version"] == RECORDING_VERSION
    assert header["gzip"] is True
    replayed = list(iter_recording(path, prefer_raw=True))
    assert len(replayed) == 1
    _t, back = replayed[0]
    assert back.vehicle is not None
    assert back.raw == blob
    # version 1 (no raw, uncompressed) still replays
    old = tmp_path / "v1.jsonl"
    old.write_text(
        json.dumps({"_type": "sc-telemetry-recording", "version": 1})
        + "\n"
        + json.dumps({"t": 0, "frame": sample_frame(0).to_dict()})
        + "\n",
        encoding="utf-8",
    )
    assert list(replay_frames(old))[0].actor is not None


def test_redact_strips_uec_balance(tmp_path: Path):
    from sc_telemetry.record import redact_frame

    frame = sample_frame(0)
    assert frame.actor.state.uec_balance == 123456
    redacted = redact_frame(frame)
    assert redacted.actor.state.uec_balance is None
    path = tmp_path / "redacted.jsonl"
    with RecordingWriter(path, redact=True) as rec:
        rec.write(frame, t=0)
    _t, back = next(iter_recording(path))
    assert back.actor.state.uec_balance is None
