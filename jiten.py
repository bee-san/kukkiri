"""Jiten.moe's Global word frequency ranks: they settle which reading a word gets, and show on its card."""

from __future__ import annotations

import functools
import json
import zipfile
from pathlib import Path

JITEN_FREQ_ZIP = Path(__file__).resolve().parent / "data" / "jiten_freq_global.zip"


def kata_to_hira(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in (text or ""))


@functools.lru_cache(maxsize=2)
def load_jiten_vocab_freq(path: Path = JITEN_FREQ_ZIP) -> tuple[dict[tuple[str, str], int], dict[str, int]]:
    """Load Jiten.moe Global word frequency ranks from a Yomitan zip if present."""
    by_pair: dict[tuple[str, str], int] = {}
    by_expr: dict[str, int] = {}
    if not path.is_file():
        return by_pair, by_expr
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            if not name.startswith("term_meta_bank_") or not name.endswith(".json"):
                continue
            for row in json.loads(zf.read(name)):
                if len(row) < 3 or row[1] != "freq":
                    continue
                expr, meta = row[0], row[2]
                if not isinstance(meta, dict):
                    continue
                reading = ""
                if "frequency" in meta and isinstance(meta["frequency"], dict):
                    reading = kata_to_hira(meta.get("reading", ""))
                    val = meta["frequency"].get("value")
                else:
                    val = meta.get("value")
                if not isinstance(val, int) or val <= 0:
                    continue
                prev = by_expr.get(expr)
                if prev is None or val < prev:
                    by_expr[expr] = val
                if reading:
                    key = (expr, reading)
                    prev_p = by_pair.get(key)
                    if prev_p is None or val < prev_p:
                        by_pair[key] = val
    return by_pair, by_expr
