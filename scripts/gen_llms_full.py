#!/usr/bin/env python3
"""Concatenate README, AGENTS.md, docs, and examples/README.md into llms-full.txt."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PARTS = [
    ROOT / "README.md",
    ROOT / "AGENTS.md",
    ROOT / "docs" / "index.md",
    ROOT / "docs" / "getting-started.md",
    ROOT / "docs" / "enabling.md",
    ROOT / "docs" / "concepts.md",
    ROOT / "docs" / "field-reference.md",
    ROOT / "docs" / "cli.md",
    ROOT / "docs" / "recording.md",
    ROOT / "docs" / "errors.md",
    ROOT / "docs" / "actions.md",
    ROOT / "docs" / "testing.md",
    ROOT / "docs" / "troubleshooting.md",
    ROOT / "docs" / "faq.md",
    ROOT / "examples" / "README.md",
    ROOT / "CHANGELOG.md",
]


def main() -> None:
    chunks: list[str] = [
        "# sc-telemetry (full docs for AI tools)\n",
        "Unofficial Python client for Star Citizen's local telemetry gRPC "
        "service. Concatenated from README, AGENTS.md, docs/, examples/, "
        "and CHANGELOG. Do not commit CIG .proto files.\n",
    ]
    for path in PARTS:
        if not path.is_file():
            raise SystemExit(f"missing {path}")
        rel = path.relative_to(ROOT).as_posix()
        chunks.append(f"\n\n<!-- {rel} -->\n\n")
        chunks.append(path.read_text(encoding="utf-8").rstrip() + "\n")
    out = ROOT / "llms-full.txt"
    out.write_text("".join(chunks), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
