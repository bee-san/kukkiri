#!/usr/bin/env python3
"""Unit tests for tools/apply_i1_sentences.py: which sentence a word gets, and when a word is held back."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from apply_i1_sentences import KANJI_RE, apply_i1_sentences, deck_lemma, lost_in_grammar
from telly_candidates import find_in_tokens, furigana_segments, left_out_words


def kanji(char: str, level: int) -> dict:
    return {"kind": "kanji", "kanji": char, "level": level}


def vocab(expr: str, level: int) -> dict:
    return {"kind": "vocab", "expr": expr, "level": level, "kanji": KANJI_RE.findall(expr)}


def cand(expr: str, sentence: str, *words: str) -> dict:
    return {"Expression": expr, "Sentence": sentence, "Words": [expr, *words]}


# Three levels, each one wave: its kanji, then the words they unlock.
CURRICULUM = {
    "items": [
        kanji("人", 1), kanji("見", 1), vocab("人", 1), vocab("見る", 1),
        kanji("言", 2), kanji("前", 2), vocab("言う", 2), vocab("前", 2),
        kanji("話", 3), vocab("話す", 3),
    ]
}


def run(candidates: list[dict], **options) -> tuple[list[dict], dict]:
    by_expr: dict[str, list[dict]] = {}
    for c in candidates:
        by_expr.setdefault(c["Expression"], []).append(c)
    out, stats = apply_i1_sentences(CURRICULUM, by_expr, **options)
    return [x for x in out["items"] if x["kind"] == "vocab"], stats


def order(words: list[dict]) -> list[str]:
    return [w["expr"] for w in words]


# 1. The sentence whose other words are known wins, whichever comes first
words, stats = run([cand("見る", "宇宙船を<b>見る</b>", "宇宙船"), cand("見る", "人を<b>見る</b>", "人")])
assert words[1]["sentence"] == "人を<b>見る</b>"
assert stats["strict_i1_full"] == 1 and stats["with_sentence"] == 1

# 2. Words in kana are known, and a potential form is its verb: 言える is 言う
assert deck_lemma("言える", {"言う"}) == "言う" and deck_lemma("見える", {"見る"}) is None
words, stats = run([cand("前", "<b>前</b>にそう言えた", "言える", "そう")])
assert stats["strict_i1_full"] == 1 and order(words) == ["人", "見る", "言う", "前"] + ["話す"]

# 3. A word whose sentence waits on a later word is held back until that word, and takes its level
words, stats = run([cand("人", "<b>人</b>の前", "前")])
assert order(words) == ["見る", "言う", "前", "人", "話す"]
assert words[3]["level"] == 2 and stats["deferred"] == 1 and stats["strict_i1_full"] == 1

# 4. ...but never for longer than it's allowed
words, stats = run([cand("人", "<b>人</b>と話す", "話す")], max_defer_levels=1)
assert order(words)[0] == "人" and stats["deferred"] == 0 and stats["strict_i1_full"] == 0
words, stats = run([cand("人", "<b>人</b>の前", "前")], reorder_vocab=False)
assert order(words)[0] == "人" and stats["deferred"] == 0 and stats["with_sentence"] == 1 and stats["strict_i1_kanji"] == 0

# 5. Nor for a sentence that can never be i+1: 宇宙船 isn't in the deck
words, stats = run([cand("人", "宇宙船の<b>人</b>", "宇宙船")])
assert order(words)[0] == "人" and words[0]["sentence"] and stats["deferred"] == 0

# 6. Two words don't share a sentence when one of them has another just as good
shared = "<b>人</b>を<b>見る</b>"
words, _ = run([cand("人", shared), cand("見る", shared, "人"), cand("見る", "人が<b>見る</b>もの", "人")])
assert words[0]["sentence"] == shared and words[1]["sentence"] == "人が<b>見る</b>もの"

# 7. Every word still comes after its kanji
seen: set[str] = set()
out, _ = apply_i1_sentences(CURRICULUM, {"人": [cand("人", "<b>人</b>の前", "前")]})
for item in out["items"]:
    if item["kind"] == "kanji":
        seen.add(item["kanji"])
    else:
        assert seen.issuperset(item["kanji"]), item["expr"]


# 8. A word Telly keeps no headword for still has to be taught. A number or a person's name doesn't,
#    and a longer deck word counts as itself: 何人 isn't 何 and 人
def token(surface: str, start: int, base: str = "", pos2: str = "一般", pos3: str = "*") -> dict:
    return {"surface": surface, "start": start, "end": start + len(surface), "base": base or surface, "pos2": pos2, "pos3": pos3}


line = [token("何", 0, pos2="代名詞"), token("を", 1), token("言っ", 2, "言う"), token("た", 4)]
assert left_out_words(line, [("言う", 2, 5)], [("言う", 2, 5)]) == [("何", 0, 1)]
assert left_out_words([token("二", 0, pos2="数"), token("山田", 1, pos3="人名"), token("は", 3)], [], []) == []
assert left_out_words([token("何", 0), token("人", 1, pos2="接尾")], [], [("何人", 0, 2), ("何", 0, 1)]) == [("何人", 0, 2)]


# 9. 何 is read なん before だ, で, と, の and the like, whatever IPADIC says, and なに before the rest
def read(surface: str, start: int, reading: str = "") -> dict:
    return {"surface": surface, "start": start, "end": start + len(surface), "reading": reading}


for said, rest in (("なん", "の"), ("なん", "です"), ("なん", "なの"), ("なに", "を"), ("なに", "って"), ("なに", "")):
    tokens = [read("何", 0, "なに")] + ([read(rest, 1)] if rest else [])
    assert furigana_segments("何" + rest, tokens, [], None)[0] == (0, "何", said), rest

# 10. With kana words counting, a kana word the deck hasn't taught yet holds a sentence back:
#     そう waits for its card, and a word never taught (ぴったり) keeps it from being strict
KANA = {"items": CURRICULUM["items"][:6] + [vocab("そう", 2)] + CURRICULUM["items"][6:]}
said = {"<b>見る</b>のはそう": ["そう"], "人を<b>見る</b>": [], "ぴったり<b>人</b>": ["ぴったり"]}
out, stats = apply_i1_sentences(
    KANA, {"見る": [cand("見る", "<b>見る</b>のはそう")], "人": [cand("人", "ぴったり<b>人</b>")]},
    kana_words_of=said.get,
)
words = [x for x in out["items"] if x["kind"] == "vocab"]
assert order(words) == ["人", "そう", "言う", "前", "見る", "話す"], order(words)
assert words[4]["level"] == 2 and stats["deferred"] == 1 and stats["strict_i1_full"] == 1

# 11. A sentence where the word is only part of a set pattern loses to one that shows what it means:
#     ならない in しなきゃならない is "must", not "become". Endings after the word, a pattern made from
#     the word, and a pattern with a gap in it don't count
def point(expression: str, start: int, end: int) -> dict:
    return {"expression": expression, "start": start, "end": end, "surface": "", "level": "N5", "gloss": "", "url": ""}


class Grammar:
    points = {"しなきゃ<b>ならない</b>": [point("なければならない", 1, 8)]}

    def analyze_sentence(self, sentence_html: str, target_expr: str = "") -> list[dict]:
        return self.points.get(sentence_html, [])

    def match_vocab_grammar(self, expr: str, reading: str = "") -> None:
        return None


assert lost_in_grammar("しなきゃ<b>ならない</b>", "なる", "なる", [point("なければならない", 1, 8)])
assert not lost_in_grammar("<b>話して</b>る", "話す", "はなす", [point("てる", 2, 4)])
assert not lost_in_grammar("<b>ついで</b>に", "ついで", "ついで", [point("ついでに", 0, 4)])
assert not lost_in_grammar("川に<b>沿って</b>", "沿う", "そう", [point("に沿って", 1, 5)])
assert not lost_in_grammar("なかなか<b>外れ</b>ない", "外れる", "はずれる", [point("なかなか〜ない", 0, 8)])
BECOME = {
    "items": [
        x | {"primary_reading": x["expr"]} if x["kind"] == "vocab" else x
        for x in CURRICULUM["items"][:4] + [vocab("なる", 1)] + CURRICULUM["items"][4:]
    ]
}
must, become = cand("なる", "しなきゃ<b>ならない</b>"), cand("なる", "人に<b>なる</b>", "人")
out, _ = apply_i1_sentences(BECOME, {"なる": [must, become]}, grammar_matcher=Grammar())
assert [x["sentence"] for x in out["items"] if x.get("expr") == "なる"] == ["人に<b>なる</b>"]
out, _ = apply_i1_sentences(BECOME, {"なる": [must, become]})
assert [x["sentence"] for x in out["items"] if x.get("expr") == "なる"] == ["しなきゃ<b>ならない</b>"]

# The coverage stats are counted from the cards, so a tool that adds audio later can recount them
from kukkiri.stats import count_fields  # noqa: E402

curr = {"items": [kanji("日", 1), vocab("日", 1) | {"sentence": "<b>日</b>だ", "expression_audio": "[sound:a.opus]"},
                  vocab("日本", 1) | {"sentence": "", "expression_audio": ""}],
        "sentence_stats": {"with_expression_audio": 0, "deferred": 3}}
count_fields(curr)
assert curr["sentence_stats"] == {"with_expression_audio": 1, "deferred": 3, "total_vocab": 2, "with_sentence": 1,
                                      "with_sentence_audio": 0, "with_picture": 0, "with_sentence_grammar": 0,
                                      "avg_sentence_length": 2.0}

# 12. A word's highlight takes its endings, not what's said after the clause: 込んだ and
#     見ませんでした, but not the だ of 終わりだ, the です of 可愛いです or the じゃん of 嫌がってたじゃん
def ipadic(*parts: tuple[str, str, str, str]) -> list[dict]:
    out, at = [], 0
    for surface, pos, base, form in parts:
        out.append({"surface": surface, "start": at, "end": at + len(surface), "pos": pos, "pos2": "自立" if pos != "助動詞" else "*",
                    "pos3": "*", "base": base, "form": form})
        at += len(surface)
    return out


AUX = "助動詞"
for parts, expr, end in (
    ([("込ん", "動詞", "込む", "連用タ接続"), ("だ", AUX, "だ", "基本形"), ("です", AUX, "です", "基本形")], "込む", 3),
    ([("見", "動詞", "見る", "連用形"), ("ませ", AUX, "ます", "未然形"), ("ん", AUX, "ん", "基本形"), ("でし", AUX, "です", "連用形"), ("た", AUX, "た", "基本形")], "見る", 7),
    ([("終わり", "動詞", "終わる", "連用形"), ("だ", AUX, "だ", "基本形")], "終わる", 3),
    ([("可愛い", "形容詞", "可愛い", "基本形"), ("です", AUX, "です", "基本形")], "可愛い", 3),
    ([("嫌がっ", "動詞", "嫌がる", "連用タ接続"), ("た", AUX, "た", "基本形"), ("じゃん", AUX, "じゃん", "基本形")], "嫌がる", 4),
):
    assert (expr, 0, end) in find_in_tokens(ipadic(*parts), {expr}, 9), (expr, find_in_tokens(ipadic(*parts), {expr}, 9))

# Nadeshiko keeps the な of 天才的な in the word's token; the past だ of 込んだ is the verb's
from nadeshiko_candidates import find_word  # noqa: E402

assert find_word([{"s": "天才的な", "d": "天才的", "b": 0, "e": 4}], "天才的") == (0, 3)
assert find_word([{"s": "込んだ", "d": "込む", "b": 0, "e": 3}], "込む") == (0, 3)

print("ALL i+1 SENTENCE MATCHER TESTS PASSED!")
