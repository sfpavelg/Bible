# -*- coding: utf-8 -*-
"""Compare RusSynodal.json (backup) with bundled old/new testament JSON."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parents[2] / "bible" / "old_testament_correct.json"
NEW = ROOT.parents[2] / "bible" / "new_testament_correct.json"
RUS = ROOT / "RusSynodal.json"
OUT = ROOT / "RusSynodal_vs_project_report.txt"

# RusSynodal book name -> app book name (Russian keys in JSON)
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


def norm(s: str) -> str:
    s = s.strip()
    s = re.sub(r"\s+", " ", s)
    return s


def load_project() -> dict:
    with OLD.open(encoding="utf-8") as f:
        old = json.load(f)
    with NEW.open(encoding="utf-8") as f:
        new = json.load(f)
    merged = {}
    for book, chs in old.items():
        merged[book] = chs
    for book, chs in new.items():
        merged[book] = chs
    return merged


def load_rus_flat() -> dict[tuple[str, int, int], str]:
    with RUS.open(encoding="utf-8") as f:
        data = json.load(f)
    out = {}
    for b in data["books"]:
        en = b["name"]
        if en not in BOOK_MAP:
            continue
        rb = BOOK_MAP[en]
        for ch in b["chapters"]:
            cn = int(ch["chapter"])
            for v in ch["verses"]:
                vn = int(v["verse"])
                out[(rb, cn, vn)] = v.get("text", "") or ""
    return out


def iter_project(project: dict):
    for book, chapters in project.items():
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
                if isinstance(vd, dict):
                    text = vd.get("text", "") or ""
                else:
                    text = str(vd)
                yield (book, cn, vn), text


def main():
    lines = []
    project = load_project()
    rus = load_rus_flat()

    proj_keys = {k for k, _ in iter_project(project)}
    rus_keys = set(rus.keys())

    only_proj = sorted(proj_keys - rus_keys)
    only_rus = sorted(rus_keys - proj_keys)
    common = proj_keys & rus_keys

    text_diff = []
    same = 0
    proj_map = dict(iter_project(project))
    for k in sorted(common):
        pt = norm(proj_map[k])
        rt = norm(rus[k])
        if pt == rt:
            same += 1
        else:
            text_diff.append(k)

    lines.append("=== Сводка: RusSynodal.json vs assets/bible/*_correct.json ===\n")
    lines.append(f"Файлы проекта: {OLD.name} + {NEW.name}")
    lines.append(f"Новый файл: {RUS.name}\n")
    lines.append("--- Структура ---")
    lines.append("Проект: два JSON, корень — объект «книга» -> «глава» -> «стих» -> {text, type, speaker?}.")
    lines.append("RusSynodal: один JSON, корень {books: [...]}, книга {name: англ., chapters: [{chapter, verses:[{verse, text}]}]}.")
    lines.append("В RusSynodal нет полей type/speaker (только text).\n")

    lines.append("--- Книги ---")
    with RUS.open(encoding="utf-8") as f:
        rus_raw = json.load(f)
    lines.append(f"В RusSynodal всего книг в массиве: {len(rus_raw['books'])}")
    lines.append("В приложении (протестантский канон): 66 книг.")
    rus_all = [b["name"] for b in rus_raw["books"]]
    extra = [n for n in rus_all if n not in BOOK_MAP]
    lines.append(f"Книги в RusSynodal вне канона приложения ({len(extra)}): {', '.join(extra)}\n")

    lines.append("--- По стихам (только книги, попавшие в BOOK_MAP) ---")
    lines.append(f"Стихов в объединённом проекте: {len(proj_keys)}")
    lines.append(f"Стихов в RusSynodal (после маппинга на русские имена): {len(rus_keys)}")
    lines.append(f"Общих координат (книга, глава, стих): {len(common)}")
    lines.append(f"Только в проекте (нет в Rus после маппинга): {len(only_proj)}")
    lines.append(f"Только в Rus (нет в проекте): {len(only_rus)}")
    lines.append(f"Текст совпал (после strip + схлопывания пробелов): {same}")
    lines.append(f"Текст различается: {len(text_diff)}\n")

    # Sample differences
    lines.append("--- Примеры расхождений текста (до 25 шт.) ---")
    for k in text_diff[:25]:
        book, ch, v = k
        pt = norm(proj_map[k])
        rt = norm(rus[k])
        lines.append(f"  {book} {ch}:{v}")
        lines.append(f"    проект: {pt[:180]}{'…' if len(pt)>180 else ''}")
        lines.append(f"    rus:    {rt[:180]}{'…' if len(rt)>180 else ''}")

    lines.append("\n--- Примеры «только в проекте» (до 15) ---")
    for k in only_proj[:15]:
        book, ch, v = k
        t = norm(proj_map[k])
        lines.append(f"  {book} {ch}:{v} | {t[:120]}{'…' if len(t)>120 else ''}")

    lines.append("\n--- Примеры «только в Rus» (до 15) ---")
    for k in only_rus[:15]:
        book, ch, v = k
        t = norm(rus[k])
        lines.append(f"  {book} {ch}:{v} | {t[:120]}{'…' if len(t)>120 else ''}")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
