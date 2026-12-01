#!/usr/bin/env python3
"""
Puts hand-chosen sentences, pictures and word explanations over what
`tools/apply_i1_sentences.py` chose.

`--overrides` is a JSON map of vocab words. Each has the `fields` to set, and is one of:
  - a whole sentence of its own (with `sentence` among its fields), which replaces the
    card's sentence and everything that goes with it; or
  - an addition to the card's sentence, such as `sentence_words` (the words in it the deck
    hasn't taught: `[word, reading, meaning]`). `if_sentence` is that sentence, and the
    addition is left out when the card no longer has it.

`tools/apply_i1_sentences.py` starts again from the plain curriculum, so run this after it.
Word audio is left as it is.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

# What belongs to a card's sentence, and goes when its sentence does.
SENTENCE_FIELDS = (
    "sentence", "sentence_furigana", "sentence_audio", "sentence_translation",
    "sentence_grammar", "sentence_words", "picture",
)


def apply_overrides(curriculum: dict, overrides: dict[str, dict]) -> dict[str, int]:
    """Changes `curriculum` in place, and says how many words got what."""
    counts = {"replaced": 0, "added to": 0, "skipped": 0}
    for item in curriculum["items"]:
        override = overrides.get(item["expr"]) if item["kind"] == "vocab" else None
        if override is None:
            continue
        fields = override["fields"]
        if "sentence" in fields:
            for field in SENTENCE_FIELDS:
                item.pop(field, None)
            counts["replaced"] += 1
        elif item.get("sentence") == override["if_sentence"]:
            counts["added to"] += 1
        else:
            counts["skipped"] += 1
            continue
        item.update(fields)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Put hand-chosen sentences and word explanations over the matcher's.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--overrides", type=Path, default=Path("data/i1_overrides.json"))
    args = parser.parse_args()

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    overrides = json.loads(args.overrides.read_text(encoding="utf-8"))
    counts = apply_overrides(curriculum, overrides)
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"{counts['replaced']} sentences replaced, {counts['added to']} added to")
    print(f"{counts['skipped']} additions skipped, because their card has another sentence now")


if __name__ == "__main__":
    main()
