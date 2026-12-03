#!/usr/bin/env python3
"""
Kukkiri i+1 Sentence Matcher & Constrained Reorderer.

Attaches example sentences, audio and pictures to Kukkiri's vocabulary cards from a
pool of candidates (see `tools/telly_candidates.py` and `tools/nadeshiko_candidates.py`).

Why i+1 sentences affect order — and how this tool solves it cleanly:
  1. For each vocab card, picks the candidate sentence with the FEWEST unknowns relative
     to what you have ALREADY learned by that point in the deck. A sentence is strict
     i+1 when every kanji in it has been taught and every other word it writes with
     kanji is a word the deck has already taught. Words written in kana count as known,
     unless `--count-kana` is given: then they must be taught too, as Manabi has it
     (see `KanaCounter` in `tools/kana_words.py` for what counts as one), and so must
     every word IPADIC finds written with kanji, which a candidate's `Words` can miss
     (受け入れ in 受け入れ 悩み). Sudachi reads each sentence a second time, for the kana
     words IPADIC misreads (すっげえ as する; see `SudachiWords`).
  2. Unless `--no-reorder` is given, holds a vocab card back (by at most
     `--max-defer-levels` levels) while a sentence of its own is still waiting on a
     later kanji or word, WITHOUT EVER VIOLATING:
       - Kanji-before-Vocab lock (every constituent kanji strictly precedes every word)
       - The kanji order, and with it visual-twin anti-interference spacing
  3. Outputs a sentence-enriched curriculum JSON ready for `build_apkg.py --curriculum ...`.

Input candidate sentence JSONL/JSON format (one or many candidate sentences per expression):
  [
    {
      "Expression": "見る",
      "Sentence": "あの人を<b>見る</b>",
      "SentenceFurigana": "あの 人[ひと]を<b>見[み]る</b>",
      "SentenceAudio": "[sound:clip.opus]",
      "ExpressionAudio": "[sound:word.ogg]",
      "Picture": "<img src=\"clip.avif\">",
      "SentenceTranslation": "Look at that person.",
      "Words": ["人", "見る"]
    }
  ]

`Words` holds the dictionary forms of the words the sentence writes with kanji. Several
candidate files can be given; where two candidates are equally good, the one read
first wins.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from grammar_breakdown import DEFAULT_GRAMMAR_INDEX, GrammarMatcher, grammar_difficulty, target_spans
from kukkiri.jp import KANJI_RE, POTENTIAL, SOUND_RE, strip_html
from kukkiri.stats import count_fields

# A candidate's key → the curriculum key build_apkg.py reads.
FIELDS = {
    "Sentence": "sentence",
    "SentenceFurigana": "sentence_furigana",
    "SentenceAudio": "sentence_audio",
    "ExpressionAudio": "expression_audio",
    "Picture": "picture",
    "SentenceTranslation": "sentence_translation",
}


def sentence_kanji(sentence: str) -> set[str]:
    return set(KANJI_RE.findall(strip_html(sentence)))


def deck_lemma(word: str, deck: set[str]) -> str | None:
    """The deck word a sentence's word stands for: itself, or the verb it is the potential form of."""
    if word in deck:
        return word
    if len(word) >= 3 and word[-1] == "る" and word[-2] in POTENTIAL:
        base = word[:-2] + POTENTIAL[word[-2]]
        if base in deck:
            return base
    return None


def load_candidates(paths: Path | list[Path]) -> dict[str, list[dict]]:
    by_expr: dict[str, list[dict]] = defaultdict(list)
    for path in [paths] if isinstance(paths, Path) else paths:
        raw = path.read_text(encoding="utf-8").strip()
        if raw.startswith("["):
            rows = json.loads(raw)
        else:
            rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        for r in rows:
            expr = (r.get("Expression") or r.get("expr") or "").strip()
            if expr:
                by_expr[expr].append(r)
    return by_expr


def lost_in_grammar(sentence_html: str, target: str, reading: str, points: list[dict]) -> bool:
    """The card's word starts inside a set pattern that isn't the word itself, so the sentence
    doesn't show what it means: ならない in しなきゃならない ("must"). Endings that follow the word
    (話して + てる) don't count, nor a pattern made from it (ついでに for ついで, に沿って for 沿う),
    nor one with a gap."""
    starts = [s for s, _ in target_spans(sentence_html)]
    return any(
        p["start"] <= s < p["end"]
        and "〜" not in p["expression"]
        and not p["expression"].startswith(tuple(w for w in (target, reading) if w))
        and not set(KANJI_RE.findall(target)) & set(p["expression"])
        for p in points
        for s in starts
    )


