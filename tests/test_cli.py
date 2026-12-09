import json
from pathlib import Path

from sc_telemetry.cli import main
from sc_telemetry.mock import sample_frame
from sc_telemetry.record import RecordingWriter


def test_cli_help():
    import pytest

    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0


def test_cli_mock_print(capsys):
    assert main(["mock", "--count", "2"]) == 0
    out = capsys.readouterr().out
    assert "actor" in out.lower() or "ON_FOOT" in out or "SPAWN" in out or "health" in out


def test_cli_mock_json(capsys):
    assert main(["mock", "--count", "1", "--json"]) == 0
    data = json.loads(capsys.readouterr().out.splitlines()[0])
    assert "actor" in data


def test_cli_replay(tmp_path: Path, capsys):
    path = tmp_path / "rec.jsonl"
    with RecordingWriter(path, source="test") as rec:
        rec.write(sample_frame(0), t=0)
        rec.write(sample_frame(2), t=0.05)
    assert main(["replay", str(path), "--json"]) == 0
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line]
    assert len(lines) == 2
    assert lines[1]["vehicle"]["state"]["class_name"] == "RSI_Perseus"


def test_cli_watch_against_mock_server(capsys):
    import pytest

    pytest.importorskip("grpc")
    from sc_telemetry.grpc_mock import MockTelemetryServer

    with MockTelemetryServer(loop=True) as srv:
        code = main(
            ["watch", "--host", "127.0.0.1", "--port", str(srv.bound_port), "--once", "2", "--json"]
        )
    assert code == 0
    lines = [
        json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith("{")
    ]
    assert len(lines) == 2


def test_cli_record_against_mock_server(tmp_path: Path):
    import pytest

    pytest.importorskip("grpc")
    from sc_telemetry.grpc_mock import MockTelemetryServer
    from sc_telemetry.record import iter_recording

    out = tmp_path / "live.jsonl"
    with MockTelemetryServer(loop=True) as srv:
        code = main(
            [
                "record",
                str(out),
                "--host",
                "127.0.0.1",
                "--port",
                str(srv.bound_port),
                "--count",
                "3",
                "--no-reconnect",
            ]
        )
    assert code == 0
    frames = list(iter_recording(out))
    assert len(frames) == 3


def test_cli_extract_schema_missing_exe(tmp_path: Path):
    code = main(
        ["extract-schema", "--exe", str(tmp_path / "missing.exe"), "--out", str(tmp_path / "out")]
    )
    assert code == 1
