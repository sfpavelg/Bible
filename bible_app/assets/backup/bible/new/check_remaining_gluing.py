# -*- coding: utf-8 -*-
"""Check bundled Bible JSON for remaining word gluing vs RusSynodal + heuristics."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT.parents[2] / "bible"
OLD_P = APP / "old_testament_correct.json"
NEW_P = APP / "new_testament_correct.json"
RUS_P = ROOT / "RusSynodal.json"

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


def load_rus() -> dict[tuple[str, int, int], str]:
    with RUS_P.open(encoding="utf-8") as f:
        data = json.load(f)
    out = {}
    for b in data["books"]:
        if b["name"] not in BOOK_MAP:
            continue
        rb = BOOK_MAP[b["name"]]
        for ch in b["chapters"]:
            cn = int(ch["chapter"])
            for v in ch["verses"]:
                vn = int(v["verse"])
                out[(rb, cn, vn)] = (v.get("text") or "").strip()
    return out


def iter_verses(data: dict):
    for book, chs in data.items():
        if not isinstance(chs, dict):
            continue
        for ck, verses in chs.items():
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
                if isinstance(vd, dict):
                    t = vd.get("text") or ""
                else:
                    t = str(vd)
                yield (book, cn, vn), t


# Подозрительно: знак препинания сразу перед буквой без пробела (часто слипание предложений)
RE_PUNCT_NO_SPACE = re.compile(
    r"(?<![0-9])(?<![\s\u00a0])([.,;:!?])([А-ЯЁа-яё])"
)
# Исключаем типичные сокращения (одна-две буквы после точки)
RE_ABBREV = re.compile(
    r"(т|Т|д|в|г|с|п|к|л|м|н|о|р|ч|ст|гл|пос|см|т\.?\s*д|т\.?\s*п|т\.?\s*е)\.\s*[а-яёa-z]",
    re.I,
)


def heuristic_hits(text: str) -> list[str]:
    if not text or "<" in text:
        # в HTML сложнее; проверяем plain
        t = plain(text)
    else:
        t = text
    hits = []
    for m in RE_PUNCT_NO_SPACE.finditer(t):
        frag = m.group(1) + m.group(2)
        start = max(0, m.start() - 8)
        end = min(len(t), m.end() + 12)
        snippet = t[start:end].replace("\n", " ")
        # пропускаем «число.число»
        if m.group(1) == "." and m.start() > 0 and t[m.start() - 1].isdigit():
            continue
        if m.group(1) == "." and m.group(2).islower():
            # ".и" в середине — часто нормально (сокращения редки с lowercase)
            pass
        hits.append(f"…{snippet}…")
    return hits


def main():
    rus = load_rus()
    spacing_only_left = []
    for path in (OLD_P, NEW_P):
        data = json.loads(path.read_text(encoding="utf-8"))
        for (book, cn, vn), text in iter_verses(data):
            k = (book, cn, vn)
            if k not in rus:
                continue
            p, r = plain(text), plain(rus[k])
            if p == r:
                continue
            if nospace(text) == nospace(rus[k]):
                spacing_only_left.append((path.name, book, cn, vn, p[:120]))

    punct_samples = []
    for path in (OLD_P, NEW_P):
        data = json.loads(path.read_text(encoding="utf-8"))
        for (book, cn, vn), text in iter_verses(data):
            t = plain(text)
            if not RE_PUNCT_NO_SPACE.search(t):
                continue
            for m in RE_PUNCT_NO_SPACE.finditer(t):
                if m.group(1) == "." and m.start() > 0 and t[m.start() - 1].isdigit():
                    continue
                ctx = t[max(0, m.start() - 15) : m.end() + 20]
                punct_samples.append((path.name, book, cn, vn, ctx))
                break  # один пример на стих

    lines = []
    lines.append("=== Проверка слипаний (bundled Bible) ===\n")
    lines.append(
        f"1) Стихи, где с RusSynodal совпадает только текст без пробелов, "
        f"а с пробелами — нет (должно быть 0 после fix_word_gluing): {len(spacing_only_left)}"
    )
    for row in spacing_only_left[:30]:
        lines.append(f"   {row}")
    if len(spacing_only_left) > 30:
        lines.append(f"   … ещё {len(spacing_only_left) - 30}")

    lines.append(
        f"\n2) Эвристика: знак препинания сразу перед буквой без пробела "
        f"(.,;: !?) — подозрительные фрагменты, первые 40 стихов:"
    )
    for row in punct_samples[:40]:
        lines.append(f"   {row[0]} {row[1]} {row[2]}:{row[3]} | {row[4]!r}")

    # явные «слова без пробела между двумя известными короткими словами» — редкий паттерн
    glued_like = re.compile(
        r"(?<=[а-яё])(?:был|стал|дал|шел|пошел|взял|сказал)(?=[а-яё]{3,})",
        re.I,
    )
    g2 = []
    for path in (OLD_P, NEW_P):
        data = json.loads(path.read_text(encoding="utf-8"))
        for (book, cn, vn), text in iter_verses(data):
            t = plain(text)
            if glued_like.search(t):
                g2.append((path.name, book, cn, vn, t[max(0, glued_like.search(t).start() - 20) : glued_like.search(t).end() + 25]))

    lines.append(
        f"\n3) Редкий паттерн «…был/стал/…»+сразу кириллица (возможное слипание): {len(g2)}"
    )
    for row in g2[:15]:
        lines.append(f"   {row}")

    out = ROOT / "check_gluing_report.txt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(out)
    print("\n".join(lines[:25]))


if __name__ == "__main__":
    main()
