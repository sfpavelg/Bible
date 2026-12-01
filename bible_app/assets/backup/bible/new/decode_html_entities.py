# -*- coding: utf-8 -*-
"""Decode HTML entities in bundled Bible text fields."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS_BIBLE = ROOT.parents[2] / "bible"
FILES = [
    ASSETS_BIBLE / "old_testament_correct.json",
    ASSETS_BIBLE / "new_testament_correct.json",
]

# Normalize malformed named entities without ';', e.g. "&mdash,"
MALFORMED_NAMED_ENTITY = re.compile(
    r"&([A-Za-z][A-Za-z0-9]{1,20})(?=($|\s|[.,;:!?\)\]\}\"'»]))"
)


def decode_entities(text: str) -> str:
    fixed = MALFORMED_NAMED_ENTITY.sub(r"&\1;", text)
    return html.unescape(fixed)


def process_file(path: Path) -> int:
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = 0
    for _, chapters in data.items():
        if not isinstance(chapters, dict):
            continue
        for _, verses in chapters.items():
            if not isinstance(verses, dict):
                continue
            for _, verse_data in verses.items():
                if not isinstance(verse_data, dict):
                    continue
                text = verse_data.get("text")
                if not isinstance(text, str) or "&" not in text:
                    continue
                decoded = decode_entities(text)
                if decoded != text:
                    verse_data["text"] = decoded
                    changed += 1
    if changed:
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return changed


def main() -> None:
    total = 0
    for file_path in FILES:
        n = process_file(file_path)
        total += n
        print(f"{file_path.name}: {n} verses updated")
    print(f"total: {total}")


if __name__ == "__main__":
    main()
