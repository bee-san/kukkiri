#!/usr/bin/env python3
"""
Sentence grammar breakdown & Bee's Ultimate Grammar Dictionary linker for Kukkiri.

Analyzes Kukkiri's i+1 example sentences (and grammar-point vocabulary words) against
Bee's Ultimate Grammar Dictionary (https://bee-san.github.io/bees-ultimate-grammar-dictionary/),
producing:
  1. Per-sentence grammar breakdowns (matched span, canonical form, JLPT badge,
     concise 1-line gloss, and direct deep link to the dictionary entry)
  2. Soft JLPT grammar-difficulty scores so `tools/apply_i1_sentences.py` can prefer
     simpler grammar in early levels without sacrificing kanji/vocab i+1 coverage
  3. Clean, inline-styled HTML ready for `kiku_typed`'s `Glossary` field (light/dark
     mode safe, zero notetype schema changes).

Works with Python stdlib alone; optionally uses `fugashi` + `ipadic` if installed.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import sys

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from grammar_rules import (
    ADJ_RASHII_STEMS,
    BOLD_RE,
    CORE_GRAMMAR_RULES,
    GRAMMAR_SITE_BASE,
    HIRA_RE,
    JLPT_BADGE_COLORS,
    JLPT_RANK,
    JP_WORD_CHAR_RE,
    KANJI_CHAR_RE,
    KANJI_WORD_RE,
    KATA_CHAR_RE,
    MU_VERB_RE,
    TIER2_BLOCKLIST,
    TIER2_FLAGS,
    TTE_FORM_RE,
    VERB_N,
    VOCAB_GRAMMAR_EXCLUDE,
    WORD_RE,
    _after_te_stem,
    _plain_form_before,
)
from kukkiri.jp import strip_html
from kukkiri.paths import DEFAULT_GRAMMAR_INDEX


def target_spans(sentence_html: str) -> list[tuple[int, int]]:
    """Character spans of <b>...</b> target words inside the plain (tag-stripped) sentence."""
    spans: list[tuple[int, int]] = []
    plain_pos = 0
    cursor = 0
    for m in BOLD_RE.finditer(sentence_html or ""):
        before = strip_html(sentence_html[cursor : m.start()])
        plain_pos += len(before)
        inner = strip_html(m.group(1))
        spans.append((plain_pos, plain_pos + len(inner)))
        plain_pos += len(inner)
        cursor = m.end()
    return spans


def primary_jlpt(levels: list[str] | None, fallback: str = "") -> str:
    """Return the lowest (most introductory) JLPT level for a grammar entry, or `fallback`."""
    if levels:
        valid = [lv for lv in levels if lv in JLPT_RANK]
        if valid:
            return min(valid, key=lambda lv: JLPT_RANK[lv])
    return fallback


def grammar_difficulty(points: list[dict]) -> int:
    """Hardest JLPT difficulty in a sentence's grammar points (1=N5 .. 5=N1, 0=none)."""
    ranks = [JLPT_RANK[p["level"]] for p in points if p.get("level") in JLPT_RANK]
    return max(ranks, default=0)


