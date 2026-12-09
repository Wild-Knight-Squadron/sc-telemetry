# CLI reference

Entry point: `sc-telemetry` (also `python -m sc_telemetry`).

Global: `--version`.

Shared live flags (doctor, watch, record, extract-schema):

| Flag | Env | Default | Meaning |
|---|---|---|---|
| `--host` | `SC_TELEMETRY_HOST` | `127.0.0.1` | gRPC host |
| `--port` | `SC_TELEMETRY_PORT` | `2942` | gRPC port |
| `--passphrase` | `SC_TELEMETRY_PASSPHRASE` | unset | 5.0 Bearer token |
| `--sc-dir` | `SC_DIR` | auto | `.../StarCitizen` folder |
| `--channel` | `SC_TELEMETRY_CHANNEL` | newest log | `LIVE`, `PTU`, … |
| `--prefix` | `WINEPREFIX` | LUG `winedir.conf` | Wine prefix |

## `doctor`

Checks TCP port, Wine `user.reg` `GRPC_CLIENT_SERVER_ENABLED` (Linux),
`Game.log` hints, `USER.cfg`, and prints enable steps. Exit `0` if the
port accepts connections, else `1`.

## `watch`

Pretty live view. `--json` prints one object per frame. `--once N` exits
after N frames. `--no-reconnect`. `--rate Hz` caps redraws. `--changes`
prints only when `to_dict()` differs.

## `record FILE`

JSONL. If `FILE` ends in `.gz`, gzip is used. `--count N`, `--duration
SEC`, `--flush-interval SEC` (0 = every frame), `--raw` (base64 protobuf),
`--redact` (strip `uec_balance`), `--no-reconnect`. SIGINT/SIGTERM print
`wrote N frames` and exit.

## `replay FILE`

`--speed`, `--loop`, `--count`, `--json`, `--prefer-raw` (re-decode stored
protobuf). Accepts `.jsonl` and `.jsonl.gz`. v1 files still work.

## `mock`

Print the built-in 8-frame scenario. `--count`, `--json`. No gRPC.

## `mock-server`

Serve that scenario on gRPC. `--host`, `--port`, `--interval`, `--actions`
(5.0 RPCs), `--passphrase`.

## `extract-schema --out DIR`

Optional. Reads FileDescriptorProtos from **your** `StarCitizen.exe`
(`--exe` or install discovery). Writes `.proto`, `.pb`, `telemetry.desc`.
**Do not commit the output.** Not required to stream.
