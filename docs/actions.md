# Actions (`TriggerGameAction`, 5.0)

4.10 LIVE is **read-only**. 5.0 adds:

- `ListTriggerableActions`
- `TriggerGameAction`

This library keeps them **off** until you pass
`TelemetryConfig(enable_actions=True)`. Calling them otherwise raises
`ActionsDisabled`. On 4.10 (or a 5.0 build without the RPCs) they raise
`ActionsUnsupported`.

## ToS / safety

`TriggerGameAction` is a **real gameplay input** (lights, gear, ping, …).
Any local process that can reach `127.0.0.1:2942` can fire allowlisted
actions if the game has trigger-actions enabled. Review CIG's terms before
automating inputs. This project does not encourage bypassing game rules.

Do not set `GRPC_CLIENT_SERVER_EXTERNAL`.

## Usage

```python
from sc_telemetry import ActionsUnsupported, TelemetryClient, TelemetryConfig

cfg = TelemetryConfig(enable_actions=True)  # still no-op on 4.10
with TelemetryClient(cfg) as client:
    try:
        for action in client.list_actions():
            print(action.action_name, action.category, action.holdable)
        client.trigger("v_lights")
    except ActionsUnsupported:
        print("this build cannot trigger actions")
```

The in-process mock server advertises sample names (`v_lights`,
`v_deploy_landing_system`, `v_invoke_ping`) when started with
`enable_actions=True` / `sc-telemetry mock-server --actions`.

5.0 may require a passphrase (`--passphrase` / `SC_TELEMETRY_PASSPHRASE`).
Optional `USER.cfg`: `server.game.telemetry.trigger.actions.enabled = 1`.
