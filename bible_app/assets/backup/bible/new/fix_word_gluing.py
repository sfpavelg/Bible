# -*- coding: utf-8 -*-
"""
Fix glued words in bundled Bible JSON where the text matches RusSynodal
after removing whitespace and HTML tags (spacing-only / obvious slip fixes).
Preserves original string when RusSynodal has no verse or texts diverge in letters.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_BIBLE = ROOT.parents[2] / "bible"
OLD_PATH = APP_BIBLE / "old_testament_correct.json"
NEW_PATH = APP_BIBLE / "new_testament_correct.json"
RUS_PATH = ROOT / "RusSynodal.json"

BOOK_MAP = {
    "Genesis": "Бытие",
    "Exodus": "Исход",
    "Leviticus": "Левит",
    "Numbers": "Числа",
    "Deuteronomy": "Второзаконие",
    "Joshua": "Иисус Навин",
    "Judges": "Судьи",
    "Ruth": "Руфь",
    "I Samuel": "1 Царств",
    "II Samuel": "2 Царств",
    "I Kings": "3 Царств",
    "II Kings": "4 Царств",
    "I Chronicles": "1 Паралипоменон",
    "II Chronicles": "2 Паралипоменон",
    "Ezra": "Ездра",
    "Nehemiah": "Неемия",
    "Esther": "Есфирь",
    "Job": "Иов",
    "Psalms": "Псалтирь",
    "Proverbs": "Притчи",
    "Ecclesiastes": "Екклесиаст",
    "Song of Solomon": "Песня Песней",
    "Isaiah": "Исаия",
    "Jeremiah": "Иеремия",
    "Lamentations": "Плач Иеремии",
    "Ezekiel": "Иезекииль",
    "Daniel": "Даниил",
    "Hosea": "Осия",
    "Joel": "Иоиль",
    "Amos": "Амос",
    "Obadiah": "Авдий",
    "Jonah": "Иона",
    "Micah": "Михей",
    "Nahum": "Наум",
    "Habakkuk": "Аввакум",
    "Zephaniah": "Софония",
    "Haggai": "Аггей",
    "Zechariah": "Захария",
    "Malachi": "Малахия",
    "Matthew": "Матфея",
    "Mark": "Марка",
    "Luke": "Луки",
    "John": "Иоанна",
    "Acts": "Деяния",
    "James": "Иакова",
    "I Peter": "1 Петра",
    "II Peter": "2 Петра",
    "I John": "1 Иоанна",
    "II John": "2 Иоанна",
    "III John": "3 Иоанна",
    "Jude": "Иуды",
    "Romans": "Римлянам",
    "I Corinthians": "1 Коринфянам",
    "II Corinthians": "2 Коринфянам",
    "Galatians": "Галатам",
    "Ephesians": "Ефесянам",
    "Philippians": "Филиппийцам",
    "Colossians": "Колоссянам",
    "I Thessalonians": "1 Фессалоникийцам",
    "II Thessalonians": "2 Фессалоникийцам",
    "I Timothy": "1 Тимофею",
    "II Timothy": "2 Тимофею",
    "Titus": "Титу",
    "Philemon": "Филимону",
    "Hebrews": "Евреям",
    "Revelation of John": "Откровение",
}


def plain(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return s.replace("\u00a0", " ")


def nospace(s: str) -> str:
    return re.sub(r"\s+", "", plain(s))


def load_rus_flat() -> dict[tuple[str, int, int], str]:
    with RUS_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    out: dict[tuple[str, int, int], str] = {}
    for b in data["books"]:
        en = b["name"]
        if en not in BOOK_MAP:
            continue
        rb = BOOK_MAP[en]
        for ch in b["chapters"]:
            cn = int(ch["chapter"])
            for v in ch["verses"]:
                vn = int(v["verse"])
                out[(rb, cn, vn)] = (v.get("text") or "").strip()
    return out


def apply_spacing_from_reference(original: str, reference_plain: str) -> str | None:
    """
    When non-space character sequence matches reference (plain vs plain),
    either return reference text with preserved trailing whitespace from
    original (no HTML in original), or replace entirely if HTML is present
    and only spacing/markup differs (same nospace after stripping tags).
    """
    po = plain(original)
    if nospace(po) != nospace(reference_plain):
        return None
    if po == reference_plain:
        return None
    m = re.search(r"(\s*)$", original)
    suffix = m.group(1) if m else ""
    return reference_plain.rstrip() + suffix


def fix_file(path: Path, rus: dict[tuple[str, int, int], str], dry_run: bool) -> int:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    changed = 0
    for book, chapters in data.items():
        if not isinstance(chapters, dict):
            continue
        for ck, verses in chapters.items():
            try:
                cn = int(ck)
            except ValueError:
                continue
            if not isinstance(verses, dict):
                continue
            for vk, vd in verses.items():
                try:
                    vn = int(vk)
                except ValueError:
                    continue
                if not isinstance(vd, dict):
                    continue
                key = (book, cn, vn)
                if key not in rus:
                    continue
                text = vd.get("text")
                if not isinstance(text, str) or not text:
                    continue
                ref = rus[key]
                new_t = apply_spacing_from_reference(text, ref)
                if new_t is None:
                    continue
                if new_t == text:
                    continue
                changed += 1
                if not dry_run:
                    vd["text"] = new_t
    if not dry_run and changed:
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return changed


def main() -> None:
    rus = load_rus_flat()
    c_old = fix_file(OLD_PATH, rus, dry_run=True)
    c_new = fix_file(NEW_PATH, rus, dry_run=True)
    print(f"dry-run: would change {c_old} verses in old, {c_new} in new")
    fix_file(OLD_PATH, rus, dry_run=False)
    fix_file(NEW_PATH, rus, dry_run=False)
    print(f"applied: {c_old} + {c_new} verses")


if __name__ == "__main__":
    main()
