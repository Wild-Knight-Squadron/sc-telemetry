# Troubleshooting

Run `sc-telemetry doctor` first. It prints `[ok]` / `[FAIL]` / `[—]`
checks and enable copy-paste for Windows or Wine.

| Symptom | Likely cause |
|---|---|
| Port closed on 4.10 | Launcher did not inherit `GRPC_CLIENT_SERVER_ENABLED`. Fully quit (tray too), set Wine `user.reg`, `wineserver -k`, relaunch, **spawn**. |
| Port closed, env looks set in *this* shell | The game inherits the **launcher** env, not your terminal. |
| Doctor says env not set, but you set it in Wine | On Linux, doctor reads `<prefix>/user.reg`. Pass `--prefix` or rely on LUG `winedir.conf`. |
| `watch` hangs with no lines | You are at the menu. Spawn. Or reconnect is waiting because nothing is listening — use `doctor`. |
| `watch` crashes on health | Use 0.2.0+ (`Gauge.current` may be 0/None). |
| Enter/leave both showed as `SEAT` | Use 0.2.0+ (`short_enum_label`). |
| Always `alt —` in a ship | `altitude` is FLT_MAX on 4.10.3; use `reported_altitude` / radar. |
| `is_landed is None` while flying | After decode it should be `False`. Upgrade if you still see `None` on a present `VehicleFlightState`. |
| Still "seated" after walking away | `locomotion` lags ~5 s. Use `is_seated()` / `in_vehicle()`. |
| `list_actions` on 4.10 | Expected `ActionsUnsupported`. |
| `ActionsDisabled` | Pass `enable_actions=True`. |
| `UNAUTHENTICATED` | 5.0 passphrase missing/wrong. |
| `extract-schema` cannot find exe | `--prefix` / `--exe` / LUG conf / `SC_DIR`. |
| Want LAN access | Do **not** set `GRPC_CLIENT_SERVER_EXTERNAL`. |

`Game.log` lines that mean the service started include
`GameTelemetryService` and `Local services server is running`.
