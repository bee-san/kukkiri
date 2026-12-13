#!/usr/bin/env python3
"""Write every sentence the deck wrote itself to a CSV for a native speaker to check.

NINJAL sentences are real Japanese and are left out. Each Build row spells out every
answer the card accepts as a whole sentence, so a form that breaks the frame shows up.
The reviewer fills in the last two columns.

    python tools/native_check.py            # writes reports/native-check.csv
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shikkuri import CONTENT_DIR  # noqa: E402
from shikkuri.content import load_content  # noqa: E402

OUT = ROOT / "reports" / "native-check.csv"
HEAD = ["kind", "point or set", "Japanese", "English", "also accepted (whole sentences)",
        "natural? (y / n / unsure)", "comment"]


def rows(content):
    for p in content.points:
        for m in p.meet_items:
            if m.src == "deck":
                yield ["Meet", p.id, m.ja, m.en, ""]
        for c in p.catch:
            if c.src == "deck":
                yield ["Catch", p.id, c.ja, c.en, ""]
        for b in p.build:
            others = [b.before + a + b.after for a in b.answers[1:] + b.also]
            close = [f"{b.before}{c.text}{b.after}  (close: {c.note})" for c in b.close]
            yield ["Build", p.id, b.sentence, b.cue, "\n".join(others + close)]
    for s in content.sets:
        for it in s.items:
            wrong = [f"✗ {it.sentence(o)}" for o in it.no]
            yield ["Tell apart", s.id, it.sentence(it.ok), it.en, "\n".join(wrong)]


def main() -> None:
    content = load_content(CONTENT_DIR)
    OUT.parent.mkdir(exist_ok=True)
    out = list(rows(content))
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        for r in out:
            w.writerow(r + ["", ""])
    kinds = {}
    for r in out:
        kinds[r[0]] = kinds.get(r[0], 0) + 1
    print(f"Wrote {OUT.relative_to(ROOT)}: " + ", ".join(f"{n} {k}" for k, n in kinds.items()))


if __name__ == "__main__":
    main()
