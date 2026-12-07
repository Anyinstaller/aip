#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def markdown_files(root: Path) -> set[Path]:
    return {path.relative_to(root) for path in root.rglob("*.md")}


def main() -> int:
    en_root = ROOT / "docs" / "en"
    zh_root = ROOT / "docs" / "zh-CN"
    en = markdown_files(en_root)
    zh = markdown_files(zh_root)
    errors: list[str] = []

    for missing in sorted(en - zh):
        errors.append(f"missing zh-CN counterpart: docs/zh-CN/{missing}")
    for missing in sorted(zh - en):
        errors.append(f"missing English counterpart: docs/en/{missing}")

    for path in [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]:
        text = path.read_text(encoding="utf-8")
        if "\ufffd" in text:
            errors.append(f"replacement character in {path.relative_to(ROOT)}")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"docs OK: {len(en)} bilingual pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
