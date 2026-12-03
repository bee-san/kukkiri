#!/usr/bin/env python3
"""
Explains the kana words in each card's sentence that the deck hasn't taught.

The deck teaches words written with kanji, so a sentence can use kana words a learner
hasn't met: それ, もう, する. Each gets a row under the sentence, `[word, "", meaning]`,
after the rows written by hand, so run this after `tools/sentence_overrides.py`.

Left out: grammar (particles, endings, こと and ん), interjections such as ああ and うん,
names, the card's own word, words a grammar row already explains (でも, だが), and kana
spellings of words the deck has taught by then (わかる after 分かる). Meanings come from
JMdict, from the sense that best fits the word (see `meaning`). Its entry's kanji spellings
say whether the deck has taught it: そう isn't 層, though they read alike.

Needs `fugashi` and `ipadic`, as `tools/telly_candidates.py` does.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from grammar_breakdown import target_spans
from kukkiri.jp import KANJI_RE, kata_to_hira, strip_html
from kukkiri.paths import JITEN_CSV, JMDICT_GZ_PATH
from personal_dicts import shorten_main_def
from telly_candidates import KANA_RE, is_ending

# Grammar, sounds and punctuation, not words to explain.
NOT_WORDS = {"助詞", "助動詞", "記号", "接頭詞", "感動詞", "フィラー", "その他"}
# What JMdict calls each kind of word IPADIC finds.
JMDICT_POS = {
    "名詞": ("noun",),
    "動詞": ("verb",),
    "形容詞": ("adjective (keiyoushi)",),
    "副詞": ("adverb",),
    "連体詞": ("pre-noun adjectival",),
    "接続詞": ("conjunction",),
}
# Nouns, by IPADIC's finer kind: そこ the pronoun isn't 底, いま the adverbial noun isn't 居間.
JMDICT_NOUN = {
    "代名詞": ("pronoun",),
    "副詞可能": ("adverbial noun", "adverb"),
    "形容動詞語幹": ("keiyodoshi",),
}
USUALLY_KANA = "word usually written using kana alone"
# Where JMdict's first sense isn't what the word means in speech, as FIRST_MEANING does for deck words.
KANA_MEANING = {
    "すごい": "amazing; great; terrible",
    "よし": "all right; good",
    "そりゃ": "that is (それは)",
    "そば": "near; beside",
    "もの": "thing",
    "わし": "I; me (said by older men)",
    "とこ": "place (ところ)",
    "つく": "to stick; to arrive; to come on (a light)",
    "まあ": "well; I guess; come now",
    "ちゃんと": "properly; perfectly",
    "いける": "can go; to be good (行ける)",
    "いかが": "how; how about",
    "どんどん": "rapidly; steadily; more and more",
    "やっぱ": "as expected (やっぱり)",
    "おかげ": "thanks to",
    "なかなか": "very; quite; (not) easily",
    "せっかく": "specially; long-awaited; kindly",
    "ついてる": "to be lucky",
    "おいで": "come here",
    "もっとも": "though; reasonable",
    "めちゃくちゃ": "a mess; extremely",
}
# The JMdict entry a KANA_MEANING belongs to, by its first kanji spelling ("" for one written only
# in kana), where best_entry would pick another word's: よし is "all right", not 縦し "even if";
# とこ is 所, not 床 "bed"; いける is 行ける, not 生ける "arrange flowers".
KANA_ENTRY = {"よし": "", "とこ": "所", "いける": "行ける"}
# What IPADIC reads as a kana word where there is none, or a piece of grammar: がん in 頑張る,
# すか in っすか, ちゃう for てしまう, かも for かもしれない. Neither a card nor a word to count.
NOT_KANA_WORDS = {"すか", "がん", "たる", "あん", "どん", "あんま", "わっ", "ちゃう", "ええ", "おいおい", "かも", "おい", "さわ", "ねえ"}
# A word in katakana, which i+1 lets through as Manabi does (ゲーム, ポケモン), unless it's a deck
# word written so: ウソ is 嘘.
KATAKANA_RE = re.compile(r"[゠-ヿー]+")


def load_kana_meanings(path: Path = JMDICT_GZ_PATH, jiten_path: Path = JITEN_CSV) -> dict[str, list[dict]]:
    """JMdict's entries by each kana spelling, in JMdict order, with how common Jiten has each."""
    jiten: dict[tuple[str, str], int] = {}
    with jiten_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            jiten.setdefault((row["Word"], kata_to_hira(row["Form"])), int(row["Rank"]))
    by_kana: dict[str, list[dict]] = defaultdict(list)
    with gzip.open(path, "rb") as gz:
        for _, elem in ET.iterparse(gz, events=("end",)):
            if elem.tag != "entry":
                continue
            kanji = [k.findtext("keb") for k in elem.findall("k_ele") if k.findtext("keb")]
            senses, pos = [], []
            for s in elem.findall("sense"):
                pos = [p.text for p in s.findall("pos") if p.text] or pos
                glosses = [g.text.strip() for g in s.findall("gloss") if g.text and g.text.strip()]
                misc = {m.text for m in s.findall("misc") if m.text}
                if glosses:
                    senses.append({"pos": pos, "gloss": "; ".join(glosses), "kana": not kanji or USUALLY_KANA in misc})
            for r in elem.findall("r_ele"):
                reb = r.findtext("reb")
                if reb and senses:
                    # ichi1 is JMdict's list of basic words: いる is 居る before 要る, though both are common.
                    pri = [p.text for p in r.findall("re_pri")]
                    common = 0 if "ichi1" in pri else 1 if pri else 2
                    kana = kata_to_hira(reb)
                    rank = min((jiten.get((k, kana), sys.maxsize) for k in kanji or [reb]), default=sys.maxsize)
                    by_kana[kana].append({"senses": senses, "common": common, "kanji": kanji, "jiten": rank})
            elem.clear()
    return by_kana


