# FAQ

**Is this official?** No. Unofficial community client. Not affiliated with CIG.

**Can I publish CIG `.proto` files?** No. Do not commit them or generated
`*_pb2` stubs. Optional `extract-schema` writes them locally from *your* exe.

**Where does it listen?** `127.0.0.1:2942` on 4.10.3 LIVE.

**Why no frames?** Spawn. The menu does not stream.

**Why is oxygen 0–1 and health 0–100?** That is what 4.10.3 sends. Use
`oxygen_percent` / `health_percent`.

**Why is heading 360?** North was observed as 360, not 0. Use
`heading_normalized`.

**Are entity ids stable?** No. Per-session.

**Does telemetry include radar or position?** No.

**Can I trigger keybinds on 4.10?** No. 5.0 only, opt-in, real gameplay
input. See [actions.md](actions.md).

**How do I share a recording?** `sc-telemetry record FILE --redact`
(strips `uec_balance`). Prefer `.jsonl.gz`.

**How do coding agents use this repo?** Read [AGENTS.md](../AGENTS.md)
and [llms.txt](../llms.txt).
