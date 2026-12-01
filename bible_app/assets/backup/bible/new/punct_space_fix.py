# -*- coding: utf-8 -*-
"""
Insert missing space after punctuation before a word (Russian Bible JSON).
- , ; before any letter (Cyrillic/Latin)
- : before a letter (skips cases like 3:17 — second char is digit)
- . ! ? before an uppercase Cyrillic letter (sentence boundary; avoids т.к., т.е.)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT.parents[2] / "bible"
FILES = [APP / "old_testament_correct.json", APP / "new_testament_correct.json"]

RE_COMMA_SEMI = re.compile(
    r"([,;])([А-ЯЁа-яёA-Za-z\u0401\u0451])",
)
RE_COLON_LETTER = re.compile(
    r"(:)([А-ЯЁа-яёA-Za-z\u0401\u0451])",
)
# Только заглавная кириллица после точки — новое предложение без пробела; не трогаем «т.к.»
RE_DOT_UPPER = re.compile(r"(\.)([А-ЯЁ\u0401])")
RE_BANG_QUEST = re.compile(
    r"([!?])([А-ЯЁа-яёA-Za-z\u0401\u0451])",
)


def fix_punct_spaces(s: str) -> str:
    if not s:
        return s
    t = RE_COMMA_SEMI.sub(r"\1 \2", s)
    t = RE_COLON_LETTER.sub(r"\1 \2", t)
    t = RE_DOT_UPPER.sub(r"\1 \2", t)
    t = RE_BANG_QUEST.sub(r"\1 \2", t)
    return t


def process_file(path: Path) -> int:
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = 0
    for book, chs in data.items():
        if not isinstance(chs, dict):
            continue
        for ck, verses in chs.items():
            if not isinstance(verses, dict):
                continue
            for vk, vd in verses.items():
                if not isinstance(vd, dict):
                    continue
                tx = vd.get("text")
                if not isinstance(tx, str) or not tx:
                    continue
                new_t = fix_punct_spaces(tx)
                if new_t != tx:
                    vd["text"] = new_t
                    changed += 1
    if changed:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return changed


def main():
    total = 0
    for p in FILES:
        n = process_file(p)
        total += n
        print(f"{p.name}: {n} verses updated")
    print(f"total: {total}")


if __name__ == "__main__":
    main()
