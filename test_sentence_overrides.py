#!/usr/bin/env python3
"""Unit tests for tools/sentence_overrides.py: what a replaced sentence takes with it, and when an addition is skipped."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from sentence_overrides import apply_overrides


def card(expr: str, **fields) -> dict:
    return {"kind": "vocab", "expr": expr, "expression_audio": f"[sound:{expr}.mp3]", **fields}


curriculum = {"items": [
    {"kind": "kanji", "kanji": "人"},
    card("人", sentence="old", sentence_audio="[sound:old.opus]", sentence_grammar=[{"surface": "だ"}], picture="old.avif"),
    card("口", sentence="same"),
    card("目", sentence="changed since"),
    card("手", sentence="untouched"),
]}
words = [["ほどける", "", "to come apart"]]
counts = apply_overrides(curriculum, {
    "人": {"fields": {"sentence": "new", "sentence_audio": "[sound:new.opus]"}},
    "口": {"if_sentence": "same", "fields": {"sentence_words": words}},
    "目": {"if_sentence": "before", "fields": {"sentence_words": words}},
})
_, hito, kuchi, me, te = curriculum["items"]

# 1. A replaced sentence takes its audio, grammar and picture with it, but not the word's own audio
assert hito == card("人", sentence="new", sentence_audio="[sound:new.opus]")

# 2. An addition goes on the sentence it was written for, and on no other
assert kuchi == card("口", sentence="same", sentence_words=words)
assert me == card("目", sentence="changed since")
assert te == card("手", sentence="untouched")
assert counts == {"replaced": 1, "added to": 1, "skipped": 1}

print("ALL SENTENCE OVERRIDE TESTS PASSED!")
