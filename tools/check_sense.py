#!/usr/bin/env python3
"""
Checks that each kana card's sentence says the card's word in the card's meaning.

A word written in kana is found by its sound, and neither IPADIC nor Sudachi can tell which
of the words that sound alike a line says: ひく "run over" or the ひく of 風邪ひく, おる "to be"
or the battle cry おりゃあ, なら "if so" or the ならない of なる. A model on OpenRouter reads
each kana card's sentence beside its meaning; the key is read from OPENROUTER_API_KEY. Its
answers are kept in `--checked`, so each sentence is asked about once, and the lines it turns
down go to `--out`, for `tools/apply_i1_sentences.py --reject-lines`. Run them again until
none fail. A card for a word written with kanji is found by its kanji, so isn't asked about.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from grammar_notes import ask
from kukkiri.jp import KANJI_RE, strip_html

OTHER_TAGS = re.compile(r"<(?!/?b>)[^>]+>")

SYSTEM = """You check example sentences for a Japanese learner's word cards.
Each item has the card's word ("word"), the meaning the card teaches ("meaning"), the senses a
dictionary gives it ("senses") and a line ("line") with the card's word in <b></b>. Say whether
the highlighted text is this word in the card's meaning or one of those senses, in English
only. It isn't when it is:
- another word that sounds or is spelt the same (ひく "run over" is not the ひく of 風邪ひく,
  "catch a cold");
- a cry, filler or interjection that only looks like it (おりゃあ is a battle cry, not おる; a
  hesitant あの… is "um", not "that");
- part of a longer word (まして in ありまして);
- in a set phrase that gives it another meaning (ならない in しなきゃならない is "must", not
  "become"; もっとも in もっともらしい, "plausible").
The word's own endings and forms count (ついてない is ついてる). Reply with only a JSON object
mapping each item's id to {"ok": true} or {"ok": false, "why": "a few words"}."""


def key(item: dict) -> str:
    return item["expr"] + "\t" + item["sentence"]


def failures(checked: dict[str, dict]) -> list[list[str]]:
    """Every line turned down, as [word, sentence]."""
    return sorted(k.split("\t", 1) for k, verdict in checked.items() if not verdict["ok"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Check that each kana card's sentence says its word in its meaning.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1_kana.json"))
    parser.add_argument("--checked", type=Path, default=Path("data/i1_sense.json"), help="Where the answers are kept")
    parser.add_argument("--out", type=Path, default=Path("data/i1_rejected_lines.json"))
    parser.add_argument("--model", default="deepseek/deepseek-v4.1-flash-1017")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    checked: dict[str, dict] = json.loads(args.checked.read_text(encoding="utf-8")) if args.checked.exists() else {}
    cards = [x for x in curriculum["items"] if x["kind"] == "vocab" and x.get("sentence") and not KANJI_RE.search(x["expr"])]
    todo = [x for x in cards if key(x) not in checked]
    print(f"{len(cards)} kana cards, {len(todo)} to ask about")
    api_key = os.environ["OPENROUTER_API_KEY"] if todo else ""

    def run(batch: list[dict]) -> tuple[list[dict], dict | None]:
        items = [{"id": str(n), "word": x["expr"], "line": OTHER_TAGS.sub("", x["sentence"]),
                  "meaning": strip_html(x["main_def"]), "senses": strip_html((x.get("glossary") or "").replace("<br>", "; "))}
                 for n, x in enumerate(batch)]
        for _ in range(3):
            try:
                got = ask(args.model, api_key, items, SYSTEM)
                if set(got) == {str(n) for n in range(len(batch))} and all(isinstance(v.get("ok"), bool) for v in got.values()):
                    return batch, got
            except Exception as error:  # a bad reply or a dropped connection: ask again
                print("asking again:", type(error).__name__, str(error)[:120], flush=True)
        return batch, None

    with ThreadPoolExecutor(args.workers) as pool:
        for batch, got in pool.map(run, [todo[i: i + 20] for i in range(0, len(todo), 20)]):
            if got is None:
                print("a batch got no answers", flush=True)
                continue
            for n, x in enumerate(batch):
                checked[key(x)] = got[str(n)]
            args.checked.write_text(json.dumps(checked, ensure_ascii=False, indent=0), encoding="utf-8")

    failed = [x for x in cards if not checked.get(key(x), {"ok": True})["ok"]]
    for x in failed:
        print(f"  {x['expr']}: {strip_html(x['sentence'])} ({checked[key(x)].get('why', '')})")
    args.out.write_text(json.dumps(failures(checked), ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(failed)} of {len(cards)} cards say another word; {len(failures(checked))} lines in {args.out}")


if __name__ == "__main__":
    main()
