"""Cheap check that relative Markdown links resolve on disk."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "irc:", "ftp://")


def _markdown_files() -> list[Path]:
    files = [
        *ROOT.glob("*.md"),
        *sorted((ROOT / "docs").glob("*.md")),
        *sorted((ROOT / "examples").glob("*.md")),
    ]
    extra = ROOT / ".cursor" / "rules"
    if extra.is_dir():
        files.extend(extra.glob("*.md"))
        files.extend(extra.glob("*.mdc"))
    return [p for p in files if p.is_file()]


def test_relative_markdown_links_exist():
    missing: list[str] = []
    for path in _markdown_files():
        text = path.read_text(encoding="utf-8")
        for _label, href in LINK.findall(text):
            href = href.strip()
            if any(href.startswith(p) for p in SKIP_PREFIXES):
                continue
            if href.startswith("#"):
                continue
            target_part = href.split("#", 1)[0].split("?", 1)[0]
            if not target_part:
                continue
            target = (path.parent / target_part).resolve()
            if not target.exists():
                missing.append(f"{path.relative_to(ROOT)} -> {href}")
    assert missing == [], "broken relative links:\n" + "\n".join(missing)
