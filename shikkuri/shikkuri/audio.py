"""Sentence recordings: which sentences get one, what each file is called, and what is read out.

A recording is named after the voice and the kana it reads, so changing either makes a new file
and an old one is never reused for different text. Names start with "_" so Anki's Check Media
keeps them although only the card's script refers to them.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from .content import Content
from .ruby import Segments

VOICE = "ozfS3gQtjFX3kQyJ12dX"  # the same voice Kukkiri's word audio uses
MODEL = "eleven_v4"


def kana(segs: Segments) -> str:
    """What the voice is sent: the furigana reading, so it can't pick another reading of a kanji."""
    return "".join(reading or text for text, reading in segs)


def audio_name(spoken: str, voice: str = VOICE) -> str:
    return "_shikkuri_" + hashlib.sha1(f"{MODEL}|{voice}|{spoken}".encode()).hexdigest()[:12] + ".mp3"


def spoken_sentences(content: Content, sents, *, public: bool) -> dict[str, str]:
    """Every sentence a card can read out -> the kana to send. Contrast cards read the right answer."""
    from .corpus import PUBLIC_SOURCES

    out: dict[str, str] = {}
    for p in content.points:
        for c in [*p.meet_items, *p.catch]:
            if not public or c.src in PUBLIC_SOURCES:
                out[c.ja] = kana(sents.segs(c.src, c.ja))
        for b in p.build:
            out[b.sentence] = kana(sents.readings[b.sentence])
    for s in content.sets:
        for it in s.items:
            ja = it.sentence(it.ok)
            out[ja] = kana(sents.readings[ja])
    return out


def available(content: Content, sents, media_dir: Path, *, public: bool, voice: str = VOICE) -> dict[str, Path]:
    """Sentence -> recording on disk, for the sentences that have one in media_dir."""
    found = {}
    for ja, spoken in spoken_sentences(content, sents, public=public).items():
        path = media_dir / audio_name(spoken, voice)
        if path.exists():
            found[ja] = path
    return found
