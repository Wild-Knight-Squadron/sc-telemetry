"""Schema-driven random round-trips. Skipped in CI unless a local descriptor exists."""

from __future__ import annotations

import os
import random
from pathlib import Path

import pytest

from sc_telemetry.schema import cache_dir


def _find_desc() -> Path | None:
    candidates = [
        os.environ.get("SC_TELEMETRY_DESC"),
        os.environ.get("SC_TELEMETRY_SCHEMA"),
        str(cache_dir() / "telemetry.desc"),
        "telemetry.desc",
        ".extracted/telemetry.desc",
    ]
    for raw in candidates:
        if not raw:
            continue
        path = Path(raw).expanduser()
        if path.is_file():
            return path
    return None


DESC = _find_desc()

pytestmark = pytest.mark.skipif(
    DESC is None, reason="no local telemetry.desc (extract-schema first; skipped in CI)"
)


def _message_class(desc_path: Path):
    from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

    fds = descriptor_pb2.FileDescriptorSet()
    fds.ParseFromString(desc_path.read_bytes())
    pool = descriptor_pool.DescriptorPool()
    for fd in fds.file:
        pool.Add(fd)
    d = pool.FindMessageTypeByName("sc.game.telemetry.v1.TelemetryStreamResponse")
    return message_factory.GetMessageClass(d)


def _fill(msg, rng: random.Random, depth: int = 0) -> None:
    if depth > 6:
        return
    desc = msg.DESCRIPTOR
    for field in desc.fields:
        if field.label == field.LABEL_REPEATED:
            if rng.random() < 0.5:
                continue
            n = rng.randint(1, 3)
            for _ in range(n):
                if field.type == field.TYPE_MESSAGE:
                    _fill(getattr(msg, field.name).add(), rng, depth + 1)
                elif field.type == field.TYPE_FLOAT:
                    getattr(msg, field.name).append(rng.random())
                elif field.type == field.TYPE_BOOL:
                    getattr(msg, field.name).append(rng.choice([True, False]))
                elif field.type in (field.TYPE_STRING,):
                    getattr(msg, field.name).append("x")
                else:
                    getattr(msg, field.name).append(rng.randint(0, 4))
            continue
        if field.type == field.TYPE_MESSAGE:
            if rng.random() < 0.4:
                continue
            _fill(getattr(msg, field.name), rng, depth + 1)
            continue
        if rng.random() < 0.35:
            continue
        if field.type == field.TYPE_BOOL:
            setattr(msg, field.name, rng.choice([True, False]))
        elif field.type == field.TYPE_FLOAT:
            setattr(msg, field.name, rng.random() * 100)
        elif field.type == field.TYPE_DOUBLE:
            setattr(msg, field.name, rng.random() * 100)
        elif field.type == field.TYPE_STRING:
            setattr(msg, field.name, "n")
        elif field.type == field.TYPE_ENUM:
            values = list(field.enum_type.values)
            setattr(msg, field.name, rng.choice(values).number)
        else:
            setattr(msg, field.name, rng.randint(0, 8))


def test_schema_random_roundtrip_300():
    from sc_telemetry.wire import decode_stream_response, encode_stream_response

    cls = _message_class(DESC)
    rng = random.Random(4103)
    mismatches = 0
    for _ in range(300):
        msg = cls()
        _fill(msg, rng)
        blob = msg.SerializeToString()
        frame = decode_stream_response(blob)
        blob2 = encode_stream_response(frame)
        msg2 = cls()
        msg2.ParseFromString(blob2)
        if msg.SerializeToString() != msg2.SerializeToString():
            # proto3 implicit defaults may drop zeros; compare after a parse pass
            msg3 = cls()
            msg3.ParseFromString(msg.SerializeToString())
            if msg3.SerializeToString() != msg2.SerializeToString():
                mismatches += 1
    assert mismatches == 0
