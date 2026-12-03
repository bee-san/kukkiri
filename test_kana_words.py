#!/usr/bin/env python3
"""Unit tests for tools/kana_words.py: which kana words in a card's sentence get a row, and what meaning."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from kana_cards import add_kana_cards
from kana_words import KanaCounter, add_kana_words, best_entry, meaning


def tok(surface: str, start: int, pos: str, pos2: str = "*", base: str = "", form: str = "*") -> dict:
    return {"surface": surface, "start": start, "end": start + len(surface), "pos": pos, "pos2": pos2,
            "pos3": "*", "form": form, "base": base or surface}


def entry(kanji: list[str], pos: str, gloss: str, kana: bool = True, common: int = 0, jiten: int = 100) -> dict:
    return {"senses": [{"pos": [pos], "gloss": gloss, "kana": kana}], "common": common, "kanji": kanji, "jiten": jiten}


BY_KANA = {
    "それ": [entry(["其れ"], "pronoun", "that; it")],
    "きっと": [entry([], "adverb (fukushi)", "surely")],
    "わる": [entry(["割る"], "Godan verb", "to divide")],
    "する": [entry(["刷る"], "Godan verb", "to print", kana=False), entry(["為る"], "suru verb", "to do")],
    "わかる": [entry(["分かる"], "Godan verb", "to understand")],
    "そう": [entry(["層"], "noun (common)", "layer", kana=False), entry(["然う"], "adverb (fukushi)", "so")],
    "いる": [entry(["要る"], "Godan verb", "to be needed", common=1), entry(["居る"], "Ichidan verb", "to be")],
    "そこ": [entry(["底"], "noun (common)", "bottom", kana=False), entry(["其処"], "pronoun", "there", common=1)],
    "とる": [entry(["撮る"], "Godan verb", "to take (a photo)", jiten=900), entry(["取る"], "Godan verb", "to take", jiten=90)],
    "げーむ": [entry([], "noun (common)", "game")],
    "うそ": [entry(["嘘"], "noun (common)", "lie")],
}


def card(expr: str, sentence: str, **fields) -> dict:
    return {"kind": "vocab", "expr": expr, "sentence": sentence, **fields}


TOKENS = {
    # あの人とはそれっきりなんだ: とは, っきり and なんだ have grammar rows, so only それ is left
    "あの人とはそれっきりなんだ": [
        tok("あの", 0, "連体詞"), tok("人", 2, "名詞", "一般"), tok("と", 3, "助詞"), tok("は", 4, "助詞"),
        tok("それ", 5, "名詞", "代名詞"), tok("っきり", 7, "名詞", "非自立"), tok("な", 10, "助動詞", base="だ"),
        tok("ん", 11, "名詞", "非自立"), tok("だ", 12, "助動詞"),
    ],
    # ああ、そ、そう見た: an interjection and a stutter aren't words; そう isn't 層, though 層 is taught
    "ああ、そ、そう見た": [
        tok("ああ", 0, "感動詞"), tok("、", 2, "記号"), tok("そ", 3, "名詞", "特殊"), tok("、", 4, "記号"),
        tok("そう", 5, "副詞", "一般"), tok("見", 7, "動詞", "自立", "見る"), tok("た", 8, "助動詞"),
    ],
    # わかった、した: わかる is 分かる, taught; し with た after it is する
    "わかった、した": [
        tok("わかっ", 0, "動詞", "自立", "わかる", "連用タ接続"), tok("た", 3, "助動詞"), tok("、", 4, "記号"),
        tok("し", 5, "動詞", "自立", "する", "連用形"), tok("た", 6, "助動詞"),
    ],
    # うっ、きっとわるもの: a cry isn't a verb cut short, and わる and もの are わるもの, which a hand row explains
    "うっ、きっとわるもの": [
        tok("うっ", 0, "動詞", "自立", "うつ", "連用タ接続"), tok("、", 2, "記号"), tok("きっと", 3, "副詞", "一般"),
        tok("わる", 6, "動詞", "自立"), tok("もの", 8, "名詞", "非自立"),
    ],
}

curriculum = {"items": [
    {"kind": "kanji", "kanji": "人"},
    card("あの人", "<b>あの人</b>とはそれっきりなんだ", sentence_grammar=[
        {"start": 3, "end": 5}, {"start": 7, "end": 10}, {"start": 10, "end": 13}]),
    card("層", ""),
    card("見る", "ああ、そ、そう<b>見た</b>"),
    card("分かる", ""),
    card("口", "わかった、した"),
    card("目", "うっ、きっとわるもの", sentence_words=[["わるもの", "", "bad guy"]]),
]}
counts = add_kana_words(curriculum, lambda text: TOKENS[text], BY_KANA)
rows = {x["expr"]: x.get("sentence_words") for x in curriculum["items"] if x["kind"] == "vocab"}

# 1. Grammar, the card's own word, interjections and stutters get no row; それ does
assert rows["あの人"] == [["それ", "", "that; it"]], rows["あの人"]
assert rows["見る"] == [["そう", "", "so"]], rows["見る"]

# 2. A kana spelling of a word taught already gets none, a verb's し does
assert rows["口"] == [["する", "", "to do"]], rows["口"]

# 3. Hand rows come first, and a word they explain isn't cut up into more
assert rows["目"] == [["わるもの", "", "bad guy"], ["きっと", "", "surely"]], rows["目"]
assert counts == {"cards": 4, "rows": 4, "no meaning": 0}, counts

# 4. The meaning is the basic word's (居る, not 要る), of the kind IPADIC found (其処 the pronoun, not 底),
#    and the one Jiten has most often (取る, not 撮る)
assert meaning("いる", tok("いる", 0, "動詞", "自立"), BY_KANA) == ("to be", ["居る"])
assert meaning("そこ", tok("そこ", 0, "名詞", "代名詞"), BY_KANA) == ("there", ["其処"])
assert meaning("とる", tok("とる", 0, "動詞", "自立"), BY_KANA) == ("to take", ["取る"])
# A word with a hand-set meaning takes that meaning's entry, for its card's glossary and kanji: とこ
# is 所, not 床 "bed", and よし "all right" is the entry written only in kana, not 縦し "even if"
by_sound = {"とこ": [entry(["床"], "noun (common)", "bed", common=0), entry(["所"], "noun (common)", "place", common=2)],
            "よし": [entry(["縦し"], "adverb (fukushi)", "even if"), entry([], "interjection (kandoushi)", "all right", common=2)]}
assert best_entry("とこ", tok("とこ", 0, "名詞", "一般"), by_sound)[0]["kanji"] == ["所"]
assert meaning("とこ", tok("とこ", 0, "名詞", "一般"), by_sound) == ("place (ところ)", ["所"])
assert best_entry("よし", tok("よし", 0, "副詞", "一般"), by_sound)[1]["gloss"] == "all right"

# 5. Counting a line's kana words for i+1: a kana spelling is its deck word (わかる is 分かる) when the
#    deck reads it so, a word never taught is itself, and loanwords, misreadings and words JMdict lacks
#    don't count. そこ isn't 其処 when the deck reads 其処 another way
counter = KanaCounter(BY_KANA, {"分かる": "わかる", "それ": "それ", "其処": "そっこ"})
line = [tok("それ", 0, "名詞", "代名詞"), tok("わかる", 2, "動詞", "自立"), tok("きっと", 5, "副詞", "一般"),
        tok("ゲーム", 8, "名詞", "一般"), tok("がん", 11, "名詞", "一般"), tok("ほげ", 13, "名詞", "一般"),
        tok("そこ", 15, "名詞", "代名詞"), tok("ウソ", 17, "名詞", "一般")]
assert counter.words(line, []) == ["それ", "分かる", "きっと", "そこ"], counter.words(line, [])
assert counter.words(line, [(0, 2)]) == ["分かる", "きっと", "そこ"]
#    A word in katakana counts only as a deck word written so
assert KanaCounter(BY_KANA, {"嘘": "うそ"}).words([tok("ウソ", 0, "名詞", "一般")], []) == ["嘘"]

# 6. A kana word with a card of its own gets no row once taught
taught = {"items": [card("それ", ""), card("口", "あの人とはそれっきりなんだ")]}
TOKENS_KANA = {"あの人とはそれっきりなんだ": TOKENS["あの人とはそれっきりなんだ"]}
add_kana_words(taught, lambda text: TOKENS_KANA[text], BY_KANA)
assert "sentence_words" not in taught["items"][1]

# 7. A kana card goes after as many deck words, in deck order, as Jiten has commoner than it
deck = {"items": [{"kind": "kanji", "kanji": "人", "level": 1}, {**card("人", ""), "level": 1, "jiten_rank": 50},
                  {"kind": "kanji", "kanji": "見", "level": 2}, {**card("見る", ""), "level": 2, "jiten_rank": 30}]}
add_kana_cards(deck, [{"expr": "する", "jiten_rank": 10}, {"expr": "それ", "jiten_rank": 40}, {"expr": "もう", "jiten_rank": 90}])
assert [(x.get("expr") or x["kanji"], x["level"]) for x in deck["items"]] == [
    ("人", 1), ("する", 1), ("人", 1), ("それ", 1), ("見", 2), ("見る", 2), ("もう", 2)], deck["items"]

# 8. Sudachi's second reading finds what IPADIC misreads: すっげえ is 凄い, not する; ごめん is 御免.
#    The card's own word, interjections (ありがとう) and the そう of 良さそう don't count
from kana_words import SudachiWords  # noqa: E402

BY_KANA["ごめん"] = [entry(["御免"], "noun (common)", "pardon")]
second = SudachiWords(KanaCounter(BY_KANA, {"凄い": "すごい", "御免": "ごめん", "分かる": "わかる"}))
assert second.words("よく分かんねえけど すっげえ！", []) == ["凄い"], second.words("よく分かんねえけど すっげえ！", [])
assert second.words("遅くなってごめんな", []) == ["御免"], second.words("遅くなってごめんな", [])
assert second.words("ありがとう 良さそうだ", []) == []
assert second.words("すっげえ", [(0, 4)]) == []

# 9. A kana word inside another isn't one: まず in マズい, する in かまして (かます). 泣きやむ's やむ is
assert not second.whole("うっ… マズい！", 4, 6) and not second.whole("さあ かましてやれ！", 5, 7)
assert second.whole("まず こうして", 0, 2) and second.whole("泣きやまない", 2, 4)

print("ALL KANA WORD TESTS PASSED!")
