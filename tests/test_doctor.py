from pathlib import Path

from sc_telemetry.doctor import run_doctor
from sc_telemetry.paths import default_channel, find_sc_dir, is_install


def test_doctor_port_closed():
    report = run_doctor(host="127.0.0.1", port=1)
    assert report.listening is False
    text = report.format()
    assert "FAIL" in text
    assert "GRPC_CLIENT_SERVER_ENABLED" in text
    assert "4.10" in text
    assert "Wine" in text or "Windows" in text


def test_doctor_reads_game_log_and_user_cfg(tmp_path: Path, monkeypatch):
    channel = tmp_path / "LIVE"
    channel.mkdir()
    (channel / "Bin64").mkdir()
    (channel / "Bin64" / "StarCitizen.exe").write_bytes(b"fake")
    (channel / "Game.log").write_text(
        "[Env Var  ] GRPC_CLIENT_SERVER_ENABLED=true\n"
        "<Register Service> Service 'sc.game.telemetry.v1.GameTelemetryService' registered\n"
        "<GameTelemetry> Local services server is running on 127.0.0.1:2942\n",
        encoding="utf-8",
    )
    (channel / "USER.cfg").write_text("server.game.telemetry.enabled = 1\n", encoding="utf-8")
    report = run_doctor(sc_dir=tmp_path, channel="LIVE", port=1)
    by_name = {c.name: c for c in report.checks}
    assert by_name["Game.log"].ok is True
    assert by_name["USER.cfg"].ok is True
    assert report.sc_dir == tmp_path


def test_install_discovery_helpers(tmp_path: Path):
    assert not is_install(tmp_path)
    live = tmp_path / "LIVE"
    live.mkdir()
    (live / "Game.log").write_text("x", encoding="utf-8")
    assert is_install(tmp_path)
    assert find_sc_dir(tmp_path) == tmp_path
    assert default_channel(tmp_path) == "LIVE"


def test_cli_doctor_exit_code():
    from sc_telemetry.cli import main

    assert main(["doctor", "--port", "1"]) == 1
