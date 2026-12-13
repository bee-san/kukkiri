"""Reading the dictionary corpus: which expressions exist, and every source's example sentences."""

from __future__ import annotations

import gzip
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .ruby import Segments, ruby_html_to_segments, segments_text

REAL_SOURCES = {
    "aiueo", "all_about_particles", "bunpou", "bunpro", "dojg", "donna_toki", "edewakaru", "hjgp",
    "hjgp_en", "imabi", "kurabete", "kurabete_joshi", "nihongo_net", "nihongo_no_mori",
    "nihongo_no_sensei", "ninjal_bunkei", "yokubi",
}
# Names content files may use for a source, besides its corpus id.
SOURCE_ALIASES = {"ninjal": "ninjal_bunkei"}
# Text from these may ship in the public deck. NINJAL's 日本語文型データベース is CC BY 4.0, and "deck"
# is text written for this deck. Every other source is a commercial book or website.
PUBLIC_SOURCES = {"deck", "ninjal_bunkei"}
CREDITS = {
    "deck": "",
    "ninjal_bunkei": "Sentence: NINJAL 日本語文型データベース (CC BY 4.0)",
}
JLPT_RE = re.compile(r"^N[1-5]$")


def canonical_source(name: str) -> str:
    return SOURCE_ALIASES.get(name, name)


@dataclass
class Entry:
    expression: str
    sources: set[str] = field(default_factory=set)
    jlpt: list[str] = field(default_factory=list)
    examples: int = 0
    ninjal_examples: int = 0


@dataclass
class Corpus:
    entries: dict[str, Entry]
    # source id -> exact Japanese text of each example -> furigana segments
    sentences: dict[str, dict[str, Segments]]
    # source id -> examples the dictionary marks as AI-generated, which never go on a card
    ai_generated: dict[str, set[str]] = field(default_factory=dict)
    # source id -> the dictionary's name for it
    labels: dict[str, str] = field(default_factory=dict)

    def credit(self, source: str) -> str:
        """The credit line a card shows for a sentence from this source ("" for deck-written)."""
        if source in CREDITS:
            return CREDITS[source]
        return f"Sentence: {self.labels.get(source, source)}"

    def has(self, expression: str) -> bool:
        return expression in self.entries

    def sentence(self, source: str, ja: str) -> Segments | None:
        return self.sentences.get(source, {}).get(ja)


# A few source sentences write the katakana long-vowel mark as a dash (スカイツリ―), or an ellipsis
# as half-width dots (･･･); quote them with ー and ……
_DASH_AS_CHOONPU = re.compile(r"(?<=[ァ-ヶ])[―‐－]")


def _fix_typos(text: str) -> str:
    return _DASH_AS_CHOONPU.sub("ー", text).replace("･･･", "……")


def load_corpus(path: Path) -> Corpus:
    raw = json.loads(gzip.open(path).read())
    entries: dict[str, Entry] = {}
    sentences: dict[str, dict[str, Segments]] = {}
    ai: dict[str, set[str]] = {}
    for e in raw["entries"]:
        ent = entries.setdefault(e["expression"], Entry(e["expression"]))
        for c in e["contributions"]:
            src = c["source"]
            if src not in REAL_SOURCES:
                continue
            ent.sources.add(src)
            if c.get("jlpt") and JLPT_RE.match(c["jlpt"]):
                ent.jlpt.append(c["jlpt"])
            exs = c.get("examples") or []
            ent.examples += len(exs)
            if src == "ninjal_bunkei":
                ent.ninjal_examples += len(exs)
            bucket = sentences.setdefault(src, {})
            for x in exs:
                ja = _fix_typos((x.get("japanese") or "").strip())
                if ja and (x.get("ai_generated") or c.get("ai_generated")):
                    ai.setdefault(src, set()).add(ja)
                if not ja or ja in bucket:
                    continue
                segs = [[_fix_typos(t), r] for t, r in ruby_html_to_segments(x.get("japanese_html") or ja)]
                bucket[ja] = segs if segments_text(segs) == ja else [[ja, ""]]
    return Corpus(entries, sentences, ai, dict(raw.get("sourceLabels") or {}))


_KANJI = re.compile(r"[\u3400-\u9fff々]")


def needs_reading(segs: Segments | None) -> bool:
    """True if a quoted sentence has kanji and the source gives it no furigana at all. (Where a
    source gives some, a bare kanji is deliberate: 「早急」の読み方って… asks for its reading.)"""
    segs = segs or []
    return any(_KANJI.search(t) for t, _ in segs) and not any(r for _, r in segs)
