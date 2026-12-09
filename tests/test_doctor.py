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


def test_wine_prefix_lug_conf_and_registry(tmp_path: Path, monkeypatch):
    from sc_telemetry.doctor import run_doctor
    from sc_telemetry.paths import find_wine_prefix, read_wine_env

    prefix = tmp_path / "wine"
    prefix.mkdir()
    (prefix / "user.reg").write_text(
        'WINE REGISTRY Version 2\n\n[Environment]\n"GRPC_CLIENT_SERVER_ENABLED"="true"\n',
        encoding="utf-8",
    )
    drive = prefix / "drive_c" / "Program Files" / "Roberts Space Industries" / "StarCitizen"
    live = drive / "LIVE"
    live.mkdir(parents=True)
    (live / "Bin64").mkdir()
    (live / "Bin64" / "StarCitizen.exe").write_bytes(b"fake")
    (live / "Game.log").write_text("x", encoding="utf-8")
    conf_dir = tmp_path / "config" / "starcitizen-lug"
    conf_dir.mkdir(parents=True)
    (conf_dir / "winedir.conf").write_text(str(prefix) + "\n", encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.delenv("WINEPREFIX", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    assert find_wine_prefix(home=tmp_path / "home") == prefix
    assert read_wine_env(prefix)["GRPC_CLIENT_SERVER_ENABLED"] == "true"
    report = run_doctor(prefix=prefix, port=1, channel="LIVE")
    by_name = {c.name: c for c in report.checks}
    assert by_name["GRPC_CLIENT_SERVER_ENABLED"].ok is True
    assert report.sc_dir == drive


def test_cli_extract_schema_uses_prefix(tmp_path: Path):
    from sc_telemetry.cli import main

    prefix = tmp_path / "wine"
    drive = prefix / "drive_c" / "Program Files" / "Roberts Space Industries" / "StarCitizen"
    live = drive / "LIVE" / "Bin64"
    live.mkdir(parents=True)
    (live / "StarCitizen.exe").write_bytes(b"not a schema")
    code = main(
        [
            "extract-schema",
            "--prefix",
            str(prefix),
            "--channel",
            "LIVE",
            "--out",
            str(tmp_path / "out"),
        ]
    )
    assert code == 1  # exe found, no telemetry schema inside