def best_entry(word: str, token: dict, by_kana: dict[str, list[dict]]) -> tuple[dict, dict] | None:
    """The JMdict entry and sense that best fit a kana word: one of the kind IPADIC found, then of
    a basic word, then of a common one, then one written in kana, then the one Jiten has most
    often, then the first. So あと is 後, not the prefix アト (atto-), する is 為る, not 刷る,
    and とる is 取る, not 撮る. A word in KANA_ENTRY takes that entry first."""
    kinds = JMDICT_NOUN.get(token["pos2"], JMDICT_POS["名詞"]) if token["pos"] == "名詞" else JMDICT_POS.get(token["pos"], ())
    wanted = KANA_ENTRY.get(word)
    best = None
    for n, entry in enumerate(by_kana.get(kata_to_hira(word), [])):
        for sense in entry["senses"]:
            fits = any(k in p for p in sense["pos"] for k in kinds)
            rank = (wanted is not None and wanted != (entry["kanji"] or [""])[0], not fits, entry["common"], not sense["kana"], entry["jiten"], n)
            if best is None or rank < best[0]:
                best = (rank, entry, sense)
    return best and best[1:]


def meaning(word: str, token: dict, by_kana: dict[str, list[dict]]) -> tuple[str, list[str]]:
    """The meaning of a kana word, from the sense that best fits it, and its entry's kanji spellings."""
    best = best_entry(word, token, by_kana)
    if not best:
        return "", []
    entry, sense = best
    return KANA_MEANING.get(word) or shorten_main_def(sense["gloss"]), entry["kanji"]


