"""Diagnose whether the local Game Telemetry service is reachable and enabled."""

from __future__ import annotations

import os
import re
import socket
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .config import DEFAULT_HOST, DEFAULT_PORT
from .paths import (
    CHANNELS,
    default_channel,
    describe_search,
    find_game_log,
    find_sc_dir,
    find_user_cfg,
    find_wine_prefix,
    read_wine_env,
)

__all__ = ["Check", "DoctorReport", "run_doctor"]

_LOG_HINTS = re.compile(
    r"GRPC_CLIENT_SERVER|GameTelemetry|telemetry\.enabled|gRPC telemetry service|"
    r"Local services server is running|Initializing game telemetry",
    re.IGNORECASE,
)


@dataclass
class Check:
    name: str
    ok: bool | None
    detail: str


@dataclass
class DoctorReport:
    host: str
    port: int
    sc_dir: Path | None
    channel: str
    checks: list[Check] = field(default_factory=list)
    hints: list[str] = field(default_factory=list)

    @property
    def listening(self) -> bool:
        return any(c.name == "port" and c.ok for c in self.checks)

    def format(self) -> str:
        lines = [
            f"sc-telemetry doctor  {self.host}:{self.port}",
            f"install: {self.sc_dir or '(not found)'}  channel: {self.channel}",
            "",
        ]
        for check in self.checks:
            if check.ok is True:
                mark = "ok"
            elif check.ok is False:
                mark = "FAIL"
            else:
                mark = "—"
            lines.append(f"  [{mark}] {check.name}: {check.detail}")
        if self.hints:
            lines.append("")
            lines.append("How to enable")
            lines.extend(self.hints)
        return "\n".join(lines) + "\n"


def _port_open(host: str, port: int, timeout: float = 1.0) -> tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, f"{host}:{port} accepts TCP connections"
    except OSError as exc:
        return False, f"{host}:{port} is closed ({exc})"


def _game_log_hints(path: Path | None) -> Check:
    if path is None or not path.is_file():
        return Check(
            "Game.log", None, "not found (is the game installed, and has it been launched?)"
        )
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return Check("Game.log", None, f"could not read {path}: {exc}")
    hits = [line.strip() for line in text.splitlines() if _LOG_HINTS.search(line)]
    tail = hits[-12:]
    if not hits:
        return Check(
            "Game.log",
            False,
            f"{path} has no telemetry lines. The game likely started without "
            "GRPC_CLIENT_SERVER_ENABLED (4.10) or server.game.telemetry.enabled (5.0).",
        )
    preview = " | ".join(tail[-4:])
    ok = any(
        "GameTelemetryService" in line or "Local services server is running" in line
        for line in hits
    )
    if any("NOT running" in line for line in hits):
        ok = False
    return Check("Game.log", ok, preview or f"{len(hits)} matching line(s) in {path}")


def _user_cfg_check(path: Path | None) -> Check:
    if path is None:
        return Check("USER.cfg", None, "channel folder not found")
    if not path.is_file():
        return Check(
            "USER.cfg",
            None,
            f"{path} does not exist (ok on 4.10 LIVE; required on 5.0 PTU)",
        )
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return Check("USER.cfg", None, str(exc))
    enabled = bool(
        re.search(r"^\s*server\.game\.telemetry\.enabled\s*=\s*(1|true)\s*$", text, re.I | re.M)
    )
    triggers = bool(
        re.search(
            r"^\s*server\.game\.telemetry\.trigger\.actions\.enabled\s*=\s*(1|true)\s*$",
            text,
            re.I | re.M,
        )
    )
    extra = "actions enabled" if triggers else "read-only (trigger.actions not set)"
    if enabled:
        return Check("USER.cfg", True, f"server.game.telemetry.enabled is on; {extra}")
    return Check(
        "USER.cfg", None, f"no telemetry.enabled line ({extra}) — expected on 5.0, unused on 4.10"
    )


