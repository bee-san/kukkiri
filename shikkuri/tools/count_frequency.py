#!/usr/bin/env python3
"""Count how often each grammar point turns up in a body of Japanese text: reports/frequency.csv.

The deck's order should follow what learners will meet. Point this at subtitles or other text
you have (one sentence per line, .txt or .srt/.ass with the markup stripped); nothing here is
downloaded, and the text never leaves your machine. It reuses Kukkiri's matcher, so it needs
Kukkiri's grammar index (`python ../fetch_datasets.py` from the Kukkiri root).

    python tools/count_frequency.py subs/*.txt
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KUKKIRI = ROOT.parent
sys.path.insert(0, str(KUKKIRI / "tools"))

TIMING = re.compile(r"^\d+$|-->|^\s*$|^\[|^Dialogue:|^Format:|^Style:")
TAGS = re.compile(r"\{[^}]*\}|<[^>]+>")


def sentences(path: Path):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("Dialogue:"):
            line = line.split(",", 9)[-1]
        elif TIMING.search(line):
            continue
        line = TAGS.sub("", line).replace("\\N", " ").strip()
        if re.search(r"[぀-ヿ一-鿿]", line):
            yield line


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--out", default=str(ROOT / "reports" / "frequency.csv"))
    args = ap.parse_args(argv)
    try:
        from grammar_breakdown import GrammarMatcher
    except ImportError as exc:
        raise SystemExit(f"Needs Kukkiri's tools/grammar_breakdown.py: {exc}")
    matcher = GrammarMatcher()

    hits: Counter[str] = Counter()
    lines = 0
    for f in args.files:
        for s in sentences(f):
            lines += 1
            for m in matcher.analyze_sentence(s, max_points=20):
                hits[m["expression"]] += 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["expression", "hits", "per_1000_lines"])
        for expr, n in hits.most_common():
            w.writerow([expr, n, f"{1000 * n / max(lines, 1):.2f}"])
    print(f"Wrote {out}: {len(hits)} grammar points over {lines} lines.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
