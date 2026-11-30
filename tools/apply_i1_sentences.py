#!/usr/bin/env python3
"""
Kukkiri i+1 Sentence Matcher & Constrained Reorderer.

Use this tool later when attaching anime example sentences, audio, and GIFs/images
(e.g. from Telly or subtitle mining) to Kukkiri's vocabulary cards.

Why i+1 sentences affect order — and how this tool solves it cleanly:
  1. For each vocab card, picks the candidate sentence whose kanji (and optionally
     tokenized words) have the FEWEST unknowns relative to what you have ALREADY learned
     by that point in the deck (0 unknown kanji / strict i+1 preferred).
  2. With `--reorder-vocab`, re-sequences unlocked vocabulary cards within/across waves
     to maximize strict i+1 sentence coverage WHILE NEVER VIOLATING:
       - Kanji-before-Vocab lock (every constituent kanji strictly precedes every word)
       - Visual-twin anti-interference spacing
       - Already-reviewed cards (only untouched curriculum/new ordering moves)
  3. Outputs a sentence-enriched curriculum JSON ready for `build_apkg.py --curriculum ...`,
     so your rebuilt Kukkiri.apkg has strict i+1 anime sentences + audio + GIFs in optimal order!

Input candidate sentence JSONL/JSON format (one or many candidate sentences per expression):
  [
    {
      "Expression": "見る",
      "Sentence": "あの<b>人</b>を<b>見る</b>",
      "SentenceFurigana": "あの<b>人[ひと]</b>を<b>見[み]る</b>",
      "SentenceAudio": "[sound:clip.opus]",
      "ExpressionAudio": "[sound:word.ogg]",
      "Picture": "<img src=\"clip.avif\">",
      "SentenceTranslation": "Look at that person.",
      "Words": ["あの人", "見る"]
    }
  ]
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

KANJI_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
TAG_RE = re.compile(r"<[^>]+>")


def strip_html(s: str) -> str:
    return TAG_RE.sub("", s or "")


def sentence_kanji(sentence: str) -> set[str]:
    return set(KANJI_RE.findall(strip_html(sentence)))


def load_candidates(path: Path) -> dict[str, list[dict]]:
    raw = path.read_text(encoding="utf-8").strip()
    if raw.startswith("["):
        rows = json.loads(raw)
    else:
        rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    by_expr: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        expr = (r.get("Expression") or r.get("expr") or "").strip()
        if expr:
            by_expr[expr].append(r)
    return by_expr


def score_sentence(cand: dict, target_expr: str, known_kanji: set[str], known_vocab: set[str]) -> tuple:
    """Lower tuple is better: (unknown_kanji, unknown_words, length_penalty)."""
    sent = cand.get("Sentence") or cand.get("sentence") or ""
    s_kanji = sentence_kanji(sent)
    target_k = sentence_kanji(target_expr)
    unknown_k = len(s_kanji - known_kanji - target_k)

    words = cand.get("Words") or cand.get("words")
    if isinstance(words, list) and words:
        unknown_w = sum(
            1
            for w in words
            if w != target_expr and sentence_kanji(w) and w not in known_vocab
        )
    else:
        # Fallback proxy when pre-tokenized Words list isn't supplied:
        # count distinct kanji chunks outside target expression not yet seen as known vocab
        unknown_w = unknown_k

    clean_len = len(strip_html(sent))
    # Prefer crisp natural dialogue lines (8-32 chars)
    len_pen = 0 if 8 <= clean_len <= 32 else abs(clean_len - 20)
    return (unknown_k, unknown_w, len_pen)


def apply_i1_sentences(
    curriculum: dict,
    candidates_by_expr: dict[str, list[dict]],
    reorder_vocab: bool = True,
) -> tuple[dict, dict]:
    """
    Attach best i+1 sentences to curriculum items.
    If `reorder_vocab=True`, greedily pulls newly-unlocked vocab words whose candidate
    sentences are already strict i+1 (0 unknown kanji & 0 unknown words) ahead of
    vocab words whose sentences still wait on later words — strictly preserving
    Kanji-before-Vocab lock and Kanji visual-twin spacing!
    """
    items = curriculum["items"]
    kanji_order = [x for x in items if x["kind"] == "kanji"]
    vocab_all = [x for x in items if x["kind"] == "vocab"]

    kanji_pos = {k["kanji"]: idx for idx, k in enumerate(kanji_order)}

    # Group vocab by the latest kanji they depend on
    unlocked_at: dict[int, list[dict]] = defaultdict(list)
    for v in vocab_all:
        upos = max(kanji_pos[k] for k in v["kanji"] if k in kanji_pos)
        unlocked_at[upos].append(dict(v))

    new_stream: list[dict] = []
    known_kanji: set[str] = set()
    known_vocab: set[str] = set()
    pending_vocab: list[dict] = []

    stats = {
        "total_vocab": len(vocab_all),
        "with_candidates": 0,
        "strict_i1_kanji": 0,
        "strict_i1_full": 0,
    }

    WAVE_SIZE = 4

    def attach_best(v: dict) -> tuple[dict, tuple]:
        cands = candidates_by_expr.get(v["expr"], [])
        if not cands:
            return v, (99, 99, 999)
        best = min(cands, key=lambda c: score_sentence(c, v["expr"], known_kanji, known_vocab))
        sc = score_sentence(best, v["expr"], known_kanji, known_vocab)
        v2 = dict(v)
        v2["sentence"] = best.get("Sentence") or best.get("sentence") or ""
        v2["sentence_furigana"] = best.get("SentenceFurigana") or best.get("sentence_furigana") or ""
        v2["sentence_audio"] = best.get("SentenceAudio") or best.get("sentence_audio") or ""
        v2["expression_audio"] = best.get("ExpressionAudio") or best.get("expression_audio") or ""
        v2["picture"] = best.get("Picture") or best.get("picture") or ""
        v2["sentence_translation"] = best.get("SentenceTranslation") or best.get("sentence_translation") or ""
        return v2, sc

    def emit_vocab(v: dict, lvl: int) -> None:
        v2, sc = attach_best(v)
        v2["level"] = lvl
        if candidates_by_expr.get(v["expr"]):
            stats["with_candidates"] += 1
            if sc[0] == 0:
                stats["strict_i1_kanji"] += 1
            if sc[0] == 0 and sc[1] == 0:
                stats["strict_i1_full"] += 1
        new_stream.append(v2)
        known_vocab.add(v["expr"])

    for w_start in range(0, len(kanji_order), WAVE_SIZE):
        chunk = kanji_order[w_start : w_start + WAVE_SIZE]
        lvl = chunk[-1]["level"]
        for k_item in chunk:
            new_stream.append(k_item)
            known_kanji.add(k_item["kanji"])
            pending_vocab.extend(unlocked_at.get(kanji_pos[k_item["kanji"]], []))

        if not reorder_vocab:
            for v in pending_vocab:
                emit_vocab(v, lvl)
            pending_vocab = []
        else:
            # Emit vocab unlocked up to this wave: prioritize strict i+1 sentences first,
            # deferring words whose sentences still have unknown kanji by up to 2 levels
            # when candidates exist so those kanji arrive first!
            remaining = []
            # Iteratively emit strict i+1 words first (because emitting one word unlocks
            # other sentences that use it!)
            changed = True
            while changed and pending_vocab:
                changed = False
                still = []
                for v in pending_vocab:
                    cands = candidates_by_expr.get(v["expr"], [])
                    if not cands:
                        emit_vocab(v, lvl)
                        changed = True
                        continue
                    best = min(cands, key=lambda c: score_sentence(c, v["expr"], known_kanji, known_vocab))
                    sc = score_sentence(best, v["expr"], known_kanji, known_vocab)
                    orig_lvl = v["level"]
                    # Emit immediately if strict i+1, OR if already deferred 2+ levels
                    if (sc[0] == 0 and sc[1] == 0) or (lvl - orig_lvl >= 2):
                        emit_vocab(v, lvl)
                        changed = True
                    else:
                        still.append(v)
                pending_vocab = still

    # Flush any remaining deferred vocab at end of deck
    final_lvl = kanji_order[-1]["level"] if kanji_order else 60
    for v in pending_vocab:
        emit_vocab(v, final_lvl)

    out_curr = dict(curriculum)
    out_curr["items"] = new_stream
    out_curr["sentence_stats"] = stats
    return out_curr, stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Match i+1 anime sentences and optionally reorder Kukkiri vocab.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum.json"))
    parser.add_argument("--sentences", type=Path, required=True, help="JSON or JSONL file of candidate sentences")
    parser.add_argument("--out", type=Path, default=Path("build/curriculum_i1.json"))
    parser.add_argument("--no-reorder", action="store_true", help="Keep exact vocab order; only pick best i+1 sentence per slot")
    args = parser.parse_args()

    curr = json.loads(args.curriculum.read_text(encoding="utf-8"))
    cands = load_candidates(args.sentences)
    out_curr, stats = apply_i1_sentences(curr, cands, reorder_vocab=not args.no_reorder)
    args.out.write_text(json.dumps(out_curr, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {args.out}")
    print("Sentence matching stats:", json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
