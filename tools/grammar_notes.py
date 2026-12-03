#!/usr/bin/env python3
"""
Gives every piece of grammar in each card's sentence a note, so that a strict i+1
sentence holds nothing a learner hasn't been taught or told.

`tools/grammar_breakdown.py` explains the patterns Bee's grammar dictionary has
(〜なければならない, 〜かもしれない), at most five a sentence. Everything else the word
count of `--count-kana` leaves out as grammar is explained here, piece by piece, as
Sudachi reads it:
  - particles, auxiliaries, prefixes and suffixes (が, た, ます, ご, たち), and the stems
    みたい and そう;
  - the imperative and volitional (やれ, 行こう);
  - a helper verb after て (〜てしまう, 〜ていく), as one piece with its て;
  - helper verbs and grammar nouns (ない, ござる, はず, ため) the deck hasn't taught by then.
The card's own word is left out, but not its endings (ました in いただけました).

A model on OpenRouter writes each note, saying what the piece does in that sentence;
the key is read from OPENROUTER_API_KEY. It first rewrites the notes grammar_breakdown.py
copied from the dictionary, which give every meaning a pattern has, for their sentence, and
leaves out the ones on part of a word already taught (the から of これから). Notes are kept
in `--cache`, so each sentence is asked about once. A note links to Bee's entry of the same name, when it has one.
Run it after `tools/kana_words.py`. Needs `sudachipy` and `sudachidict_core`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from grammar_breakdown import DEFAULT_GRAMMAR_INDEX, GRAMMAR_SITE_BASE, primary_jlpt, target_spans
from kana_words import SUDACHI_GRAMMAR
from kukkiri.jp import kata_to_hira, strip_html
from kukkiri.stats import count_fields

ALWAYS = {"助詞", "助動詞", "接頭辞", "接尾辞"}
FORMS = {"命令形": "命令形", "意志推量形": "意志形"}  # Sudachi's name → the note's
TE = {"て", "で"}
KANA_WORD = re.compile(r"[ぁ-んー]{2,}")


def inside(p: dict, text: str, tokens: list[dict], kana_taught: set[str]) -> list[str]:
    """The taught kana words a piece is part of, where they begin and end on Sudachi's word
    boundaries: the これから around the から of これから."""
    starts, ends = {t["start"] for t in tokens}, {t["end"] for t in tokens}
    return sorted({text[a:b] for a in range(max(0, p["start"] - 6), p["start"] + 1) if a in starts
                   for b in range(p["end"], min(len(text), p["end"] + 6) + 1)
                   if b in ends and b - a > p["end"] - p["start"] and text[a:b] in kana_taught})


def grammar_pieces(tokens: list[dict], targets: list[tuple[int, int]], expr: str, known: set[str]) -> list[dict]:
    """The pieces of grammar in a sentence's tokens, each `{start, end, surface, expression}`.
    A token is `{surface, start, end, base, normal, reading, pos}` (Sudachi's six-part `pos`);
    `known` holds the words the deck has taught by then, in their spellings and readings."""
    # The part of each bold word that is the card's word itself: 見 of 見ました, ついて of ついてない
    stems = []
    for s, e in targets:
        bold = "".join(t["surface"] for t in tokens if s <= t["start"] < e)
        stems.append((s, s + len(os.path.commonprefix([bold, expr]))))
    pieces: list[dict] = []
    for i, t in enumerate(tokens):
        pos, form = t["pos"], FORMS.get(t["pos"][5]) if t["pos"][0] in ("動詞", "形容詞", "助動詞") else None
        prev = tokens[i - 1] if i else None
        if (
            pos[1] == "非自立可能" and pos[0] in ("動詞", "形容詞")
            and prev and prev["surface"] in TE and prev["pos"][1] == "接続助詞" and prev["end"] == t["start"]
            and not any(s <= t["start"] < e for s, e in stems)
        ):
            if pieces and pieces[-1]["start"] == prev["start"]:
                pieces.pop()  # the て joins its helper verb
            name = prev["surface"] + kata_to_hira(t["base"])
            pieces.append({"start": prev["start"], "end": t["end"], "surface": prev["surface"] + t["surface"],
                           "expression": f"{name}（{form}）" if form else name})
            continue
        if form:
            pieces.append({"start": t["start"], "end": t["end"], "surface": t["surface"], "expression": form})
            continue
        if any(s <= t["start"] < e for s, e in stems):
            continue
        taught = {t["base"], t["normal"], kata_to_hira(t["base"]), kata_to_hira(t["reading"])} & known
        if (
            pos[0] in ALWAYS
            or pos[1] == "助動詞語幹"
            or not taught and (pos[1] == "非自立可能" and pos[0] in ("動詞", "形容詞") or {t["base"], t["normal"]} & SUDACHI_GRAMMAR)
        ):
            pieces.append({"start": t["start"], "end": t["end"], "surface": t["surface"], "expression": t["base"]})
    return pieces


def uncovered(pieces: list[dict], points: list[dict]) -> list[dict]:
    """The pieces existing notes don't wholly explain. One that a note reaches in part is
    shortened to the rest, unless a note overlaps it at both ends."""
    out = []
    for p in pieces:
        left = [i for i in range(p["start"], p["end"]) if not any(q["start"] <= i < q["end"] for q in points)]
        if left and left == list(range(left[0], left[-1] + 1)):
            cut = left[0] - p["start"], left[-1] + 1 - p["start"]
            out.append(p | {"start": left[0], "end": left[-1] + 1, "surface": p["surface"][cut[0]: cut[1]]})
    return out


class Entries:
    """Bee's grammar dictionary entry for a piece's name: the one most sources have."""

    def __init__(self, path: Path):
        self.best: dict[str, dict] = {}
        for rec in json.loads(path.read_text(encoding="utf-8")):
            e = rec.get("expression", "").strip()
            if rec.get("alias") or not e:
                continue
            if e not in self.best or len(rec.get("sources", [])) > len(self.best[e].get("sources", [])):
                self.best[e] = rec

    def url_and_level(self, expression: str) -> tuple[str, str]:
        rec = self.best.get(expression)
        if rec is None:
            return "", ""
        return GRAMMAR_SITE_BASE + rec["path"], primary_jlpt(rec.get("levels"))


SYSTEM = """You write the grammar notes on a Japanese learner's flashcards.
Each item is one card: its sentence ("ja"), its English ("en"), the word the card teaches ("word"), and the
pieces of grammar in the sentence ("pieces"), each with an id, the text as said ("said") and its dictionary
form or name ("name"). The learner knows every word in the sentence but none of its grammar.
For each piece, write a note of at most 70 characters, in British English (never in Japanese), on what it
does in this sentence: plain words, no Japanese grammar terms a beginner wouldn't know, no example sentences. Say what a casual or
shortened form stands for (ん = ない, ちゃう = てしまう). A note may say the piece goes with another nearby.
Also give "name": the piece as a learner's grammar guide would list it, in Japanese only, with no brackets
or labels: the full form of a casual one (ねえ → ない, ちゃう → てしまう), the ending of a form
(行こう → 意志形, やれ → 命令形). Keep the given name unless it misleads.
A piece that isn't grammar in this sentence (a stammer, a drawn-out sound, a number in a count, part of a
longer word such as the から of これから "from now on", or an ordinary word such as 見る "see" after どうやって)
gets {"skip": true} instead. Never skip a particle or ending doing its usual job, however simple (the が of データがあれば).
A piece may come with "inside": words the learner has been taught that it is part of, as the sentence
writes them. Skip the piece if the sentence uses that word there (これから "from now on", だから "so" at the
start of a sentence); if not, write its note as usual (the で and も of 子供でも are "even", not でも "but").
Reply with only a JSON object mapping each card's "id" to an object mapping each piece's id to
{"name": ..., "note": ...} or {"skip": true}, and nothing else."""


def ask(model: str, key: str, batch: list[dict], system: str = SYSTEM) -> dict:
    body = json.dumps({"model": model, "messages": [{"role": "system", "content": system},
                                                     {"role": "user", "content": json.dumps(batch, ensure_ascii=False)}]})
    request = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body.encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    reply = json.load(urllib.request.urlopen(request, timeout=600))
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", reply["choices"][0]["message"]["content"].strip())
    return json.loads(text)


def main() -> None:
    parser = argparse.ArgumentParser(description="Give every piece of grammar in each card's sentence a note.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--cache", type=Path, default=Path("data/grammar_notes.json"))
    parser.add_argument("--grammar-dict", type=Path, default=DEFAULT_GRAMMAR_INDEX)
    parser.add_argument("--model", default="deepseek/deepseek-v4.1-flash-1017")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--only", type=int, default=None, help="Ask about at most this many cards")
    parser.add_argument("--dry-run", action="store_true", help="Only count the pieces still without a note")
    args = parser.parse_args()

    from sudachipy import Dictionary

    tokenizer = Dictionary(dict="core").tokenizer()
    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    cache: dict[str, dict] = json.loads(args.cache.read_text(encoding="utf-8")) if args.cache.exists() else {}
    entries = Entries(args.grammar_dict)

    key = lambda item, text: item["expr"] + "\t" + text  # noqa: E731
    span = lambda p: f'{p["start"]}:{p["end"]}'  # noqa: E731

    known: set[str] = set()
    kana_taught: set[str] = set()
    cards = []  # (item, text, tokens, the words taught before it, the kana words among them)
    for item in curriculum["items"]:
        if item["kind"] != "vocab":
            continue
        if item.get("sentence"):
            text = strip_html(item["sentence"])
            tokens = [
                {"surface": m.surface(), "start": m.begin(), "end": m.end(), "base": m.dictionary_form(),
                 "normal": m.normalized_form(), "reading": m.reading_form(), "pos": m.part_of_speech()}
                for m in tokenizer.tokenize(text)
            ]
            cards.append((item, text, tokens, set(known), set(kana_taught)))
        known |= {item["expr"], item["primary_reading"]}
        if KANA_WORD.fullmatch(item["expr"]):
            kana_taught.add(item["expr"])

    def asked(item: dict, text: str, p: dict) -> bool:
        """Whether the cache answers this piece: asked knowing the taught words it is part of, and
        not answered in Japanese."""
        got = cache.get(key(item, text), {}).get(span(p))
        return got is not None and not (p.get("inside") and "inside" not in got) \
            and bool(got.get("skip") or re.search(r"[A-Za-z]", got.get("note", "")))

    def with_inside(pieces: list[dict], text: str, tokens: list[dict], kana: set[str]) -> list[dict]:
        return [p | {"inside": words} if (words := inside(p, text, tokens, kana)) else p for p in pieces]

    def ask_all(todo: list[tuple[dict, str, list[dict]]]) -> None:
        """Ask the model about each card's pieces not asked about yet, keeping its answers in the cache."""
        todo = [(item, text, [p for p in pieces if not asked(item, text, p)]) for item, text, pieces in todo]
        todo = [t for t in todo if t[2]]
        todo = todo[: args.only] if args.only else todo
        if not todo:
            return
        api_key = os.environ["OPENROUTER_API_KEY"]
        batches = [todo[i: i + 25] for i in range(0, len(todo), 25)]

        def run(batch):
            items = [{"id": str(n), "ja": text, "en": item.get("sentence_translation", ""), "word": item["expr"],
                      "pieces": [{"id": str(k), "said": p["surface"], "name": p["expression"]}
                                 | ({"inside": p["inside"]} if p.get("inside") else {}) for k, p in enumerate(pieces)]}
                     for n, (item, text, pieces) in enumerate(batch)]
            for _ in range(3):
                try:
                    got = ask(args.model, api_key, items)
                    if all(isinstance(got.get(str(n)), dict) and set(got[str(n)]) == {str(k) for k in range(len(pieces))}
                           for n, (_, _, pieces) in enumerate(batch)):
                        return batch, got
                except Exception as error:  # a bad reply or a dropped connection: ask again
                    print("asking again:", type(error).__name__, str(error)[:120], flush=True)
            return batch, None

        with ThreadPoolExecutor(args.workers) as pool:
            for done, (batch, got) in enumerate(pool.map(run, batches), 1):
                if got is None:
                    print("a batch got no notes", flush=True)
                    continue
                for n, (item, text, pieces) in enumerate(batch):
                    cache.setdefault(key(item, text), {}).update(
                        {span(p): got[str(n)][str(k)] | ({"inside": p["inside"]} if p.get("inside") else {})
                         for k, p in enumerate(pieces)})
                args.cache.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
                if done % 10 == 0:
                    print(f"{done} of {len(batches)} batches", flush=True)

    # 1. The notes grammar_breakdown.py copied from Bee's dictionary give every meaning a pattern
    #    has, and some match inside a longer word (the から of これから): the model rewrites each
    #    for its sentence, or leaves it out. The dictionary's name and link stay. A note of its own
    #    is asked again when it wasn't told the taught words its piece is part of, or came back in Japanese.
    from_dict = [(item, text, [p for p in with_inside(item.get("sentence_grammar") or [], text, tokens, kana)
                               if not asked(item, text, p)])
                 for item, text, tokens, _, kana in cards]
    from_dict = [t for t in from_dict if t[2]]
    print(f"{len(from_dict)} cards have notes not yet written for their sentence ({sum(len(p) for _, _, p in from_dict)} notes)")
    if not args.dry_run:
        ask_all(from_dict)
    rewritten = 0
    for item, text, _, _, _ in cards:
        notes = cache.get(key(item, text), {})
        points = []
        for p in item.get("sentence_grammar") or []:
            note = notes.get(span(p))
            if note is None:
                points.append(p)
            elif not note.get("skip"):
                points.append(p | {"gloss": note["note"]})
                rewritten += note["note"] != p["gloss"]
        if points:
            item["sentence_grammar"] = points
        else:
            item.pop("sentence_grammar", None)

    # 2. Every piece of grammar no note covers yet gets one
    gaps = []
    for item, text, tokens, taught, kana in cards:
        pieces = uncovered(grammar_pieces(tokens, target_spans(item["sentence"]), item["expr"], taught),
                           item.get("sentence_grammar") or [])
        if pieces:
            gaps.append((item, text, with_inside(pieces, text, tokens, kana)))
    todo = [p for item, text, pieces in gaps for p in pieces if not asked(item, text, p)]
    print(f"{len(gaps)} cards have grammar without a note ({sum(len(p) for _, _, p in gaps)} pieces); "
          f"{len(todo)} pieces not asked about yet")
    if args.dry_run:
        return
    ask_all(gaps)

    noted = 0
    for item, text, pieces in gaps:
        notes = cache.get(key(item, text), {})
        if not all(span(p) in notes for p in pieces):
            continue
        points = list(item.get("sentence_grammar") or [])
        for p in pieces:
            note = notes[span(p)]
            if note.get("skip"):
                continue
            url, level = entries.url_and_level(note["name"])
            points.append({"surface": p["surface"], "expression": note["name"], "level": level, "gloss": note["note"],
                           "url": url, "start": p["start"], "end": p["end"]})
        item["sentence_grammar"] = sorted(points, key=lambda q: q["start"])
        noted += 1
    count_fields(curriculum)
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"{rewritten} notes rewritten for their sentence; notes added to {noted} of {len(gaps)} cards")


if __name__ == "__main__":
    main()
