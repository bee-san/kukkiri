#!/usr/bin/env python3
"""
Adds cards for the kana words the Telly lines use most (する, それ, もう) to a curriculum,
for a deck whose i+1 counts kana words as Manabi's does.

A word gets a card when it's said in at least `--min-lines` of the candidate lines and is
among Jiten's `--max-rank` commonest words. Words `tools/kana_words.py` doesn't count are
left out: grammar, interjections, loanwords, names and kana spellings of deck words.

Each card goes where its Jiten rank puts it among the deck's words: after as many of them,
in deck order, as are commoner than it. It has no kanji, so nothing holds it back.

Needs `fugashi` and `ipadic`, as `tools/telly_candidates.py` does.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from bisect import bisect_left
from collections import Counter
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kana_words import KanaCounter, best_entry, kana_words, load_kana_meanings, meaning
from kukkiri.jp import kata_to_hira, strip_html
from kukkiri.paths import JITEN_CSV


def kana_card(word: str, token: dict, by_kana: dict[str, list[dict]], rank: int) -> dict:
    entry, _ = best_entry(word, token, by_kana)
    senses = [s["gloss"] for s in entry["senses"]]
    main_def, _ = meaning(word, token, by_kana)
    return {
        "kind": "vocab",
        "expr": word,
        "furigana": word,
        "primary_reading": word,
        "accepted_readings": [word],
        "main_def": main_def,
        "glossary": "<br>".join(f"{n}. {g}" for n, g in enumerate(senses, 1)),
        "kanji": [],
        "unlock_kanji": "",
        "jiten_rank": rank,
        "in_manabi": False,
        "kana_word": True,
        "notes": "",
    }


def add_kana_cards(curriculum: dict, cards: list[dict]) -> None:
    """Puts each card after as many deck words, in deck order, as Jiten has commoner than it."""
    items = curriculum["items"]
    vocab_at = [i for i, x in enumerate(items) if x["kind"] == "vocab"]
    ranks = sorted(x.get("jiten_rank") or sys.maxsize for x in items if x["kind"] == "vocab")
    after: dict[int, list[dict]] = {}
    for card in sorted(cards, key=lambda c: c["jiten_rank"]):
        n = bisect_left(ranks, card["jiten_rank"])
        at = vocab_at[n - 1] if n else vocab_at[0] - 1
        card["level"] = items[at]["level"]
        after.setdefault(at, []).append(card)
    out = []
    for i, item in enumerate(items):
        out.append(item)
        out.extend(after.get(i, []))
    curriculum["items"] = out


def main() -> None:
    parser = argparse.ArgumentParser(description="Add cards for the commonest kana words to a curriculum.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum.json"))
    parser.add_argument("--sentences", type=Path, nargs="+", default=[Path("data/i1_candidates.jsonl")], help="Candidate files whose lines are counted")
    parser.add_argument("--out", type=Path, default=Path("build/curriculum_kana.json"))
    parser.add_argument("--min-lines", type=int, default=10, help="Lines a word must be said in")
    parser.add_argument("--max-rank", type=int, default=10000, help="Jiten rank a word must be within")
    args = parser.parse_args()

    from telly_candidates import Reader

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    deck = {x["expr"]: x["primary_reading"] for x in curriculum["items"] if x["kind"] == "vocab"}
    by_kana = load_kana_meanings()
    counter = KanaCounter(by_kana, deck)
    reader = Reader()
    lines: Counter[str] = Counter()
    tokens_of: dict[str, dict] = {}
    seen: set[str] = set()
    for path in args.sentences:
        for raw in path.read_text(encoding="utf-8").splitlines():
            text = strip_html(json.loads(raw)["Sentence"])
            if text in seen:
                continue
            seen.add(text)
            tokens = reader.tokens(text)
            for word in set(counter.words(tokens, [])) - deck.keys():
                lines[word] += 1
                if word not in tokens_of:
                    tokens_of[word] = next(t for w, t in kana_words(tokens, []) if word in (w, kata_to_hira(w)))

    jiten: dict[str, int] = {}
    with JITEN_CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            jiten.setdefault(kata_to_hira(row["Word"]), int(row["Rank"]))
    cards = [
        kana_card(word, tokens_of[word], by_kana, jiten[word])
        for word, n in lines.items()
        if n >= args.min_lines and jiten.get(word, sys.maxsize) <= args.max_rank
    ]
    add_kana_cards(curriculum, cards)
    args.out.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"Added {len(cards)} kana words from {len(seen)} lines to {args.out}")


if __name__ == "__main__":
    main()
