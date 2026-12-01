"""Jiten.moe's global word frequency list: what words, readings and rare words are chosen by, and the rank on each card."""

from __future__ import annotations

import csv
import functools
from pathlib import Path

# Jiten's global frequency list as a CSV (Word, Form, Rank). A word's forms are its readings, and
# each spelling is ranked with each of them, so the kana for 此処 doesn't count as 此処.
JITEN_CSV = Path(__file__).resolve().parent / "data" / "frequency_list_global.csv"


def kata_to_hira(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in (text or ""))


@functools.lru_cache(maxsize=2)
def load_jiten(path: Path = JITEN_CSV) -> dict[tuple[str, str], int]:
    """The rank of each (spelling, reading in hiragana)."""
    ranks: dict[tuple[str, str], int] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            # The list is in order, so the first rank is the best
            ranks.setdefault((row["Word"], kata_to_hira(row["Form"])), int(row["Rank"]))
    return ranks
