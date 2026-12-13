"""Furigana as segments: a list of [text, reading] pairs, reading "" for text that needs none.

Segments are what the card templates draw. Keeping text and readings apart lets the build
highlight the grammar by character offsets without breaking a <ruby> in half.
"""

from __future__ import annotations

import html
import re

RUBY_RE = re.compile(r"<ruby>(.*?)<rt>(.*?)</rt></ruby>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
KANJI_RE = re.compile(r"[㐀-䶿一-鿿々〆ヶ]")

Segments = list[list[str]]


def _plain(s: str) -> str:
    return html.unescape(TAG_RE.sub("", s))


def merge(segs: Segments) -> Segments:
    out: Segments = []
    for text, reading in segs:
        if not text:
            continue
        if out and not reading and not out[-1][1]:
            out[-1][0] += text
        else:
            out.append([text, reading])
    return out


def ruby_html_to_segments(markup: str) -> Segments:
    """Parse the dictionary's <ruby>base<rt>reading</rt></ruby> markup, dropping any other tags."""
    segs: Segments = []
    pos = 0
    for m in RUBY_RE.finditer(markup):
        segs.append([_plain(markup[pos : m.start()]), ""])
        segs.append([_plain(m.group(1)), _plain(m.group(2))])
        pos = m.end()
    segs.append([_plain(markup[pos:]), ""])
    return merge(segs)


def segments_text(segs: Segments) -> str:
    return "".join(t for t, _ in segs)


def slice_segments(segs: Segments, start: int, end: int) -> Segments:
    """The segments covering text[start:end]. A ruby that straddles an edge loses its reading."""
    out: Segments = []
    pos = 0
    for text, reading in segs:
        s, e = pos, pos + len(text)
        pos = e
        if e <= start or s >= end:
            continue
        a, b = max(s, start), min(e, end)
        piece = text[a - s : b - s]
        out.append([piece, reading if (a == s and b == e) else ""])
    return merge(out)


def to_ruby_html(segs: Segments) -> str:
    parts = []
    for text, reading in segs:
        t = html.escape(text)
        parts.append(f"<ruby>{t}<rt>{html.escape(reading)}</rt></ruby>" if reading else t)
    return "".join(parts)