class KanaCounter:
    """The kana words of a line, as i+1 counts them when kana words count: a deck word, or the kana
    word itself, which the deck never teaches. A kana spelling of a deck word is that word when the
    deck teaches it with that reading (わかる is 分かる), and not otherwise: これ isn't 之, which the
    deck reads の, and やめる isn't 止める, which it reads とめる. `deck` maps each deck word to its
    reading. Easy loanwords, names, misreadings and words JMdict doesn't have aren't counted."""

    def __init__(self, by_kana: dict[str, list[dict]], deck: dict[str, str]):
        self.by_kana = by_kana
        self.deck = deck

    def words(self, tokens: list[dict], skip: list[tuple[int, int]]) -> list[str]:
        return [w for word, token in kana_words(tokens, skip) if (w := self.word(word, token))]

    def word(self, word: str, token: dict) -> str | None:
        """The word a kana word counts as, if it counts."""
        if word in NOT_KANA_WORDS:
            return None
        if KATAKANA_RE.fullmatch(word):
            reading = kata_to_hira(word)
            if reading in self.deck:
                return reading
            return next((k for k in meaning(word, token, self.by_kana)[1] if self.deck.get(k) == reading), None)
        if word in self.deck:
            return word
        gloss, kanji = meaning(word, token, self.by_kana)
        if gloss:
            return next((k for k in kanji if self.deck.get(k) == word), word)
        return None


# Sudachi's parts of speech, and the words it gives that are grammar, not words to teach
SUDACHI_SKIP_POS = {"助詞", "助動詞", "補助記号", "空白", "記号", "接頭辞", "接尾辞"}
SUDACHI_GRAMMAR = {
    "みたい", "筈", "はず", "侭", "まま", "積もり", "つもり", "為", "ため", "事", "こと", "物", "もの", "もん",
    "様", "よう", "訳", "わけ", "所", "ところ", "時", "とき", "方", "ほう", "程", "ほど", "位", "くらい",
    "ぐらい", "内", "うち", "序で", "ついで", "因る", "よる", "通り", "とおり", "どおり", "言う",
}
# Sudachi's parts of speech as IPADIC's, for choosing a kana word's JMdict sense
SUDACHI_AS_IPADIC = {"形状詞": ("名詞", "形容動詞語幹"), "代名詞": ("名詞", "代名詞")}
# Set phrases Sudachi splits into words: について, 〜たまえ
SUDACHI_PHRASES = re.compile("について|にとって|によって|において|につき|たまえ")
KANA_WORD_RE = re.compile(r"[ぁ-ゖァ-ヺー]+")


class SudachiWords:
    """A second reading of a sentence's words, by Sudachi, for what IPADIC misreads: すっげえ is
    凄い, not する; ごめんなさい is 御免; つかめる is 掴む; マジメ is 真面目, not a name. A kana word
    counts as `KanaCounter` counts it; a colloquial one JMdict doesn't have (すっげえ, でけえ) as
    the deck word it stands for. Kanji words are left to IPADIC and Telly. Grammar, helper verbs
    (〜ている, 〜てしまう), interjections (ありがとう, ごめんなさい, すみません, as IPADIC has them),
    names and single kana, mostly stammers, aren't counted. Needs `sudachipy` and `sudachidict_core`."""

    def __init__(self, counter: KanaCounter):
        from sudachipy import Dictionary

        self.counter = counter
        self.tokenizer = Dictionary(dict="core").tokenizer()

    def whole(self, text: str, start: int, end: int) -> bool:
        """Whether text[start:end] begins and ends where Sudachi's shortest words do: まず isn't a
        word in マズい, nor する in かまして (かます), nor どっか in どっから."""
        from sudachipy import SplitMode

        cuts = {0, len(text)}
        for m in self.tokenizer.tokenize(text, SplitMode.A):
            cuts |= {m.begin(), m.end()}
        return {start, end} <= cuts

    def words(self, text: str, skip: list[tuple[int, int]]) -> list[str]:
        out = []
        skip = skip + [p.span() for p in SUDACHI_PHRASES.finditer(text)]
        for m in self.tokenizer.tokenize(text):
            a, b, pos = m.begin(), m.end(), m.part_of_speech()
            surface, normal, base = m.surface(), m.normalized_form(), m.dictionary_form()
            word = kata_to_hira(base) if not KATAKANA_RE.fullmatch(surface) else base
            if (
                any(a < e and s < b for s, e in skip)
                or pos[0] in SUDACHI_SKIP_POS
                or pos[1] in ("固有名詞", "非自立可能", "助動詞語幹")
                or {normal, word} & SUDACHI_GRAMMAR
                or word in NOT_KANA_WORDS
                or len(surface) == 1
                or pos[0] == "感動詞"
                or surface in ("すみ", "すい")  # すみません, as IPADIC has it
                or len(surface) <= 3 and surface[-1] in "っッ"  # おっ, くっ
                or not KANA_WORD_RE.fullmatch(surface)
            ):
                continue
            if self.counter.by_kana.get(kata_to_hira(word)):
                ipadic, pos2 = SUDACHI_AS_IPADIC.get(pos[0], (pos[0], pos[1]))
                counted = self.counter.word(word, {"pos": ipadic, "pos2": pos2})
            else:
                counted = None
            if normal in self.counter.deck and counted not in self.counter.deck:
                counted = normal  # おめえ is お前
            if counted:
                out.append(counted)
        return out


