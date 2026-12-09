# Recording and replay

## Format

JSONL, one object per line. Optional gzip when the path ends in `.gz`
(~30× smaller on ship frames; ~2.6 KB/frame uncompressed, ~170 MB/hour).

### Header (first line)

```json
{
  "_type": "sc-telemetry-recording",
  "version": 2,
  "source": "live",
  "created": "2026-12-09T00:00:00+00:00",
  "raw": false,
  "redact": false,
  "gzip": false
}
```

### Frame lines (v2)

```json
{"t": 0.05, "frame": { "...decoded snapshot..." }, "raw": "<optional base64>"}
```

`t` is seconds from the first frame (monotonic).

### Version 1

Header `version: 1` or a headerless file of frame objects. Replay still
works. No `raw` key.

`--prefer-raw` re-decodes from `raw` when present (useful after codec
fixes). Default is to use the stored `frame` dict.

## API

```python
from sc_telemetry import RecordingWriter, iter_recording, replay_frames, redact_frame

with RecordingWriter("session.jsonl.gz", raw=True, redact=True) as rec:
    rec.write(frame, raw=frame.raw)

for t, frame in iter_recording("session.jsonl.gz", prefer_raw=False):
    ...
```

`RECORDING_VERSION` is `2`.

## Redact

`--redact` / `redact_frame()` clears `uec_balance` (account-identifying).
Per-session entity ids on ship/seat/weapon names are left intact. Do not
share unredacted recordings publicly.

## CLI

```bash
sc-telemetry record /tmp/sc.jsonl.gz --raw --redact --duration 60
sc-telemetry replay /tmp/sc.jsonl.gz --speed 2
```