def clean_summary(summary: str, expression: str = "", max_len: int = 86) -> str:
    """Turn a raw dictionary summary into a crisp, readable 1-line English gloss."""
    s = (summary or "").strip()
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"[\U00010000-\U0010ffff]", "", s).strip()
    s = re.sub(r"^(?:[\*・\-\s]*)(?:(?:Meaning\s*)?\d+[\.\):：]|I+\.|[①-⑩])\s*", "", s)
    s = re.sub(r"^\[When to use it\]\s*", "", s, flags=re.IGNORECASE)
    if s.startswith("Note:"):
        rest = re.sub(r"^Note:[^.。]*[.。]\s*", "", s)
        if len(rest) >= 18:
            s = rest
    s = re.sub(
        r"^[「『\"“〜~]*[^」』\"”]{1,18}[」』\"”]*\s*(?:is|are)\s+"
        r"(?:a\s+)?(?:sentence\s+pattern|grammar\s+pattern|expression|conjunction|particle|auxiliary(?:\s+verb)?|colloquial\s+form)"
        r"\s+(?:used\s+to\s+|that\s+|expressing\s+|indicating\s+|which\s+)?",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"^This\s+(?:sentence\s+pattern|expression|grammar\s+point|form)\s+"
        r"(?:is\s+used\s+(?:when|to)\s+|expresses\s+|indicates\s+|has\s+the\s+meaning\s+of\s+)?",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.split(r"\s*(?:Examples?[:：\s]|［Examples?］|Note:|See also:|Contrast with )", s, maxsplit=1)[0].strip()
    first_sent = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9「\"“(])", s, maxsplit=1)[0].strip()
    if 15 <= len(first_sent) <= max_len:
        s = first_sent
    elif 15 <= len(first_sent) <= max_len + 54 and max_len >= 100:
        s = first_sent
    s = s.rstrip(" ,;:-—–…")
    if len(s) > max_len:
        # Prefer a clean clause break before hard-truncating mid-sentence.
        cut = s[: max_len - 1].rsplit(" ", 1)[0]
        if len(cut) < max_len // 2:
            cut = s[: max_len - 1]
        s = cut.rstrip(" ,;:-—–") + "…"
    return s



@dataclass(frozen=True)
class _CompiledRule:
    expression: str
    regex: re.Pattern[str]
    gloss: str
    level: str
    url: str
    sources: int
    tier: int
    flags: dict
    literal: str = ""


def _tier2_pattern(expr: str) -> str:
    """The literal `expr`, with the same left side as the rules above when it continues a verb or
    adjective. It can't end partway through です or から."""
    first = re.escape(expr[0])
    if re.match(r"て(?!っ)|た(?:が|とこ|もの|こと|とた|ばか|ら|拍子|ため|つも|はず|まで|分)", expr):
        first = _after_te_stem(first)
    elif re.match(r"の(?:だ|では)", expr):
        first = rf"の(?:{_plain_form_before('の')}|(?<=んの))"
    elif re.match(r"ん(?:だ|じゃ)", expr):
        first = VERB_N
    elif expr.startswith("うと"):
        # A volitional う: 行こうと思う, not 違うと思う or だろうと
        first = r"う(?<=[おこごそぞとどのほぼぽもよろょ]う)(?<!だろう)(?<!でしょう)"
    return first + re.escape(expr[1:]) + {"で": r"(?!す|しょ|した)", "か": r"(?!ら)"}.get(expr[-1], "")


def _try_load_fugashi():
    """Optionally load fugashi + ipadic for morpheme boundary verification."""
    try:
        import fugashi  # type: ignore
        import ipadic  # type: ignore

        return fugashi.GenericTagger(ipadic.MECAB_ARGS)
    except Exception:
        return None


def _morpheme_spans(tagger, text: str) -> list[tuple[int, int, str]] | None:
    """Where each word MeCab knows starts and ends, and its part of speech, such as 助詞,格助詞,引用."""
    if tagger is None:
        return None
    spans: list[tuple[int, int, str]] = []
    pos = 0
    for tok in tagger(text):
        surf = tok.surface
        idx = text.find(surf, pos)
        if idx < 0:
            continue
        pos = idx + len(surf)
        # An unknown word is often a whole run of casual speech, so its edges mean nothing
        if not tok.is_unk:
            spans.append((idx, pos, ",".join(tok.feature[:3])))
    return spans


