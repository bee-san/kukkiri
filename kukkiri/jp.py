"""Shared Japanese text, kana/kanji, and Anki media helpers."""

from __future__ import annotations

import re

# Character & markup patterns
KANJI_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
KANA_RE = re.compile(r"^[\u3040-\u309f\u30a0-\u30ffー]+$")
SOUND_RE = re.compile(r"\[sound:([^\]]+)\]")
IMG_RE = re.compile(r"""<img[^>]*\bsrc=["']([^"']+)["']""")
TAG_RE = re.compile(r"<[^>]+>")

SMALL_KANA = frozenset("ぁぃぅぇぉゃゅょゎァィゥェォャュョヮ")
MORA_BASE_RE = re.compile(r"[\u3041-\u3096\u30a1-\u30f6ー]")

# What a potential る-verb ends in before る -> the base う-verb ending (言える -> 言う)
POTENTIAL: dict[str, str] = dict(zip("えけげせてねべめれ", "うくぐすつぬぶむる"))


def kata_to_hira(text: str) -> str:
    """Convert katakana characters (ァ..ヶ) to hiragana."""
    return "".join(
        chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c
        for c in (text or "")
    )


def hira_to_kata(text: str) -> str:
    """Convert hiragana characters (ぁ..ゖ) to katakana."""
    return "".join(
        chr(ord(c) + 0x60) if 0x3041 <= ord(c) <= 0x3096 else c
        for c in (text or "")
    )


def is_kanji(ch: str) -> bool:
    """Return True if `ch` is a CJK Unified Ideograph (BMP or Extension A)."""
    code = ord(ch)
    return (0x4E00 <= code <= 0x9FFF) or (0x3400 <= code <= 0x4DBF)


def extract_word_kanji(expr: str) -> list[str]:
    """Extract distinct kanji in order of appearance, resolving 々 to the preceding kanji."""
    seen: set[str] = set()
    res: list[str] = []
    prev: str | None = None
    for ch in expr:
        if is_kanji(ch):
            prev = ch
            if ch not in seen:
                seen.add(ch)
                res.append(ch)
        elif ch == "々" and prev:
            pass
    return res


def mora_count(kana: str) -> int:
    """Count Japanese moras in a kana reading (small yōon kana merge with preceding mora)."""
    s = kata_to_hira(kana)
    return sum(1 for c in s if MORA_BASE_RE.match(c) and c not in SMALL_KANA)


def strip_html(text: str) -> str:
    """Remove HTML tags from `text`."""
    return TAG_RE.sub("", text or "")


def media_names(fields: str) -> list[str]:
    """Return all sound and image filenames referenced in Anki field markup."""
    return SOUND_RE.findall(fields) + IMG_RE.findall(fields)
