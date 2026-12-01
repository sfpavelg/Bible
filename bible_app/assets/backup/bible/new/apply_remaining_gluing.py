# -*- coding: utf-8 -*-
"""Fix remaining word gluing in old/new testament JSON (OT has most cases)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT.parents[2] / "bible"
OLD_P = APP / "old_testament_correct.json"
NEW_P = APP / "new_testament_correct.json"

LC_UC = re.compile(r"([а-яёёьъ])([А-ЯЁЁ])")
COMMA_UC = re.compile(r",([А-ЯЁЁ])")

# Точечные замены (подстрока — после общего правила LC_UC, чтобы не дублировать)
EXTRA = [
    ("побьетего", "побьет его"),
    ("ктоэто", "кто это"),
    ("непойду", "не пойду"),
    ("ибоон", "ибо он"),
    ("толькоразвеселится", "только развеселится"),
    ("вчера итретьего", "вчера и третьего"),
    ("поворотивкопье", "поворотив копье"),
    ("семействомсвоим", "семейством своим"),
    ("него,то", "него, то"),
    ('",тогда', '", тогда'),
    ('",то ', '", то '),
]


def fix_text(t: str) -> tuple[str, int]:
    orig = t
    t = LC_UC.sub(r"\1 \2", t)
    t = COMMA_UC.sub(r", \1", t)
    for a, b in EXTRA:
        if a in t:
            t = t.replace(a, b)
    n = 0 if t == orig else 1
    return t, n


def process(path: Path) -> int:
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
                if not isinstance(tx, str):
                    continue
                new_t, _ = fix_text(tx)
                if new_t != tx:
                    vd["text"] = new_t
                    changed += 1
    if changed:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return changed


def main():
    a = process(OLD_P)
    b = process(NEW_P)
    print(f"updated verses: old={a}, new={b}")


if __name__ == "__main__":
    main()