def _env_check(prefix: Path | None = None) -> Check:
    if prefix is not None:
        wine_env = read_wine_env(prefix)
        value = wine_env.get("GRPC_CLIENT_SERVER_ENABLED")
        if value and value.lower() not in {"0", "false", "no"}:
            return Check(
                "GRPC_CLIENT_SERVER_ENABLED",
                True,
                f"Wine HKCU\\\\Environment in {prefix} is {value!r}",
            )
        if value:
            return Check(
                "GRPC_CLIENT_SERVER_ENABLED",
                False,
                f"Wine registry has GRPC_CLIENT_SERVER_ENABLED={value!r} (want true)",
            )
        return Check(
            "GRPC_CLIENT_SERVER_ENABLED",
            False,
            f"not set in {prefix}/user.reg HKCU\\\\Environment. On 4.10 LIVE "
            "the launcher must inherit GRPC_CLIENT_SERVER_ENABLED=true",
        )
    value = os.environ.get("GRPC_CLIENT_SERVER_ENABLED")
    if value:
        return Check(
            "GRPC_CLIENT_SERVER_ENABLED",
            True,
            f"this process sees {value!r} "
            "(the game inherits it from the RSI Launcher, not from here)",
        )
    return Check(
        "GRPC_CLIENT_SERVER_ENABLED",
        None,
        "not set in this process. On 4.10 LIVE the launcher must see "
        "GRPC_CLIENT_SERVER_ENABLED=true",
    )


def _enable_hints(linux: bool) -> list[str]:
    if linux:
        return [
            "",
            "Linux / Wine / LUG (4.10.3 LIVE) — port is always 2942:",
            '  export WINEPREFIX="${WINEPREFIX:-$HOME/Games/star-citizen}"',
            '  wine reg add "HKCU\\\\Environment" /v GRPC_CLIENT_SERVER_ENABLED'
            " /t REG_SZ /d true /f",
            "  wineserver -k",
            "  # then fully quit the RSI Launcher and start the game.",
            "  # Spawn a character; frames start then.",
            "",
            "Linux / Wine (5.0 PTU), in the channel folder USER.cfg:",
            "  server.game.telemetry.enabled = 1",
            "  ; server.game.telemetry.trigger.actions.enabled = 1   # opt-in writes",
            "  ; server.game.telemetry.passphrase = <copied from the in-game menu, if required>",
            "",
            "Never set GRPC_CLIENT_SERVER_EXTERNAL — that exposes the"
            " unauthenticated API on the LAN.",
        ]
    return [
        "",
        "Windows (4.10.3 LIVE) — port is always 2942:",
        "  setx GRPC_CLIENT_SERVER_ENABLED true",
        "  # fully quit the RSI Launcher (tray icon too), start it again,",
        "  # launch the game, then spawn.",
        "",
        "Windows (5.0 PTU), in StarCitizen\\<CHANNEL>\\USER.cfg:",
        "  server.game.telemetry.enabled = 1",
        "  ; server.game.telemetry.trigger.actions.enabled = 1   # opt-in writes",
        "  ; server.game.telemetry.passphrase = <copied from the in-game menu, if required>",
        "",
        "Some 5.0 PTU builds (from 5.0.202.35026) do not start the local API at all.",
        "Never set GRPC_CLIENT_SERVER_EXTERNAL — that exposes the unauthenticated API on the LAN.",
    ]


def run_doctor(
    *,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    sc_dir: str | Path | None = None,
    channel: str | None = None,
    prefix: str | Path | None = None,
) -> DoctorReport:
    wine = find_wine_prefix(prefix)
    install = find_sc_dir(sc_dir, prefix=wine)
    ch = (channel or default_channel(install)).upper()
    if ch not in CHANNELS and channel:
        ch = channel.upper()
    report = DoctorReport(host=host, port=port, sc_dir=install, channel=ch)
    listening, detail = _port_open(host, port)
    report.checks.append(Check("port", listening, detail))
    if wine is not None:
        report.checks.append(
            Check("wine prefix", True, str(wine)),
        )
    report.checks.append(_env_check(wine if sys.platform != "win32" else None))
    log_path = find_game_log(install, ch)
    report.checks.append(_game_log_hints(log_path))
    cfg_path = find_user_cfg(install, ch)
    report.checks.append(_user_cfg_check(cfg_path))
    if install is None:
        report.checks.append(
            Check(
                "install",
                False,
                f"StarCitizen folder not found. Searched: {describe_search(sc_dir, prefix=wine)}",
            )
        )
    report.hints = _enable_hints(linux=sys.platform != "win32")
    return report
