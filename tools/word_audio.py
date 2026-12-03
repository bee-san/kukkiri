#!/usr/bin/env python3
"""
Gives each vocab word its recording from Anki's Local Audio Server add-on.

Looks each word up in the add-on's `entries.db` by its spelling and its card's reading,
copies the recording it picks into `--media-dir`, and names it in the curriculum. The
add-on's files are only read. Run it after `tools/apply_i1_sentences.py`, which starts
from a curriculum without word audio.

A recording is filed under a reading that isn't always what it says: NHK files ユク under
いく, ニッポン under にほん, and phrases under their first word. So where a recording says
how it's pronounced, that must be the card's reading too. One filed under no reading
is used only when nothing else is, and only when every reading the word is filed
under, if any, is the card's. Forvo's are left out: nothing says what they're reading,
and their sound varies. `--reject` leaves out recordings found to be wrong, and the
word gets its next best one. `tools/tts_audio.py` makes the words left without one.

The recordings are other people's work, and for your own study only. See LICENSE.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import sys
from collections import Counter
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from kukkiri.jp import kata_to_hira
from kukkiri.stats import count_fields

# The add-on's own order (its default_config.json), without Forvo: the dictionaries, then the rest.
SOURCES = ["nhk16", "shinmeikai8", "daijisen", "taas", "jpod", "ozk5"]
# The mark that makes か a nasal が in NHK's labels, as a combining character or on its own.
NASAL = re.compile(f"([カキクケコかきくけこ])[{chr(0x309A)}{chr(0x309C)}]")
VOICED = dict(zip("カキクケコかきくけこ", "ガギグゲゴがぎぐげご"))
NOT_KANA = re.compile("[^ぁ-ゖー]")
SAME_SOUND = str.maketrans("をぢづ", "おじず")
ROWS = {
    "あ": "あかがさざただなはばぱまやらわゃぁ",
    "い": "いきぎしじちにひびぴみりぃ",
    "う": "うくぐすずつぬふぶぷむゆるゅぅゔ",
    "え": "えけげせぜてねへべぺめれぇ",
    "お": "おこごそぞとどのほぼぽもよろょぉ",
}
VOWEL = {kana: vowel for vowel, row in ROWS.items() for kana in row}


def spoken(text: str) -> str:
    """Kana as it sounds, so that オビフー and おびふう are the same."""
    text = kata_to_hira(NASAL.sub(lambda m: VOICED[m[1]], text))
    out, vowel = "", ""
    for c in NOT_KANA.sub("", text).translate(SAME_SOUND):
        if c == vowel or (c, vowel) in (("う", "お"), ("い", "え")):
            c = "ー"
        elif c != "ー":
            vowel = VOWEL.get(c, "")
        out += c
    return out


def audio_name(source: str, file: str) -> str:
    """The name a recording has in the deck."""
    file = file.replace("\\", "/")
    return f"kukkiri_word_{hashlib.sha1(f'{source}|{file}'.encode()).hexdigest()[:12]}{Path(file).suffix}"


def choose(rows: list[tuple], reading: str, rejected: frozenset[str] = frozenset()) -> tuple[str, str] | None:
    """
    The source and file of a word's best recording, from its (source, reading, display,
    file) rows. `rejected` holds the names of recordings not to use.
    """
    wanted = spoken(reading)
    ranked = sorted((r for r in rows if r[0] in SOURCES), key=lambda r: SOURCES.index(r[0]))
    usable = [r for r in ranked if audio_name(r[0], r[3]) not in rejected]
    for source, filed, display, file in usable:
        if filed and spoken(filed) == wanted and spoken(display or "") in ("", wanted):
            return source, file
    if all(spoken(filed) == wanted for _, filed, _, _ in ranked if filed):
        return next(((source, file) for source, filed, _, file in usable if not filed), None)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Give each vocab word its recording from Anki's Local Audio Server add-on.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--local-audio", type=Path, required=True, help="The add-on's user_files folder")
    parser.add_argument("--media-dir", type=Path, default=Path("data/media"))
    parser.add_argument("--reject", type=Path, default=None, help="JSON list of recordings not to use, by their names in --media-dir")
    args = parser.parse_args()
    rejected = frozenset(json.loads(args.reject.read_text(encoding="utf-8"))) if args.reject else frozenset()

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    args.media_dir.mkdir(parents=True, exist_ok=True)
    # Immutable: the database is read without a lock, and nothing is written beside it.
    db = sqlite3.connect((args.local_audio / "entries.db").resolve().as_uri() + "?immutable=1", uri=True)
    used: Counter[str] = Counter()
    without = []
    for item in curriculum["items"]:
        if item["kind"] != "vocab":
            continue
        rows = db.execute("SELECT source, reading, display, file FROM entries WHERE expression = ? ORDER BY id", (item["expr"],)).fetchall()
        best = choose(rows, item["primary_reading"], rejected)
        item["expression_audio"] = ""
        if best is None:
            without.append(item["expr"])
            continue
        source, file = best
        name = audio_name(source, file)
        if not (args.media_dir / name).exists():
            shutil.copyfile(args.local_audio / f"{source}_files" / file.replace("\\", "/"), args.media_dir / name)
        item["expression_audio"] = f"[sound:{name}]"
        used[source] += 1
    db.close()
    count_fields(curriculum)
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{sum(used.values())} of {sum(used.values()) + len(without)} words have a recording")
    for source in SOURCES:
        print(f"  {source}: {used[source]}")
    print(f"{len(without)} without one: {'、'.join(without)}")


if __name__ == "__main__":
    main()
