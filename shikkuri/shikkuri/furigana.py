"""Furigana for sentences written for the deck, made once with UniDic and then kept by hand.

`make readings` adds an entry to content/readings.json for every deck sentence that has none.
It never touches an entry that is already there, so a reading corrected by hand stays corrected.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .ruby import KANJI_RE, Segments, merge

KANJI_RUN_RE = re.compile(r"([㐀-䶿一-鿿々〆ヶ]+)")


def kata_to_hira(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in s)


def align(surface: str, reading: str) -> Segments:
    """Split one word's reading over its kanji, leaving okurigana plain: 飲め/のめ -> 飲[の]め."""
    if not KANJI_RE.search(surface) or not reading:
        return [[surface, ""]]
    hira = kata_to_hira(reading)
    if kata_to_hira(surface) == hira:
        return [[surface, ""]]
    runs = [r for r in KANJI_RUN_RE.split(surface) if r]
    pattern = "".join("(.+?)" if KANJI_RE.match(r) else re.escape(kata_to_hira(r)) for r in runs)
    m = re.fullmatch(pattern, hira)
    if not m:
        return [[surface, hira]]
    out: Segments = []
    groups = iter(m.groups())
    for r in runs:
        out.append([r, next(groups)] if KANJI_RE.match(r) else [r, ""])
    return out


# Words UniDic reads in a way a learner deck shouldn't: the formal or rarer reading of a common word.
# Each is right in most sentences; a sentence that needs the other reading is fixed by hand in readings.json.
READING_FIXES = {
    "私": "ワタシ",
    "日本": "ニホン",
    "日本語": "ニホンゴ",
    "一日": "イチニチ",
    "明日": "アシタ",
    "言う": "イウ",
}


def make_tagger():
    try:
        import fugashi  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on the optional extra
        raise SystemExit("Furigana needs `pip install -r requirements-readings.txt`.") from exc
    return fugashi.Tagger()


def furigana(sentence: str, tagger) -> Segments:
    segs: Segments = []
    for word in tagger(sentence):
        # MeCab drops the space before a word; put it back so the text is unchanged.
        if getattr(word, "white_space", ""):
            segs.append([word.white_space, ""])
        reading = READING_FIXES.get(word.surface) or getattr(word.feature, "kana", None) or ""
        segs.extend(align(word.surface, reading))
    segs = merge(segs)
    if "".join(t for t, _ in segs) != sentence:
        return [[sentence, ""]]
    return segs


def load_readings(path: Path) -> dict[str, Segments]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_readings(path: Path, readings: dict[str, Segments]) -> None:
    lines = ["{"]
    items = sorted(readings.items())
    for i, (k, v) in enumerate(items):
        comma = "," if i < len(items) - 1 else ""
        lines.append(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}{comma}")
    lines.append("}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def fill_readings(sentences: list[str], path: Path, known: dict | None = None) -> int:
    """Tag each sentence that has no reading in `path` (or in `known`) and save it to `path`."""
    readings = load_readings(path)
    missing = [s for s in dict.fromkeys(sentences) if s not in readings and s not in (known or {})]
    if not missing:
        return 0
    tagger = make_tagger()
    for s in missing:
        readings[s] = furigana(s, tagger)
    save_readings(path, readings)
    return len(missing)
