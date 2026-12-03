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

For a deck whose sentences are chosen again (`apply_i1_sentences.py --count-kana`),
`--write-candidates` gives the hand-chosen sentences to the matcher as candidates, first
among equals, and `--if-kept` then puts an override back only on a card that kept its
sentence. Every card keeps its picture, which belongs to the card, not to the sentence.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from kukkiri.jp import strip_html
from kukkiri.stats import count_fields

# What belongs to a card's sentence, and goes when its sentence does.
SENTENCE_FIELDS = (
    "sentence", "sentence_furigana", "sentence_audio", "sentence_translation",
    "sentence_grammar", "sentence_words", "picture",
)


def apply_overrides(curriculum: dict, overrides: dict[str, dict], if_kept: bool = False) -> dict[str, int]:
    """Changes `curriculum` in place, and says how many words got what. With `if_kept`, a whole
    sentence goes back only where the card has it still; elsewhere only its picture does."""
    counts = {"replaced": 0, "added to": 0, "skipped": 0}
    for item in curriculum["items"]:
        override = overrides.get(item["expr"]) if item["kind"] == "vocab" else None
        if override is None:
            continue
        fields = override["fields"]
        if if_kept and item.get("sentence") != fields.get("sentence", override.get("if_sentence")):
            if "picture" in fields:
                item["picture"] = fields["picture"]
            counts["skipped"] += 1
            continue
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


def override_candidates(overrides: dict[str, dict], candidates: list[dict]) -> list[dict]:
    """The hand-chosen sentences as candidates for `apply_i1_sentences.py`, with the words of the
    candidate each was chosen from, where it was one. Only a candidate for the same word will do:
    one for another word can list pieces of this one (反射的 in 反射的に) as words of their own."""
    words = {(c["Expression"], strip_html(c["Sentence"])): c.get("Words") for c in candidates}
    out = []
    for expr, override in overrides.items():
        fields = override["fields"]
        if "sentence" not in fields:
            continue
        row = {
            "Expression": expr,
            "Sentence": fields["sentence"],
            "SentenceFurigana": fields.get("sentence_furigana", ""),
            "SentenceAudio": fields.get("sentence_audio", ""),
            "SentenceTranslation": fields.get("sentence_translation", ""),
            "Picture": fields.get("picture", ""),
        }
        if words.get((expr, strip_html(fields["sentence"]))):
            row["Words"] = words[expr, strip_html(fields["sentence"])]
        out.append(row)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Put hand-chosen sentences and word explanations over the matcher's.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--overrides", type=Path, nargs="+", default=[Path("data/i1_overrides.json")], help="One or more, put on in turn. As candidates, a later file's sentences come first")
    parser.add_argument("--if-kept", action="store_true", help="Put a whole sentence back only where the card kept it; elsewhere only its picture")
    parser.add_argument("--write-candidates", type=Path, default=None, help="Instead, write the hand-chosen sentences here as candidates")
    parser.add_argument("--sentences", type=Path, nargs="*", default=[], help="With --write-candidates: the candidate files whose words they take")
    args = parser.parse_args()

    files = [json.loads(path.read_text(encoding="utf-8")) for path in args.overrides]
    if args.write_candidates:
        candidates = [json.loads(line) for path in args.sentences for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        # A later file's sentences come first, so they win where the matcher finds two as good.
        rows = [row for overrides in reversed(files) for row in override_candidates(overrides, candidates)]
        args.write_candidates.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(f"Wrote {len(rows)} hand-chosen sentences, {sum('Words' in r for r in rows)} with their words, to {args.write_candidates}")
        return
    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    counts = {"replaced": 0, "added to": 0, "skipped": 0}
    for overrides in files:
        for what, n in apply_overrides(curriculum, overrides, if_kept=args.if_kept).items():
            counts[what] += n
    count_fields(curriculum)
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"{counts['replaced']} sentences replaced, {counts['added to']} added to")
    print(f"{counts['skipped']} skipped, because their card has another sentence now")


if __name__ == "__main__":
    main()
