#!/usr/bin/env python3
"""Unit tests for tools/grammar_notes.py: which pieces of a sentence's grammar get a note."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from grammar_notes import grammar_pieces, inside, uncovered


def line(*parts: tuple) -> list[dict]:
    """Tokens from (surface, base, pos, form), one after another."""
    out, at = [], 0
    for surface, base, pos, form in parts:
        out.append({"surface": surface, "start": at, "end": at + len(surface), "base": base, "normal": base,
                    "reading": surface, "pos": (pos[0], pos[1], "*", "*", "*", form)})
        at += len(surface)
    return out


VERB, HELPER, AUX = ("動詞", "一般"), ("動詞", "非自立可能"), ("助動詞", "*")
names = lambda pieces: [(p["surface"], p["expression"]) for p in pieces]  # noqa: E731

# 1. Every ending gets a note, but not the card's word, nor a word the deck has taught (する)
tokens = line(("し", "する", HELPER, "連用形"), ("たく", "たい", AUX, "連用形"), ("なっ", "なる", HELPER, "連用形"),
              ("ちゃっ", "ちゃう", AUX, "連用形"), ("た", "た", AUX, "終止形"))
assert names(grammar_pieces(tokens, [(3, 5)], "なる", {"する"})) == [("たく", "たい"), ("ちゃっ", "ちゃう"), ("た", "た")]

# 2. A helper verb after て is one piece with it, and its imperative is named
tokens = line(("かまし", "かます", VERB, "連用形"), ("て", "て", ("助詞", "接続助詞"), "*"), ("やれ", "やる", HELPER, "命令形"))
assert names(grammar_pieces(tokens, [(0, 3)], "かます", set())) == [("てやれ", "てやる（命令形）")]

# ...but the particle で before a helper verb is a particle of its own: 一人で行く
tokens = line(("一人", "一人", ("名詞", "普通名詞"), "*"), ("で", "で", ("助詞", "格助詞"), "*"), ("行く", "行く", HELPER, "終止形"))
assert names(grammar_pieces(tokens, [], "", {"一人", "行く"})) == [("で", "で")]

# 3. The card's word is left out, but not its endings, nor a prefix before it
tokens = line(("ご", "ご", ("接頭辞", "*"), "*"), ("理解", "理解", ("名詞", "普通名詞"), "*"),
              ("いただけ", "いただける", HELPER, "連用形"), ("まし", "ます", AUX, "連用形"), ("た", "た", AUX, "終止形"))
assert names(grammar_pieces(tokens, [(3, 10)], "いただける", {"理解"})) == [("ご", "ご"), ("まし", "ます"), ("た", "た")]

# 4. A grammar noun gets a note until the deck teaches it as a word
tokens = line(("はず", "はず", ("名詞", "普通名詞"), "*"), ("だ", "だ", AUX, "終止形"))
assert names(grammar_pieces(tokens, [], "", set())) == [("はず", "はず"), ("だ", "だ")]
assert names(grammar_pieces(tokens, [], "", {"はず"})) == [("だ", "だ")]

# 5. What an existing note explains is left out, and a piece it explains in part keeps the rest
piece = {"start": 2, "end": 6, "surface": "てしまう", "expression": "てしまう"}
assert uncovered([piece], [{"start": 0, "end": 3}]) == [piece | {"start": 3, "end": 6, "surface": "しまう"}]
assert uncovered([piece], [{"start": 2, "end": 6}]) == []

# 6. A piece is told the taught kana words it is part of, where they start and end on word
#    boundaries: the から of これから, once これから is taught
tokens = line(("朝ご飯", "朝ご飯", ("名詞", "普通名詞"), "*"), ("は", "は", ("助詞", "係助詞"), "*"),
              ("これ", "これ", ("代名詞", "*"), "*"), ("から", "から", ("助詞", "格助詞"), "*"))
kara = {"start": 6, "end": 8}
assert inside(kara, "朝ご飯はこれから", tokens, {"これから"}) == ["これから"]
assert inside(kara, "朝ご飯はこれから", tokens, set()) == []
# …but not a word that only shows up across a word's middle: the はこ of はこれ
assert inside({"start": 3, "end": 4}, "朝ご飯はこれから", tokens, {"はこ"}) == []

print("ALL GRAMMAR NOTE TESTS PASSED!")
