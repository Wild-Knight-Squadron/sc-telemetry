"""Find a Star Citizen install (Windows, Linux/Wine, Steam Proton, CrossOver).

Adapted from voidput/sc-telemetry (https://github.com/voidput/sc-telemetry),
MIT License. Copyright (c) 2026 voidput / sc-telemetry contributors.
"""

from __future__ import annotations

import os
import pathlib
import re
import string
import sys

__all__ = [
    "CHANNELS",
    "channel_dir",
    "default_channel",
    "describe_search",
    "find_exe",
    "find_game_log",
    "find_sc_dir",
    "find_user_cfg",
    "is_install",
]

CHANNELS = ("LIVE", "PTU", "HOTFIX", "EPTU", "TECH-PREVIEW")
DEFAULT_CHANNEL = "LIVE"
RSI_REL = ("Roberts Space Industries", "StarCitizen")
WINE_REL = ("drive_c", "Program Files", *RSI_REL)
STEAM_ROOTS = (
    ".steam/steam",
    ".local/share/Steam",
    ".var/app/com.valvesoftware.Steam/.local/share/Steam",
)
_LAUNCHER_PATH = re.compile(
    r"([A-Za-z]:[\\/][^\"'\r\n<>|*?]*?[\\/]StarCitizen)[\\/](?:" + "|".join(CHANNELS) + r")\b",
    re.IGNORECASE,
)


def is_install(path: pathlib.Path) -> bool:
    try:
        return any(
            (path / channel / "Bin64" / "StarCitizen.exe").is_file()
            or (path / channel / "Game.log").is_file()
            for channel in CHANNELS
        )
    except OSError:
        return False


def _launcher_dirs(appdata: str | None) -> list[pathlib.Path]:
    if not appdata:
        return []
    found: list[pathlib.Path] = []
    for log in (
        pathlib.Path(appdata) / "rsilauncher" / "logs" / "log.log",
        pathlib.Path(appdata) / "rsilauncher" / "log.log",
    ):
        try:
            text = log.read_text(encoding="utf-8", errors="replace")[-2_000_000:]
        except OSError:
            continue
        for match in _LAUNCHER_PATH.finditer(text.replace("\\\\", "\\")):
            p = pathlib.Path(match.group(1))
            if p not in found:
                found.append(p)
    return found


def candidates(
    env: dict[str, str] | None = None,
    platform: str | None = None,
    home: pathlib.Path | None = None,
    mounts: tuple[str, ...] = ("/mnt", "/media", "/run/media"),
    drives: list[str] | None = None,
) -> list[pathlib.Path]:
    env = os.environ if env is None else env
    platform = platform or sys.platform
    home = pathlib.Path(home) if home is not None else pathlib.Path.home()
    out: list[pathlib.Path] = []

    def add(path: pathlib.Path | str) -> None:
        p = pathlib.Path(path)
        if p not in out:
            out.append(p)

    if platform == "win32":
        if drives is None:
            drives = [f"{d}:\\" for d in string.ascii_uppercase[2:] if os.path.exists(f"{d}:\\")]
        for var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
            if env.get(var):
                add(pathlib.Path(env[var]).joinpath(*RSI_REL))
        for drive in drives:
            add(pathlib.Path(drive, "Program Files", *RSI_REL))
            add(pathlib.Path(drive).joinpath(*RSI_REL))
            add(pathlib.Path(drive, "Games", *RSI_REL))
        for p in _launcher_dirs(env.get("APPDATA")):
            add(p)
        return out

    if env.get("WINEPREFIX"):
        add(pathlib.Path(env["WINEPREFIX"]).expanduser().joinpath(*WINE_REL))
    add(home.joinpath("Games", "star-citizen", *WINE_REL))
    add(home.joinpath(".wine", *WINE_REL))
    if platform == "darwin":
        for bottle in sorted(home.glob("Library/Application Support/CrossOver/Bottles/*")):
            add(bottle.joinpath(*WINE_REL))
    for path in sorted(home.glob("Games/*")):
        add(path.joinpath(*WINE_REL))
    for steam in STEAM_ROOTS:
        try:
            hits = sorted(home.joinpath(steam, "steamapps", "compatdata").glob("*/pfx"))
        except OSError:
            hits = []
        for path in hits:
            add(path.joinpath(*WINE_REL))
    for mount in mounts:
        root = pathlib.Path(mount)
        for pat in (
            "star-citizen*",
            "*/star-citizen*",
            "*/*/star-citizen*",
            "*/Games/star-citizen*",
        ):
            try:
                hits = sorted(root.glob(pat))
            except OSError:
                hits = []
            for path in hits:
                add(path.joinpath(*WINE_REL))
    return out


def find_sc_dir(
    explicit: str | os.PathLike[str] | None = None, env: dict[str, str] | None = None, **kw
) -> pathlib.Path | None:
    env = os.environ if env is None else env
    chosen = explicit or env.get("SC_DIR")
    if chosen:
        return pathlib.Path(chosen).expanduser()
    for path in candidates(env=env, **kw):
        if is_install(path):
            return path
    return None


def searched(explicit=None, env=None, **kw) -> list[pathlib.Path]:
    env = os.environ if env is None else env
    chosen = explicit or env.get("SC_DIR")
    if chosen:
        return [pathlib.Path(chosen).expanduser()]
    return candidates(env=env, **kw)


def _mtime(path: pathlib.Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return -1.0


def default_channel(sc_dir: pathlib.Path | None, env: dict[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    forced = env.get("SC_TELEMETRY_CHANNEL") or env.get("SCTELEMETRY_CHANNEL")
    if forced:
        return forced.upper()
    if sc_dir is None:
        return DEFAULT_CHANNEL
    best, best_t = DEFAULT_CHANNEL, -1.0
    for channel in CHANNELS:
        t = max(
            _mtime(sc_dir / channel / "Game.log"),
            _mtime(sc_dir / channel / "Bin64" / "StarCitizen.exe"),
        )
        if t > best_t:
            best, best_t = channel, t
    return best


def channel_dir(
    sc_dir: pathlib.Path | None = None,
    channel: str | None = None,
    env: dict[str, str] | None = None,
) -> pathlib.Path | None:
    sc_dir = sc_dir or find_sc_dir(env=env)
    if sc_dir is None:
        return None
    return sc_dir / (channel or default_channel(sc_dir, env=env))


def find_exe(
    sc_dir: pathlib.Path | None = None, channel: str | None = None, env=None
) -> pathlib.Path | None:
    folder = channel_dir(sc_dir, channel, env=env)
    if folder is None:
        return None
    exe = folder / "Bin64" / "StarCitizen.exe"
    return exe if exe.is_file() else None


def find_game_log(
    sc_dir: pathlib.Path | None = None, channel: str | None = None, env=None
) -> pathlib.Path | None:
    folder = channel_dir(sc_dir, channel, env=env)
    if folder is None:
        return None
    log = folder / "Game.log"
    return log if log.is_file() else None


def find_user_cfg(
    sc_dir: pathlib.Path | None = None, channel: str | None = None, env=None
) -> pathlib.Path | None:
    folder = channel_dir(sc_dir, channel, env=env)
    if folder is None:
        return None
    for name in ("USER.cfg", "user.cfg"):
        path = folder / name
        if path.is_file():
            return path
    return folder / "USER.cfg"


def describe_search(explicit=None, env=None, limit: int = 12, **kw) -> str:
    paths = [str(p) for p in searched(explicit, env, **kw)]
    extra = f" (+{len(paths) - limit} more)" if len(paths) > limit else ""
    return "; ".join(paths[:limit]) + extra if paths else "(no candidates)"
