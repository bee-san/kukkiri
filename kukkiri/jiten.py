"""Jiten.moe's global word frequency list loader."""

from __future__ import annotations

import csv
import functools
from pathlib import Path

from kukkiri.jp import kata_to_hira
from kukkiri.paths import JITEN_CSV


@functools.lru_cache(maxsize=2)
def load_jiten(path: Path = JITEN_CSV) -> dict[tuple[str, str], int]:
    """The rank of each (spelling, reading in hiragana)."""
    ranks: dict[tuple[str, str], int] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            # The list is in order, so the first rank is the best
            ranks.setdefault((row["Word"], kata_to_hira(row["Form"])), int(row["Rank"]))
    return ranks
