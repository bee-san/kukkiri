#!/usr/bin/env python3
"""
Candidate i+1 sentences from Nadeshiko (https://nadeshiko.co), for the vocab words
your own library has no i+1 sentence for.

Asks Nadeshiko's search for each word that none of the candidates you already have
(`--have`, from `tools/telly_candidates.py`) can give a strict i+1 sentence, easiest
sentences first, and writes what comes back in the same form.

Your API key is read from the NADESHIKO_API_KEY environment variable. One search is
spent per word, and every answer is kept in `--cache`, so running this again asks
only for the words it hasn't asked about. It stays inside Nadeshiko's limits: at
most 30 searches a minute, a minute's wait whenever Nadeshiko says to slow down,
and never more words than the month's quota (10,000 searches) has left, which it
asks Nadeshiko for first.

Nadeshiko's terms (https://nadeshiko.co/en/terms-and-conditions) allow what its API
returns for your own study only: it must not be shared or published. A deck built
with these candidates is for you alone. See LICENSE.

Needs `fugashi` and `ipadic`, as `tools/telly_candidates.py` does.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from apply_i1_sentences import Candidate, load_candidates
from kukkiri.jp import KANJI_RE, kata_to_hira
from telly_candidates import KANA_RE, SPOKEN_RE, Deck, furigana_segments, sentence_furigana, sokuon_verbs, stands_clear

API = "https://api.nadeshiko.co/v1"
# Seconds between searches: 30 a minute at most. Nadeshiko documents 150 a minute for a
# key, but at 55 it said to slow down after every 150 or so searches.
PACE = 2.0
# The parts of speech Telly keeps as a line's words, as Nadeshiko names them (`pt`),
# and those of them it doesn't (`posLabel`).
CONTENT = {"noun", "verb", "adj", "adv", "conj", "exp"}
NOT_WORDS = {"Proper noun", "Numeric", "Pronoun", "Suffix"}
# Forms of だ Nadeshiko keeps in the token of the word they follow, though they're said after it: 天才的な
COPULA = {"な", "だ", "です", "なら", "で"}


def search(expr: str, key: str) -> dict:
    """Nadeshiko's easiest lines for a word: someone speaking, of a card's length."""
    body = {
        "query": {"search": expr, "matchMode": "WORD"},
        "take": 50,
        "sort": {"mode": "DIFFICULTY_ASC"},
        "filters": {
            "category": ["ANIME", "JDRAMA"],
            "contentRating": ["SAFE", "SUGGESTIVE"],
            "segmentLengthChars": {"min": 4, "max": 30},
            "segmentDurationMs": {"min": 900, "max": 8000},
            # Japanese only: a word isn't looked for in the translations.
            "languages": [],
        },
        "include": ["media"],
    }
    request = urllib.request.Request(
        f"{API}/search",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "kukkiri-tools"},
    )
    while True:
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            problem = json.loads(e.read().decode("utf-8") or "{}")
            if e.code == 429 and problem.get("code") == "RATE_LIMIT_EXCEEDED":
                print(f"  Nadeshiko says to slow down (at {expr}): waiting a minute")
                time.sleep(60)
                continue
            raise SystemExit(f"Nadeshiko answered {e.code} for {expr}: {problem.get('code') or ''} {problem.get('detail') or problem.get('title') or ''}")


def searches_left(key: str) -> int:
    """How many searches the key has left this month, as Nadeshiko counts them."""
    request = urllib.request.Request(f"{API}/user/me", headers={"Authorization": f"Bearer {key}", "User-Agent": "kukkiri-tools"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            quota = json.loads(response.read().decode("utf-8"))["quota"]
    except urllib.error.HTTPError as e:
        # A key made without the READ_PROFILE permission can search but can't see its quota.
        if e.code != 403:
            raise
        print("Nadeshiko: this key can't see its quota (it lacks READ_PROFILE), so it isn't checked")
        return sys.maxsize
    print(f"Nadeshiko: {quota['used']} of {quota['limit']} searches used this month")
    return quota["remaining"]


def find_word(tokens: list[dict], expr: str) -> tuple[int, int] | None:
    """Where the word is in a line: a token of it, or a run of tokens that spell it,
    the last in its dictionary form (気 に しない for 気にする)."""
    for i, first in enumerate(tokens):
        text = ""
        for j in range(i, len(tokens)):
            if j > i and tokens[j]["b"] != tokens[j - 1]["e"]:
                break
            as_base = text + tokens[j]["d"]
            text += tokens[j]["s"]
            if len(text) > len(expr) and len(as_base) > len(expr):
                break
            # A number, a suffix or a one-kanji name isn't the word; a longer name is a place's (日本, 東京).
            label = first.get("posLabel")
            if i == j and (label in ("Numeric", "Suffix") or (label == "Proper noun" and len(expr) == 1)):
                continue
            if expr in (text, as_base):
                last = tokens[j]
                tail = last["s"][len(last["d"]):] if last["s"].startswith(last["d"]) else ""
                return first["b"], last["e"] - len(tail) if tail in COPULA else last["e"]
    return None


def candidates(expr: str, answer: dict, deck: Deck) -> list[dict]:
    media = answer.get("includes", {}).get("media", {})
    out = []
    seen: set[str] = set()
    for segment in answer.get("segments", []):
        text = segment["textJa"]["content"]
        tokens = segment["textJa"]["tokens"]
        # The same lines as from Telly, but for the "..." these captions trail off with.
        if not tokens or text in seen or not SPOKEN_RE.fullmatch(text.replace(".", "…")) or not KANA_RE.search(text) or text.endswith(("—", "―")):
            continue
        span = find_word(tokens, expr)
        if span is None or not stands_clear(text, *span):
            continue
        a, b = span
        if len(sokuon_verbs(expr, text[a:b], deck)) > 1:
            continue
        seen.add(text)
        words = [
            t["d"] for t in tokens
            if KANJI_RE.search(t["s"]) and t.get("pt") in CONTENT and t.get("posLabel") not in NOT_WORDS and (t["e"] <= a or t["b"] >= b)
        ]
        read = [{"surface": t["s"], "start": t["b"], "end": t["e"], "reading": kata_to_hira(t["r"]) if KANJI_RE.search(t["s"]) else ""} for t in tokens]
        deck_spans = [(t["d"], t["b"], t["e"]) for t in tokens if t["d"] in deck.exprs] + [(expr, a, b)]
        pieces = furigana_segments(text, read, deck_spans, deck)
        name = hashlib.sha1(f"nadeshiko|{segment['publicId']}".encode()).hexdigest()[:12]
        title = media.get(segment["mediaPublicId"], {})
        out.append({
            "Expression": expr,
            "Sentence": f"{html.escape(text[:a])}<b>{html.escape(text[a:b])}</b>{html.escape(text[b:])}",
            "SentenceFurigana": sentence_furigana(text, pieces, (a, b)),
            "SentenceAudio": f"[sound:kukkiri_sent_{name}.opus]",
            "Words": [expr] + words,
            "Clip": {
                "show": title.get("nameEn") or title.get("nameRomaji") or title.get("nameJa") or segment["mediaPublicId"],
                "episode": segment["episode"],
                "url": segment["urls"]["audioUrl"],
            },
        })
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Write candidate i+1 sentences from Nadeshiko for the words that have none yet.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum.json"))
    parser.add_argument("--have", type=Path, nargs="*", default=[Path("data/i1_candidates.jsonl")], help="Candidate files you already have")
    parser.add_argument("--out", type=Path, default=Path("data/i1_candidates_nadeshiko.jsonl"))
    parser.add_argument("--cache", type=Path, default=Path("data/nadeshiko"), help="Where Nadeshiko's answers are kept")
    parser.add_argument("--max-defer-levels", type=int, default=2, help="As given to apply_i1_sentences.py")
    parser.add_argument("--limit", type=int, default=None, help="Ask about this many words at most")
    parser.add_argument("--count-kana", action="store_true", help="Count the words a sentence writes in kana too, as apply_i1_sentences.py --count-kana does")
    args = parser.parse_args()

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    deck = Deck(curriculum)
    kanji_level = deck.kanji_level
    vocab_level = {expr: item["level"] for expr, item in deck.vocab.items()}
    have = load_candidates([p for p in args.have if p.exists()])
    kana_words_of = lambda sentence: None  # noqa: E731
    if args.count_kana:
        from grammar_breakdown import target_spans
        from kana_words import KanaCounter, load_kana_meanings
        from kukkiri.jp import strip_html
        from telly_candidates import Reader

        counter, reader = KanaCounter(load_kana_meanings(), {e: v["primary_reading"] for e, v in deck.vocab.items()}), Reader()

        def kana_words_of(sentence: str) -> list[str]:
            return counter.words(reader.tokens(strip_html(sentence)), target_spans(sentence))

    def lacks_i1(expr: str) -> bool:
        limit = vocab_level[expr] + args.max_defer_levels
        return not any(
            Candidate(c, expr, deck.exprs, kana_words_of(c.get("Sentence") or "")).ready_by(kanji_level, vocab_level) <= limit
            for c in have.get(expr, [])
        )

    wanted = [expr for expr in deck.vocab if lacks_i1(expr)]
    args.cache.mkdir(parents=True, exist_ok=True)
    to_ask = [expr for expr in wanted if not (args.cache / f"{expr}.json").exists()]
    print(f"{len(wanted)} of {len(deck.vocab)} words have no sentence that can be i+1; {len(to_ask)} of them not asked about yet")
    if args.limit is not None:
        to_ask = to_ask[: args.limit]
    if to_ask:
        key = os.environ.get("NADESHIKO_API_KEY")
        if not key:
            raise SystemExit("Set NADESHIKO_API_KEY to your Nadeshiko API key (https://nadeshiko.co/user/developer).")
        left = searches_left(key)
        if len(to_ask) > left:
            print(f"Asking about {left} words: that is all this month's quota has left")
            to_ask = to_ask[:left]
        for n, expr in enumerate(to_ask, 1):
            answer = search(expr, key)
            (args.cache / f"{expr}.json").write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
            if n % 100 == 0:
                print(f"  asked about {n} of {len(to_ask)}")
            time.sleep(PACE)

    written = with_any = 0
    with args.out.open("w", encoding="utf-8") as out:
        for expr in wanted:
            path = args.cache / f"{expr}.json"
            if not path.exists():
                continue
            rows = candidates(expr, json.loads(path.read_text(encoding="utf-8")), deck)
            with_any += bool(rows)
            for row in rows:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                written += 1
    print(f"Wrote {written} candidates for {with_any} words to {args.out}")


if __name__ == "__main__":
    main()
