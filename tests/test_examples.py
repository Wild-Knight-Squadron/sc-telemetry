"""Run cookbook examples against mock_stream and MockTelemetryServer."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from sc_telemetry import MockTelemetryServer

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def _run(script: str, *args: str, timeout: float = 30.0) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        [sys.executable, str(EXAMPLES / script), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
    )
    assert proc.returncode == 0, (
        f"{script} failed ({proc.returncode})\n{proc.stdout}\n{proc.stderr}"
    )
    return proc


def test_print_vitals_mock():
    out = _run("print_vitals.py", "--mock", "--once", "4").stdout
    assert "hp=" in out


def test_low_vitals_alert_mock():
    out = _run("low_vitals_alert.py", "--mock", "--once", "8").stdout
    assert "alert" in out.lower()


def test_ship_status_panel_mock():
    out = _run("ship_status_panel.py", "--mock", "--once", "8").stdout
    assert "on foot" in out or "gear=" in out


def test_mfd_page_headless():
    out = _run("mfd_page.py", "--mock", "--once", "4", "--headless").stdout
    assert "MFD" in out


def test_async_debounced_annunciators_mock():
    out = _run("async_debounced_annunciators.py", "--mock", "--once", "8").stdout
    assert "prox=" in out


def test_record_and_analyze(tmp_path: Path):
    dest = tmp_path / "session.jsonl.gz"
    out = _run(
        "record_and_analyze.py",
        "--mock",
        "--once",
        "8",
        "--out",
        str(dest),
    ).stdout
    assert dest.is_file()
    assert "frames=" in out
    assert "min_hp=" in out


def test_action_trigger_mock_server():
    out = _run("action_trigger.py", "--mock-actions", "--list-only").stdout
    assert "v_lights" in out
    out = _run("action_trigger.py", "--mock-actions", "--action", "v_lights").stdout
    assert "ok" in out.lower() or "TRIGGER_GAME_ACTION_STATUS_OK" in out


def test_seat_and_ship_changes_mock():
    out = _run("seat_and_ship_changes.py", "--mock", "--once", "16").stdout
    assert "ENTER_SEAT" in out
    assert "LEAVE_SEAT" in out


@pytest.mark.skipif(
    os.environ.get("SC_TELEMETRY_SKIP_GRPC") == "1",
    reason="grpc extra not installed",
)
def test_print_vitals_against_mock_server():
    with MockTelemetryServer(interval=0.0, loop=True) as srv:
        out = _run(
            "print_vitals.py",
            "--host",
            "127.0.0.1",
            "--port",
            str(srv.bound_port),
            "--once",
            "3",
            "--no-reconnect",
        ).stdout
    assert "hp=" in out
