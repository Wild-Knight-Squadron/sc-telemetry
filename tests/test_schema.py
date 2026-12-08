from pathlib import Path

import pytest

from sc_telemetry.exceptions import SchemaNotFound
from sc_telemetry.schema import extract, extract_to, render_proto

protobuf = pytest.importorskip("google.protobuf")


def _minimal_api_descriptor() -> bytes:
    from google.protobuf import descriptor_pb2

    fd = descriptor_pb2.FileDescriptorProto()
    fd.name = "sc/game/telemetry/v1/api.proto"
    fd.package = "sc.game.telemetry.v1"
    fd.syntax = "proto3"
    svc = fd.service.add()
    svc.name = "GameTelemetryService"
    method = svc.method.add()
    method.name = "TelemetryStream"
    method.input_type = ".sc.game.telemetry.v1.TelemetryStreamRequest"
    method.output_type = ".sc.game.telemetry.v1.TelemetryStreamResponse"
    method.server_streaming = True
    msg = fd.message_type.add()
    msg.name = "TelemetryStreamRequest"
    return fd.SerializeToString()


def test_extract_from_fake_exe(tmp_path: Path):
    payload = _minimal_api_descriptor()
    exe = tmp_path / "StarCitizen.exe"
    # pad so the search has something around the descriptor
    exe.write_bytes(b"\x00" * 64 + payload + b"\x00" * 64)
    seen = extract(exe)
    assert "sc/game/telemetry/v1/api.proto" in seen
    text = render_proto(seen["sc/game/telemetry/v1/api.proto"])
    assert "service GameTelemetryService" in text
    assert "rpc TelemetryStream" in text
    out = tmp_path / "out"
    extract_to(exe, out)
    assert (out / "sc/game/telemetry/v1/api.proto").is_file()
    assert (out / "telemetry.desc").is_file()


def test_extract_missing_schema(tmp_path: Path):
    exe = tmp_path / "StarCitizen.exe"
    exe.write_bytes(b"not a game binary")
    with pytest.raises(SchemaNotFound):
        extract(exe)