def _grammar_target_for_level(level: int) -> int:
    """Soft JLPT ceiling (1=N5 .. 5=N1) used only as a tie-breaker between equally-i+1 sentences."""
    if level <= 10:
        return 2
    if level <= 25:
        return 3
    if level <= 45:
        return 4
    return 5


class Candidate:
    """A candidate sentence, read once: its kanji, the deck words it needs, and its text."""

    def __init__(self, raw: dict, target: str, deck: set[str], kana: list[str] | None = None, reading: str = ""):
        self.raw = raw
        self.target = target
        self.reading = reading
        sentence = raw.get("Sentence") or raw.get("sentence") or ""
        self.sentence_html = sentence
        self.text = strip_html(sentence)
        self.kanji = sentence_kanji(sentence) - sentence_kanji(target)
        words = raw.get("Words") or raw.get("words")
        # None stands for a word the deck never teaches.
        self.words: list[str | None] | None = None
        if isinstance(words, list) and words:
            self.words = [deck_lemma(w, deck) for w in words if w != target and KANJI_RE.search(w)]
        # The words it writes in kana, when they count.
        self.kana = [deck_lemma(w, deck) for w in kana or [] if w != target]
        # Prefer crisp natural dialogue lines (8-32 chars)
        self.length_penalty = 0 if 8 <= len(self.text) <= 32 else abs(len(self.text) - 20)
        self._grammar_cache: tuple[int, list[dict]] | None = None

    def grammar_info(self, grammar_matcher: GrammarMatcher) -> tuple[int, list[dict]]:
        if self._grammar_cache is None:
            pts = grammar_matcher.analyze_sentence(self.sentence_html, target_expr=self.target)
            self._grammar_cache = (grammar_difficulty(pts), pts)
        return self._grammar_cache

    def score(
        self,
        known_kanji: set[str],
        known_vocab: set[str],
        used: set[str],
        level: int = 0,
        grammar_matcher: GrammarMatcher | None = None,
    ) -> tuple:
        """Lower is better: (unknown_kanji, unknown_words, word_lost_in_grammar, already_used, grammar_penalty, length_penalty)."""
        unknown_k = len(self.kanji - known_kanji)
        if self.words is None:
            # Without a Words list, the kanji stand in for the words.
            unknown_w = unknown_k
        else:
            unknown_w = sum(1 for w in self.words if w not in known_vocab)
        unknown_w += sum(1 for w in self.kana if w not in known_vocab)
        g_pen = lost = 0
        if grammar_matcher is not None:
            diff, pts = self.grammar_info(grammar_matcher)
            lost = int(lost_in_grammar(self.sentence_html, self.target, self.reading, pts))
            if level > 0:
                g_pen = max(0, diff - _grammar_target_for_level(level))
        return (unknown_k, unknown_w, lost, int(self.text in used), g_pen, self.length_penalty)

    def ready_by(self, kanji_level: dict[str, int], vocab_level: dict[str, int]) -> float:
        """The first level at which everything this sentence needs has been unlocked."""
        needs = (self.words or []) + self.kana
        if None in needs or not self.kanji <= kanji_level.keys():
            return float("inf")
        levels = [kanji_level[k] for k in self.kanji] + [vocab_level[w] for w in needs]
        return max(levels, default=0)


def waves(items: list[dict]) -> list[tuple[list[dict], list[dict]]]:
    """The curriculum as its mini-waves: a run of kanji, then the vocab that follows it."""
    out: list[tuple[list[dict], list[dict]]] = []
    for item in items:
        if item["kind"] == "kanji":
            if not out or out[-1][1]:
                out.append(([], []))
            out[-1][0].append(item)
        else:
            if not out:
                out.append(([], []))
            out[-1][1].append(item)
    return out


