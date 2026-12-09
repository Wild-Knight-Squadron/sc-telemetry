# Errors and reconnect

## Reconnect (normal)

`TelemetryStream` ends when the game process exits, and it yields nothing
until spawn. The client treats `UNAVAILABLE` / stream-end / `OSError` as
retryable: sleep `backoff_initial` (0.5 s), double up to `backoff_max`
(10 s), connect again.

Disable with `TelemetryConfig(reconnect=False)` or `stream(reconnect=False)`.

Fatal (raised, no retry): `UNAUTHENTICATED`, `PERMISSION_DENIED`,
`INVALID_ARGUMENT` (wrong passphrase, etc.).

## Decode errors

If a frame is not valid protobuf, the client raises
`TelemetryDecodeError` **inside** the deserializer path, catches it,
increments `client.decode_errors`, calls `on_decode_error(exc, raw_bytes)`,
and **continues the same RPC**. It does not reconnect.

```python
client.on_decode_error(lambda exc, blob: print("bad frame", len(blob)))
```

## Exception types

| Class | When |
|---|---|
| `TelemetryError` | Base for library errors |
| `TelemetryDecodeError` | Bad protobuf (skipped on the stream) |
| `ActionsDisabled` | `list_actions` / `trigger` without `enable_actions=True` |
| `ActionsUnsupported` | 4.10 or any build without those RPCs |
| `SchemaNotFound` | `extract-schema` found no descriptors |
| `ImportError` | Missing `sc-telemetry[grpc]` |

## Callbacks

- `on_snapshot(frame)` — every decoded frame
- `on_event(event, frame)` — each `GameEvent`
- `on_connect(reason)` — about to start an RPC
- `on_disconnect(reason)` — stream ended, will sleep/retry if reconnecting
