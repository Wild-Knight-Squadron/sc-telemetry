# Cookbook examples

Runnable scripts. Each module docstring states the use case. CI runs them
against `mock_stream()` and/or `MockTelemetryServer`.

| Script | Use case |
|---|---|
| [print_vitals.py](print_vitals.py) | Terminal vitals HUD |
| [low_vitals_alert.py](low_vitals_alert.py) | Low health / oxygen alert |
| [ship_status_panel.py](ship_status_panel.py) | Power, gear, fuel, altitude, heading |
| [mfd_page.py](mfd_page.py) | Headless touch-MFD skeleton (power/weapons) |
| [async_debounced_annunciators.py](async_debounced_annunciators.py) | Async + `HoldDebouncer` for `prox` flicker |
| [record_and_analyze.py](record_and_analyze.py) | Record JSONL.gz (redacted) and summarize |
| [action_trigger.py](action_trigger.py) | 5.0 `TriggerGameAction` (opt-in; 4.10 unsupported) |
| [seat_and_ship_changes.py](seat_and_ship_changes.py) | Seat events and per-session ship entity ids |

```bash
python examples/print_vitals.py --mock --once 4
python examples/action_trigger.py --mock-actions --list-only
```

Against a running mock server or the game:

```bash
sc-telemetry mock-server --port 2942 --actions
python examples/print_vitals.py --host 127.0.0.1 --port 2942 --once 5 --no-reconnect
```

Pitfalls these examples already handle: `is_seated()` vs lagged locomotion,
`reported_altitude` vs FLT_MAX, `heading_normalized`, `--redact` on
recordings, actions behind `enable_actions`.
