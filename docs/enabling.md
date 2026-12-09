# Enabling local telemetry

The service listens on **loopback only** (unless you make a dangerous
mistake — see below). There is no TLS. 4.10 has no passphrase.

## 4.10 LIVE (read-only)

Environment the **RSI Launcher** must inherit (not just your shell):

```text
GRPC_CLIENT_SERVER_ENABLED=true
```

The game **ignores** `GRPC_CLIENT_SERVER_PORT` and always binds **2942**.
Only `TelemetryStream` exists. `ListTriggerableActions` /
`TriggerGameAction` raise `ActionsUnsupported`.

### Windows

```powershell
setx GRPC_CLIENT_SERVER_ENABLED true
```

Fully quit the RSI Launcher (**tray icon → Quit**), start it again, launch
LIVE, **spawn**.

### Linux / Wine / LUG Helper

LUG Helper stores the prefix in `~/.config/starcitizen-lug/winedir.conf`
(for example `/games/star-citizen`). `sc-telemetry doctor` and
`extract-schema` read that file, `WINEPREFIX`, and `--prefix`.

```bash
export WINEPREFIX="${WINEPREFIX:-/games/star-citizen}"
wine reg add "HKCU\\Environment" /v GRPC_CLIENT_SERVER_ENABLED /t REG_SZ /d true /f
wineserver -k
```

Fully quit the RSI Launcher, start it again, launch **LIVE 4.10.3**, spawn.

`doctor` checks `GRPC_CLIENT_SERVER_ENABLED` in `<prefix>/user.reg`, not
in the Python process environment.

## 5.0 PTU

In the channel folder `USER.cfg`:

```ini
server.game.telemetry.enabled = 1
; optional writes (any local process can then press allowlisted keys):
; server.game.telemetry.trigger.actions.enabled = 1
; server.game.telemetry.passphrase = <from the in-game menu, if required>
```

Some 5.0 PTU builds (from `5.0.202.35026`) do not start the local API at
all. When a passphrase is required:

```bash
sc-telemetry watch --passphrase "$SC_TELEMETRY_PASSPHRASE"
```

Action RPCs are **opt-in** in this library (`enable_actions=True`). See
[actions.md](actions.md).

## Do not do this

Never set `GRPC_CLIENT_SERVER_EXTERNAL`. On 4.10 the API is
unauthenticated and that flag exposes it off loopback.

Do not commit CIG `.proto` files or `telemetry.desc` extracted from
`StarCitizen.exe`. `extract-schema` writes them next to **your** install
for local inspection only.

## Confirm

```bash
sc-telemetry doctor --prefix /games/star-citizen   # Wine
sc-telemetry watch --once 3 --json
```

If the port is closed: the launcher did not inherit the env, you have not
spawned, or this is a 5.0 build that never starts the API.
See [troubleshooting.md](troubleshooting.md).