def kana_words(tokens: list[dict], skip: list[tuple[int, int]]) -> list[tuple[str, dict]]:
    """The words a sentence writes in kana: (dictionary form, IPADIC's token).
    `skip` holds the spans of the card's own word and of the grammar rows."""
    out: list[tuple[str, dict]] = []
    for i, t in enumerate(tokens):
        if KANJI_RE.search(t["surface"]) or not KANA_RE.search(t["surface"]):
            continue
        ended = i + 1 < len(tokens) and is_ending(tokens[i + 1])
        # IPADIC reads a stutter or a slurred ending as a word of its own (そ in そ、そんな, ろ in 見てろ),
        # where a word of one kana is a verb with an ending after it (し in した).
        if len(t["surface"]) == 1 and not (t["pos"] == "動詞" and ended):
            continue
        # ...and a cry as a verb cut short: うっ!, 何よっ. A verb's た-stem has た or て after it.
        if t["pos"] == "動詞" and t["form"].startswith("連用タ") and not ended:
            continue
        if t["pos"] in NOT_WORDS or is_ending(t) or t["pos2"] in ("非自立", "接尾", "数", "固有名詞"):
            continue
        if any(t["start"] < end and start < t["end"] for start, end in skip):
            continue
        word = t["base"] if KANA_RE.search(t["base"]) and not KANJI_RE.search(t["base"]) else t["surface"]
        if word in (w for w, _ in out):
            continue
        out.append((word, t))
    return out


def add_kana_words(curriculum: dict, tokenize, by_kana: dict[str, list[dict]]) -> dict[str, int]:
    """Adds the rows to `curriculum` in place, and says how many there were."""
    counts = {"cards": 0, "rows": 0, "no meaning": 0}
    taught: set[str] = set()
    for item in curriculum["items"]:
        if item["kind"] != "vocab":
            continue
        sentence = item.get("sentence") or ""
        if sentence:
            text = strip_html(sentence)
            skip = target_spans(sentence) + [(g["start"], g["end"]) for g in item.get("sentence_grammar") or []]
            rows = list(item.get("sentence_words") or [])
            have = {kata_to_hira(r[0]) for r in rows}
            # A word a row explains already, and the pieces IPADIC cuts it into: わる and もの in わるもの.
            skip += [(m.start(), m.end()) for r in rows if r[0] for m in re.finditer(re.escape(r[0]), text)]
            added = 0
            for word, token in kana_words(tokenize(text), skip):
                if kata_to_hira(word) in have or word in NOT_KANA_WORDS:
                    continue
                gloss, kanji = meaning(word, token, by_kana)
                if word in taught or taught.intersection(kanji):
                    continue
                if not gloss:
                    counts["no meaning"] += 1
                    continue
                rows.append([word, "", gloss])
                added += 1
            if added:
                item["sentence_words"] = rows
                counts["cards"] += 1
                counts["rows"] += added
        taught.add(item["expr"])
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Explain the kana words in each card's sentence the deck hasn't taught.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--jmdict", type=Path, default=JMDICT_GZ_PATH)
    args = parser.parse_args()

    from telly_candidates import Reader

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    counts = add_kana_words(curriculum, Reader().tokens, load_kana_meanings(args.jmdict))
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"{counts['rows']} kana words explained on {counts['cards']} cards")
    print(f"{counts['no meaning']} left out, as JMdict has no meaning for them")


if __name__ == "__main__":
    main()