class GrammarMatcher:
    """Matches Japanese sentences against Bee's Ultimate Grammar Dictionary."""

    def __init__(
        self,
        index_path: Path = DEFAULT_GRAMMAR_INDEX,
        site_base: str = GRAMMAR_SITE_BASE,
        use_mecab: bool = True,
    ) -> None:
        self.site_base = site_base.rstrip("/") + "/"
        raw = json.loads(Path(index_path).read_text(encoding="utf-8"))
        self.by_expr: dict[str, dict] = {}
        self.canonical: list[dict] = []
        for rec in raw:
            expr = rec.get("expression", "").strip()
            if not expr:
                continue
            prev = self.by_expr.get(expr)
            if prev is None or (prev.get("alias") and not rec.get("alias")) or (
                bool(prev.get("alias")) == bool(rec.get("alias"))
                and len(rec.get("sources", [])) > len(prev.get("sources", []))
            ):
                self.by_expr[expr] = rec
            if not rec.get("alias"):
                self.canonical.append(rec)

        self.tagger = _try_load_fugashi() if use_mecab else None
        self.rules: list[_CompiledRule] = []
        self._regex_rules: list[_CompiledRule] = []
        self._tier2_literal_by_first: dict[str, list[_CompiledRule]] = defaultdict(list)
        self._build_rules()

    def _entry_url(self, rec: dict) -> str:
        return self.site_base + rec["path"].lstrip("/")

    def _build_rules(self) -> None:
        covered_paths: set[str] = set()

        # Tier 1: curated conjugation-aware rules bound to real dictionary entries
        for expr, pat, gloss, flags in CORE_GRAMMAR_RULES:
            rec = self.by_expr.get(expr)
            if rec is None:
                continue
            covered_paths.add(rec["path"])
            rule = _CompiledRule(
                expression=rec["expression"],
                regex=re.compile(pat),
                gloss=gloss,
                level=primary_jlpt(rec.get("levels"), fallback=flags.get("fallback_level", "")),
                url=self._entry_url(rec),
                sources=len(rec.get("sources", [])),
                tier=1,
                flags=flags,
            )
            self.rules.append(rule)
            self._regex_rules.append(rule)

        # Tier 2: broad multi-source patterns directly from Bee's Ultimate Grammar Dictionary
        seen_exprs: set[str] = {r.expression for r in self.rules}
        for rec in self.canonical:
            expr = rec["expression"].strip()
            srcs = len(rec.get("sources", []))
            if srcs < 3 or expr in seen_exprs or expr in TIER2_BLOCKLIST:
                continue
            if rec["path"] in covered_paths:
                continue
            if re.search(r"[A-Za-z（）()・/]", expr):
                continue

            # Discontinuous patterns like "さえ 〜ば", "ば〜ほど", "あまり〜ない"
            if "〜" in expr or "~" in expr or "・・・" in expr:
                parts = [p.strip() for p in re.split(r"[〜~]|・・・", expr) if p.strip()]
                if len(parts) != 2 or min(len(p) for p in parts) < 2 or sum(len(p) for p in parts) < 4:
                    continue
                pat = re.escape(parts[0]) + r"[^。、！？!?]{2,12}" + re.escape(parts[1])
                gloss = clean_summary(rec.get("summary", ""), expr, max_len=140)
                if not gloss:
                    continue
                seen_exprs.add(expr)
                rule = _CompiledRule(
                    expression=expr,
                    regex=re.compile(pat),
                    gloss=gloss,
                    level=primary_jlpt(rec.get("levels")),
                    url=self._entry_url(rec),
                    sources=srcs,
                    tier=2,
                    flags={"discontinuous": True},
                )
                self.rules.append(rule)
                self._regex_rules.append(rule)
                continue

            # Contiguous literal pattern: >= 3 chars with kanji, or >= 4 kana chars
            clean_expr = re.sub(r"\s+", "", expr)
            has_kanji = bool(KANJI_CHAR_RE.search(clean_expr))
            if len(clean_expr) < 3 or (not has_kanji and len(clean_expr) < 4):
                continue
            if clean_expr in TIER2_BLOCKLIST:
                continue
            gloss = clean_summary(rec.get("summary", ""), clean_expr)
            if not gloss:
                continue
            seen_exprs.add(clean_expr)
            rule = _CompiledRule(
                expression=clean_expr,
                regex=re.compile(_tier2_pattern(clean_expr)),
                gloss=gloss,
                level=primary_jlpt(rec.get("levels")),
                url=self._entry_url(rec),
                sources=srcs,
                tier=2,
                flags=TIER2_FLAGS.get(clean_expr, {}),
                literal=clean_expr,
            )
            self.rules.append(rule)
            self._tier2_literal_by_first[clean_expr[0]].append(rule)

    def _valid_boundaries(
        self,
        text: str,
        start: int,
        end: int,
        rule: _CompiledRule,
        t_spans: list[tuple[int, int]],
        word_spans: list[tuple[int, int]],
        mecab_spans: list[tuple[int, int, str]] | None,
        stems: list[tuple[int, int]] = (),
    ) -> bool:
        surf = text[start:end]
        prev_ch = text[start - 1] if start > 0 else ""
        next_ch = text[end] if end < len(text) else ""

        # Never start or end partway through a kana syllable (にゃ) or a common word (もしかして)
        if next_ch and next_ch in "ゃゅょャュョ":
            return False
        if any(ws < start < we or ws < end < we for ws, we in word_spans):
            return False

        # Never start or end strictly inside a katakana word
        if prev_ch and KATA_CHAR_RE.match(prev_ch) and KATA_CHAR_RE.match(surf[0]):
            return False
        if next_ch and KATA_CHAR_RE.match(next_ch) and KATA_CHAR_RE.match(surf[-1]):
            return False

        # Never split a contiguous kanji compound (unless rule explicitly allows kanji on left)
        if not rule.flags.get("allow_kanji_left"):
            if prev_ch and KANJI_CHAR_RE.match(prev_ch) and KANJI_CHAR_RE.match(surf[0]):
                return False
        if next_ch and KANJI_CHAR_RE.match(next_ch) and KANJI_CHAR_RE.match(surf[-1]):
            return False

        # Don't match strictly inside a target <b>...</b> word's stem
        for ts, te in t_spans:
            if start >= ts and end <= te:
                if start == ts or end < te:
                    return False
        # Nor start partway through the part of the card's word that doesn't change: せい in 気のせいかな
        if any(ss < start < se for ss, se in stems):
            return False

        if rule.flags.get("after_pred"):
            if not prev_ch or not JP_WORD_CHAR_RE.match(prev_ch):
                return False

        # Guard: みたい ("looks like") vs verb + たい
        if rule.flags.get("not_mitai") and start >= 1 and text[start - 1] == "み":
            if start < 2 or not (KANJI_CHAR_RE.match(text[start - 2]) or MU_VERB_RE.search(text[: start - 1])):
                return False
        if rule.flags.get("not_mu_verb") and MU_VERB_RE.search(text[:start]):
            return False

        # Guard: って after a verb stem is its て-form
        if rule.flags.get("not_te_form") and surf == "って" and TTE_FORM_RE.search(text[:start]):
            return False

        # Guard: i-adjectives ending in らしい (すばらしい, めずらしい, あたらしい, etc.)
        if rule.flags.get("not_adj_rashii"):
            prefix = text[max(0, start - 3) : start]
            if any(prefix.endswith(stem) for stem in ADJ_RASHII_STEMS):
                return False

        # Guard: sentence-initial だから ("so / therefore") isn't clause-final 〜から
        if rule.flags.get("not_dakara_start"):
            if start == 1 and text[0] == "だ":
                return False
            if start >= 2 and text[start - 1] == "だ" and text[start - 2] in "。、！？!?… \t\n　「『":
                return False

        # Guard: さよなら / さようなら vs conditional なら
        if rule.flags.get("not_sayonara"):
            prefix = text[max(0, start - 3) : start]
            if prefix.endswith("さよ") or prefix.endswith("さよう"):
                return False

        # Common lexical false-positive guards
        if rule.expression == "ほど" and text[max(0, start - 2) : start] == "なる":
            return False
        if rule.expression == "を始め" and next_ch in ("る", "た", "て", "な", "よ", "ま"):
            return False
        if rule.expression == "なら" and prev_ch in ("か", "す", "い") and next_ch in ("ず", "べ", "ぶ"):
            return False
        if rule.expression == "から" and text[max(0, start - 2) : end + 1].startswith("わから"):
            return False
        if rule.expression == "ても" and (prev_ch == "と" or text[max(0, start - 2) : start] == "とん"):
            return False
        if rule.expression == "だけ" and text[max(0, start - 2) : end].endswith("いただけ"):
            return False
        if rule.expression == "として" and (prev_ch == "然" or prev_ch == "々" and not text[:start].endswith(("我々", "人々"))):
            # 平然として and 嬉々として are how 平然 and 嬉々 are said as adverbs, not “as 平然”. 我々として is “as us”.
            return False
        if rule.expression == "にかけて" and "から" not in text[:start]:
            # Over a time or place runs from one to another (夜から朝にかけて), not ふるいにかけて
            return False
        if rule.expression == "得ない" and prev_ch not in "いきぎしじちにびみりえけげせぜてでねへべめれ":
            # It follows a verb's stem (あり得ない). 要領を得ない is the verb 得る.
            return False
        if rule.expression == "ときには" and prev_ch and JP_WORD_CHAR_RE.match(prev_ch):
            # “At times” starts a clause. After a word it's “when”: 終えたときには
            return False
        if rule.expression == "というもの" and next_ch in "だでかじ":
            # That's というものだ, “that's what ~ is”: 済むというものか
            return False
        if rule.expression == "みたいだ" and prev_ch in "てで":
            # 見てみたい is てみる and たい
            return False
        if rule.expression == "ことなく" and next_ch == "て":
            # 大したことなくて -> ない te-form, not N2 ことなく ("without ~ing")
            return False

        # Optional MeCab check for short (<=2 char) kana patterns inside one word. Matches that cross
        # words are left alone, because MeCab splits casual speech wrongly (やっと|くから for やっとくから)
        if mecab_spans is not None and len(surf) <= 2 and HIRA_RE.fullmatch(surf):
            if not rule.flags.get("in_set_phrases") and any(ms < start and end < me for ms, me, _ in mecab_spans):
                return False
        if mecab_spans is not None:
            # A て-, で- or た- form never starts partway through an adverb (初めて見た, ゆったりした), nor does
            # として (きちんとして). とく can: MeCab reads やっとくから as やっと and くから.
            if (surf[0] in "てでた" or rule.expression == "として") and any(ms < start < me and part.startswith("副詞") for ms, me, part in mecab_spans):
                return False
            # A quoting と isn't として: 必要としている, 行おうとしてる
            if rule.flags.get("not_quote") and any(ms == start and part.endswith("引用") for ms, _, part in mecab_spans):
                return False
            # The word before is the kind the point follows, if MeCab knows it
            if rule.flags.get("after"):
                before = [part for _, me, part in mecab_spans if me == start]
                if any(ms < start < me for ms, me, _ in mecab_spans) or (before and not before[-1].startswith(rule.flags["after"])):
                    return False

        return True

    def analyze_sentence(
        self,
        sentence_html: str,
        target_expr: str = "",
        max_points: int = 5,
    ) -> list[dict]:
        """Return ordered, non-overlapping grammar points found in `sentence_html`."""
        plain = strip_html(sentence_html)
        if not plain.strip():
            return []
        t_spans = target_spans(sentence_html)
        stems = [(ts, ts + len(os.path.commonprefix([plain[ts:te], target_expr]))) for ts, te in t_spans] if target_expr else []
        word_spans = [m.span() for m in WORD_RE.finditer(plain)]
        mecab_spans = _morpheme_spans(self.tagger, plain)

        raw_hits: list[tuple[int, int, _CompiledRule]] = []

        # 1. Regex rules (Tier 1 + discontinuous Tier 2)
        for rule in self._regex_rules:
            for m in rule.regex.finditer(plain):
                s, e = m.start(), m.end()
                if e > s and self._valid_boundaries(plain, s, e, rule, t_spans, word_spans, mecab_spans, stems):
                    raw_hits.append((s, e, rule))

        # 2. Fast first-char-indexed literal Tier 2 scan
        checked_chars: set[str] = set()
        for ch in plain:
            if ch in checked_chars:
                continue
            checked_chars.add(ch)
            bucket = self._tier2_literal_by_first.get(ch)
            if not bucket:
                continue
            for rule in bucket:
                lit = rule.literal
                start = plain.find(lit)
                while start >= 0:
                    end = start + len(lit)
                    if rule.regex.match(plain, start) and self._valid_boundaries(
                        plain, start, end, rule, t_spans, word_spans, mecab_spans, stems
                    ):
                        raw_hits.append((start, end, rule))
                    start = plain.find(lit, start + 1)

        if not raw_hits:
            return []

        def hit_priority(item: tuple[int, int, _CompiledRule]) -> tuple:
            s, e, r = item
            eff_len = len(r.expression) if r.flags.get("discontinuous") else (e - s)
            return (-eff_len, r.tier, -r.sources, s)

        raw_hits.sort(key=hit_priority)

        chosen: list[tuple[int, int, _CompiledRule]] = []
        occupied: list[tuple[int, int]] = []
        seen_urls: set[str] = set()

        for s, e, r in raw_hits:
            if any(s < oe and os < e for os, oe in occupied):
                continue
            # A point that's already listed still takes up its place, so nothing shorter matches inside it
            occupied.append((s, e))
            if r.url in seen_urls:
                continue
            chosen.append((s, e, r))
            seen_urls.add(r.url)

        if len(chosen) > max_points:
            chosen.sort(key=lambda x: (-(x[1] - x[0]), -JLPT_RANK.get(x[2].level, 0), -x[2].sources))
            chosen = chosen[:max_points]

        # Reading order (left -> right across the sentence)
        chosen.sort(key=lambda x: x[0])

        return [
            {
                "surface": plain[s:e],
                "expression": r.expression,
                "level": r.level,
                "gloss": r.gloss,
                "url": r.url,
                "start": s,
                "end": e,
            }
            for s, e, r in chosen
        ]

    def match_vocab_grammar(self, expr: str, reading: str = "") -> dict | None:
        """If a vocab word itself is a clear grammar expression in Bee's dictionary, return its metadata."""
        if not expr or expr in VOCAB_GRAMMAR_EXCLUDE:
            return None
        rec = self.by_expr.get(expr)
        if rec is None or rec.get("alias"):
            return None
        # A word in kanji alone needs the entry's reading: 風 (かぜ) isn't 〜風 (ふう)
        readings = {r.strip("～〜~ ") for r in re.split(r"[·・]", rec.get("reading") or "")}
        if reading and rec.get("reading") and KANJI_WORD_RE.fullmatch(expr) and reading not in readings:
            return None
        if len(rec.get("sources", [])) < 3:
            return None
        gloss = clean_summary(rec.get("summary", ""), expr, max_len=140)
        if not gloss:
            return None
        return {
            "expression": rec["expression"],
            "level": primary_jlpt(rec.get("levels")),
            "gloss": gloss,
            "url": self._entry_url(rec),
        }