def apply_i1_sentences(
    curriculum: dict,
    candidates_by_expr: dict[str, list[dict]],
    reorder_vocab: bool = True,
    max_defer_levels: int = 2,
    grammar_matcher: GrammarMatcher | None = None,
    kana_words_of=None,
) -> tuple[dict, dict]:
    """
    Attach best i+1 sentences to curriculum items.
    If `reorder_vocab=True`, a vocab word whose sentences still wait on a later kanji or
    word is held back until one of them is strict i+1 (0 unknown kanji & 0 unknown
    words), for at most `max_defer_levels` levels — strictly preserving the
    Kanji-before-Vocab lock and the kanji order!
    If `grammar_matcher` is provided, also breaks ties toward simpler JLPT grammar in
    early levels and attaches `sentence_grammar` / `word_grammar` breakdowns.
    If `kana_words_of` is given, it gives the other words of a sentence's HTML that count: its kana
    words, and the words IPADIC finds written with kanji.
    """
    items = curriculum["items"]
    vocab_all = [x for x in items if x["kind"] == "vocab"]
    deck = {v["expr"] for v in vocab_all}
    kanji_level = {x["kanji"]: x["level"] for x in items if x["kind"] == "kanji"}
    vocab_level = {v["expr"]: v["level"] for v in vocab_all}
    cands = {
        v["expr"]: [
            Candidate(
                c, v["expr"], deck, kana_words_of(c.get("Sentence") or "") if kana_words_of else None, v.get("primary_reading", "")
            )
            for c in candidates_by_expr.get(v["expr"], [])
        ]
        for v in vocab_all
    }

    new_stream: list[dict] = []
    known_kanji: set[str] = set()
    known_vocab: set[str] = set()
    used: set[str] = set()

    stats = {
        "with_candidates": 0,
        "with_word_grammar": 0,
        "strict_i1_full": 0,
        "strict_i1_kanji": 0,
        "near_i1": 0,
        "deferred": 0,
    }

    def best_for(v: dict, cur_lvl: int) -> tuple[Candidate | None, tuple]:
        options = cands[v["expr"]]
        if not options:
            return None, (99, 99, 0, 0, 99, 999)
        best = min(
            options,
            key=lambda c: c.score(known_kanji, known_vocab, used, level=cur_lvl, grammar_matcher=grammar_matcher),
        )
        return best, best.score(known_kanji, known_vocab, used, level=cur_lvl, grammar_matcher=grammar_matcher)

    def can_wait(v: dict, lvl: int) -> bool:
        """Whether holding `v` back could still get it a strict sentence."""
        limit = v["level"] + max_defer_levels
        return lvl < limit and any(c.ready_by(kanji_level, vocab_level) <= limit for c in cands[v["expr"]])

    def emit_vocab(v: dict, lvl: int, best: Candidate | None, sc: tuple) -> None:
        v2 = dict(v)
        if lvl != v["level"]:
            v2["level"] = lvl
            stats["deferred"] += 1
        if grammar_matcher is not None:
            wg = grammar_matcher.match_vocab_grammar(v["expr"], v["primary_reading"])
            if wg:
                v2["word_grammar"] = wg
                stats["with_word_grammar"] += 1
        if best is not None:
            for key, field in FIELDS.items():
                v2[field] = best.raw.get(key) or best.raw.get(field) or ""
            if grammar_matcher is not None and v2["sentence"]:
                _, pts = best.grammar_info(grammar_matcher)
                if pts:
                    v2["sentence_grammar"] = pts
                else:
                    v2.pop("sentence_grammar", None)
            used.add(best.text)
            stats["with_candidates"] += 1
            stats["strict_i1_full"] += sc[0] == 0 and sc[1] == 0
            stats["strict_i1_kanji"] += sc[0] == 0
            stats["near_i1"] += sc[0] == 0 and sc[1] <= 1
        new_stream.append(v2)
        known_vocab.add(v["expr"])

    pending: list[dict] = []
    lvl = 0
    for wave_kanji, wave_vocab in waves(items):
        for k_item in wave_kanji:
            new_stream.append(k_item)
            known_kanji.add(k_item["kanji"])
        lvl = wave_kanji[-1]["level"] if wave_kanji else wave_vocab[0]["level"]

        if not reorder_vocab:
            for v in wave_vocab:
                emit_vocab(v, v["level"], *best_for(v, v["level"]))
            continue

        # Words held back come first, then the words this wave unlocks. Emitting one
        # word can make another's sentence strict i+1, so go round until nothing moves.
        pending.extend(wave_vocab)
        changed = True
        while changed and pending:
            changed = False
            still = []
            for v in pending:
                best, sc = best_for(v, lvl)
                if sc[:2] == (0, 0) or not can_wait(v, lvl):
                    emit_vocab(v, lvl, best, sc)
                    changed = True
                else:
                    still.append(v)
            pending = still

    # Flush any remaining deferred vocab at end of deck
    for v in pending:
        emit_vocab(v, lvl, *best_for(v, lvl))

    seen: set[str] = set()
    for item in new_stream:
        if item["kind"] == "kanji":
            seen.add(item["kanji"])
        else:
            assert seen.issuperset(item["kanji"]), f"{item['expr']} comes before one of its kanji"

    out_curr = dict(curriculum)
    out_curr["items"] = new_stream
    out_curr["sentence_stats"] = stats
    count_fields(out_curr)
    return out_curr, out_curr["sentence_stats"]


