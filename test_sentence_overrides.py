#!/usr/bin/env python3
"""Unit tests for tools/sentence_overrides.py: what a replaced sentence takes with it, and when an addition is skipped."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from sentence_overrides import apply_overrides, override_candidates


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

# 3. With if_kept, an override goes back only on a card that kept its sentence; the rest keep their picture
kept = {"items": [card("人", sentence="new"), card("口", sentence="other"), card("目", sentence="kept")]}
counts = apply_overrides(kept, {
    "人": {"fields": {"sentence": "new", "sentence_words": words, "picture": "p1"}},
    "口": {"fields": {"sentence": "hand", "sentence_translation": "Hand.", "picture": "p2"}},
    "目": {"if_sentence": "gone", "fields": {"sentence_translation": "Gone.", "picture": "p3"}},
}, if_kept=True)
assert kept["items"] == [card("人", sentence="new", sentence_words=words, picture="p1"),
                         card("口", sentence="other", picture="p2"), card("目", sentence="kept", picture="p3")]
assert counts == {"replaced": 1, "added to": 0, "skipped": 2}

# 4. A hand-chosen sentence is a candidate, with the words of the candidate for the same word it came
#    from, and not those of another word's, which can split this one up (反射的 in 反射的に)
hand = {"人": {"fields": {"sentence": "<b>人</b>を見る", "sentence_audio": "[sound:a.opus]"}},
        "見る": {"fields": {"sentence": "人を<b>見る</b>"}}, "口": {"if_sentence": "x", "fields": {}}}
rows = override_candidates(hand, [{"Expression": "見る", "Sentence": "人を<b>見る</b>", "Words": ["見る", "人"]}])
assert rows == [
    {"Expression": "人", "Sentence": "<b>人</b>を見る", "SentenceFurigana": "", "SentenceAudio": "[sound:a.opus]",
     "SentenceTranslation": "", "Picture": ""},
    {"Expression": "見る", "Sentence": "人を<b>見る</b>", "SentenceFurigana": "", "SentenceAudio": "",
     "SentenceTranslation": "", "Picture": "", "Words": ["見る", "人"]},
], rows

print("ALL SENTENCE OVERRIDE TESTS PASSED!")