def _highlight_sentence_html(sentence_html: str, points: list[dict]) -> str:
    """Render the plain sentence with matched grammar spans subtly underlined as clickable links."""
    plain = strip_html(sentence_html)
    if not plain or not points:
        return html.escape(plain)
    parts: list[str] = []
    pos = 0
    for p in sorted(points, key=lambda x: x["start"]):
        s, e = p["start"], p["end"]
        if s < pos or e > len(plain):
            continue
        if s > pos:
            parts.append(html.escape(plain[pos:s]))
        color, bg = JLPT_BADGE_COLORS.get(p.get("level", ""), ("#c2185b", "rgba(194,24,91,.12)"))
        tip = f"{p['expression']}: {p['gloss']}"
        parts.append(
            f'<a href="{html.escape(p["url"], quote=True)}" '
            f'title="{html.escape(tip, quote=True)}" '
            f'style="color:inherit;text-decoration:none;'
            f'background:{bg};border-bottom:2px solid {color};'
            f'border-radius:3px;padding:0 2px;">'
            f"{html.escape(plain[s:e])}</a>"
        )
        pos = e
    if pos < len(plain):
        parts.append(html.escape(plain[pos:]))
    return "".join(parts)


def _jlpt_badge_html(level: str) -> str:
    if not level:
        return ""
    color, bg = JLPT_BADGE_COLORS.get(level, ("#666", "rgba(127,127,127,.14)"))
    return (
        f'<span style="display:inline-block;font-size:0.72em;font-weight:700;'
        f'padding:1px 5px;border-radius:4px;margin-left:5px;vertical-align:middle;'
        f'color:{color};background:{bg};">{html.escape(level)}</span>'
    )