def print_summary(stats: dict) -> None:
    total = stats["total_vocab"]

    def row(label: str, key: str) -> None:
        print(f"  {label:<46} {stats[key]:>5} / {total}  ({100 * stats[key] / max(1, total):.1f}%)")

    print("Coverage:")
    row("Sentence", "with_sentence")
    row("SentenceAudio", "with_sentence_audio")
    row("ExpressionAudio", "with_expression_audio")
    row("Picture", "with_picture")
    if stats.get("with_sentence_grammar") or stats.get("with_word_grammar"):
        row("Sentence grammar breakdown", "with_sentence_grammar")
        row("Vocab grammar dictionary links", "with_word_grammar")
    row("Strict i+1 (0 unknown kanji, 0 unknown words)", "strict_i1_full")
    row("Kanji i+1 (0 unknown kanji)", "strict_i1_kanji")
    row("Near i+1 (0 unknown kanji, at most 1 unknown word)", "near_i1")
    row("Held back to a later level", "deferred")
    print(f"  Average sentence length: {stats['avg_sentence_length']} characters")


def main() -> None:
    parser = argparse.ArgumentParser(description="Match i+1 anime sentences and optionally reorder Kukkiri vocab.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum.json"))
    parser.add_argument("--sentences", type=Path, nargs="+", required=True, help="JSON or JSONL files of candidate sentences")
    parser.add_argument("--out", type=Path, default=Path("build/curriculum_i1.json"))
    parser.add_argument("--no-reorder", action="store_true", help="Keep exact vocab order; only pick best i+1 sentence per slot")
    parser.add_argument("--max-defer-levels", type=int, default=2, help="How many levels a word may be held back for a strict i+1 sentence")
    parser.add_argument("--reject", type=Path, default=None, help="A list of audio files to keep off cards, as tools/check_audio.py writes")
    parser.add_argument("--reject-lines", type=Path, default=None, help="Lines that say another word than their card's, as [word, sentence] pairs, as tools/check_sense.py writes")
    parser.add_argument("--grammar-dict", type=Path, default=None, help="Path to Bee's grammar_search_en.json (auto-used if data/grammar_search_en.json exists)")
    parser.add_argument("--no-grammar", action="store_true", help="Skip grammar breakdown matching and JLPT tie-breaking")
    parser.add_argument("--count-kana", action="store_true", help="Count the words a sentence writes in kana too, read by both IPADIC and Sudachi (needs fugashi, ipadic, sudachipy and sudachidict_core)")
    args = parser.parse_args()

    curr = json.loads(args.curriculum.read_text(encoding="utf-8"))
    cands = load_candidates(args.sentences)
    if args.reject:
        rejected = set(json.loads(args.reject.read_text(encoding="utf-8")))
        cands = {
            expr: [c for c in rows if not rejected.intersection(SOUND_RE.findall(c.get("SentenceAudio") or ""))]
            for expr, rows in cands.items()
        }
    if args.reject_lines:
        wrong = {tuple(pair) for pair in json.loads(args.reject_lines.read_text(encoding="utf-8"))}
        cands = {expr: [c for c in rows if (expr, c.get("Sentence") or "") not in wrong] for expr, rows in cands.items()}
    grammar_matcher = None
    if not args.no_grammar:
        gpath = args.grammar_dict or (DEFAULT_GRAMMAR_INDEX if DEFAULT_GRAMMAR_INDEX.is_file() else None)
        if gpath is not None:
            grammar_matcher = GrammarMatcher(gpath)
    kana_words_of = None
    if args.count_kana:
        from kana_words import KanaCounter, SudachiWords, load_kana_meanings
        from telly_candidates import Reader, find_in_tokens, left_out_words

        readings = {x["expr"]: x["primary_reading"] for x in curr["items"] if x["kind"] == "vocab"}
        counter, reader, longest = KanaCounter(load_kana_meanings(), readings), Reader(), max(map(len, readings))
        second = SudachiWords(counter)
        # Telly finds a kana word inside another one (まず in マズい): that line isn't an example of it.
        cands = {
            expr: [
                c for c in rows
                if KANJI_RE.search(expr)
                or all(second.whole(strip_html(c.get("Sentence") or ""), a, b) for a, b in target_spans(c.get("Sentence") or ""))
            ]
            for expr, rows in cands.items()
        }

        def kana_words_of(sentence: str) -> list[str]:
            text, spans = strip_html(sentence), target_spans(sentence)
            tokens = reader.tokens(text)
            kanji_words = left_out_words(tokens, [], find_in_tokens(tokens, readings.keys(), longest))
            outside = [w for w, s, e in kanji_words if not any(s < b and a < e for a, b in spans)]
            return counter.words(tokens, spans) + outside + second.words(text, spans)
    out_curr, stats = apply_i1_sentences(
        curr,
        cands,
        reorder_vocab=not args.no_reorder,
        max_defer_levels=args.max_defer_levels,
        grammar_matcher=grammar_matcher,
        kana_words_of=kana_words_of,
    )
    args.out.write_text(json.dumps(out_curr, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {args.out}")
    print_summary(stats)


if __name__ == "__main__":
    main()
