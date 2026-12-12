#!/usr/bin/env python3
"""List the dictionary's grammar points as candidates for the deck: reports/candidates.csv.

One row per headword, with what an author needs to decide whether it earns a card: JLPT tags,
how many sources explain it, how many NINJAL sentences (which the public deck may quote) it has,
and whether the deck already teaches it. Join it with reports/frequency.csv (count_frequency.py)
to rank by how often the pattern turns up in real Japanese.

    python tools/candidates.py [--corpus PATH]
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shikkuri import CONTENT_DIR  # noqa: E402
from shikkuri.content import load_content  # noqa: E402
from shikkuri.corpus import load_corpus  # noqa: E402
from shikkuri.source import corpus_path, grammar_url  # noqa: E402

LEVELS = ["N5", "N4", "N3", "N2", "N1"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus")
    ap.add_argument("--out", default=str(ROOT / "reports" / "candidates.csv"))
    args = ap.parse_args(argv)

    corpus = load_corpus(corpus_path(args.corpus))
    taught = {p.expression: p.id for p in load_content(CONTENT_DIR / "points").points}
    rows = []
    for e in corpus.entries.values():
        if not e.sources:
            continue
        tags = Counter(e.jlpt)
        # The easiest level any source gives it: a point most books put at N4 is an N4 point.
        level = next((lv for lv in LEVELS if tags.get(lv)), "")
        rows.append({
            "expression": e.expression,
            "jlpt": level,
            "jlpt_tags": " ".join(f"{lv}×{tags[lv]}" for lv in LEVELS if tags.get(lv)),
            "sources": len(e.sources),
            "examples": e.examples,
            "ninjal_examples": e.ninjal_examples,
            "taught_as": taught.get(e.expression, ""),
            "link": grammar_url(e.expression),
        })
    rank = {lv: i for i, lv in enumerate(LEVELS)}
    rows.sort(key=lambda r: (rank.get(r["jlpt"], 9), -r["sources"], -r["examples"], r["expression"]))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    tagged = sum(1 for r in rows if r["jlpt"])
    print(f"Wrote {out}: {len(rows)} headwords with source content, {tagged} JLPT-tagged, {len(taught)} taught.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