def format_grammar_breakdown_html(
    sentence_html: str,
    points: list[dict] | None,
    word_grammar: dict | None = None,
) -> str:
    """
    Build a compact, inline-styled Grammar Breakdown HTML block for `kiku_typed`'s `Glossary`.
    Uses relative sizing and translucent fills so it looks native in both light and dark modes.
    """
    blocks: list[str] = []

    if word_grammar:
        badge = _jlpt_badge_html(word_grammar.get("level", ""))
        blocks.append(
            '<div style="margin-top:6px;padding:6px 9px;border-radius:7px;'
            'background:rgba(194,24,91,.07);border:1px solid rgba(194,24,91,.2);">'
            '<span style="font-weight:700;font-size:0.82em;letter-spacing:.02em;opacity:.8;">GRAMMAR POINT</span> '
            f'<a href="{html.escape(word_grammar["url"], quote=True)}" '
            'style="font-weight:700;text-decoration:none;border-bottom:1px dotted currentColor;color:inherit;">'
            f'{html.escape(word_grammar["expression"])} ↗</a>'
            f"{badge}"
            f'<span style="opacity:.82;"> — {html.escape(word_grammar["gloss"])}</span>'
            "</div>"
        )

    if points:
        highlighted = _highlight_sentence_html(sentence_html, points)
        rows: list[str] = []
        for p in points:
            surf = p["surface"]
            expr = p["expression"]
            label = f"{surf} ({expr})" if surf != expr else expr
            badge = _jlpt_badge_html(p.get("level", ""))
            rows.append(
                '<li style="margin:3px 0;line-height:1.45;">'
                f'<a href="{html.escape(p["url"], quote=True)}" '
                'style="font-weight:700;text-decoration:none;border-bottom:1px dotted currentColor;color:inherit;">'
                f"{html.escape(label)} ↗</a>"
                f"{badge}"
                f'<span style="opacity:.82;"> — {html.escape(p["gloss"])}</span>'
                "</li>"
            )
        blocks.append(
            '<div style="margin-top:8px;padding:8px 10px;border-radius:8px;'
            'background:rgba(127,127,127,.07);border:1px solid rgba(127,127,127,.22);">'
            '<div style="font-weight:700;font-size:0.8em;letter-spacing:.03em;opacity:.75;margin-bottom:4px;">'
            "SENTENCE GRAMMAR</div>"
            f'<div style="font-size:1.05em;line-height:1.6;margin-bottom:5px;">{highlighted}</div>'
            f'<ul style="margin:0;padding-left:16px;font-size:0.9em;">{"".join(rows)}</ul>'
            '<div style="margin-top:5px;font-size:0.75em;opacity:.65;">'
            f'<a href="{GRAMMAR_SITE_BASE}en/" style="color:inherit;text-decoration:none;border-bottom:1px dotted currentColor;">'
            "Bee’s Ultimate Grammar Dictionary ↗</a></div>"
            "</div>"
        )

    return "".join(blocks)


def annotate_curriculum(curriculum: dict, matcher: GrammarMatcher, max_points: int = 5) -> tuple[dict, dict]:
    """Attach `sentence_grammar` and `word_grammar` to every vocab item in `curriculum`."""
    out = dict(curriculum)
    new_items: list[dict] = []
    stats = {
        "total_vocab": 0,
        "with_sentence": 0,
        "with_sentence_grammar": 0,
        "total_grammar_points": 0,
        "with_word_grammar": 0,
    }
    for item in curriculum["items"]:
        if item["kind"] != "vocab":
            new_items.append(item)
            continue
        stats["total_vocab"] += 1
        v = dict(item)
        wg = matcher.match_vocab_grammar(v["expr"], v["primary_reading"])
        if wg:
            v["word_grammar"] = wg
            stats["with_word_grammar"] += 1
        sent = v.get("sentence") or ""
        if sent:
            stats["with_sentence"] += 1
            pts = matcher.analyze_sentence(sent, target_expr=v["expr"], max_points=max_points)
            if pts:
                v["sentence_grammar"] = pts
                stats["with_sentence_grammar"] += 1
                stats["total_grammar_points"] += len(pts)
            else:
                v.pop("sentence_grammar", None)
        new_items.append(v)

    out["items"] = new_items
    out["grammar_stats"] = stats
    return out, stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Japanese sentence grammar using Bee's Ultimate Grammar Dictionary.")
    parser.add_argument("--grammar-dict", type=Path, default=DEFAULT_GRAMMAR_INDEX, help="Path to grammar_search_en.json")
    parser.add_argument("--sentence", type=str, default=None, help="Inspect grammar points for a single sentence")
    parser.add_argument("--curriculum", type=Path, default=None, help="Curriculum JSON to annotate with grammar breakdowns")
    parser.add_argument("--out", type=Path, default=None, help="Output path for annotated curriculum JSON (defaults to --curriculum)")
    parser.add_argument("--max-points", type=int, default=5, help="Maximum grammar points per sentence")
    args = parser.parse_args()

    matcher = GrammarMatcher(args.grammar_dict)
    if args.sentence is not None:
        pts = matcher.analyze_sentence(args.sentence, max_points=args.max_points)
        print(f"Sentence: {strip_html(args.sentence)}")
        if not pts:
            print("  (no grammar points matched)")
        for p in pts:
            print(f"  [{p['level'] or '--'}] {p['surface']} ({p['expression']}) — {p['gloss']} -> {p['url']}")
        return

    if args.curriculum is not None:
        curr = json.loads(args.curriculum.read_text(encoding="utf-8"))
        out_curr, stats = annotate_curriculum(curr, matcher, max_points=args.max_points)
        out_path = args.out or args.curriculum
        out_path.write_text(json.dumps(out_curr, ensure_ascii=False), encoding="utf-8")
        ws = max(1, stats["with_sentence"])
        avg = stats["total_grammar_points"] / max(1, stats["with_sentence_grammar"])
        print(f"Wrote {out_path}")
        print(f"  Sentences with grammar breakdown: {stats['with_sentence_grammar']} / {stats['with_sentence']} ({100 * stats['with_sentence_grammar'] / ws:.1f}%)")
        print(f"  Total grammar points linked:      {stats['total_grammar_points']} (avg {avg:.2f} / annotated sentence)")
        print(f"  Vocab words with grammar links:   {stats['with_word_grammar']} / {stats['total_vocab']}")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
