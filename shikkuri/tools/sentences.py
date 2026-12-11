#!/usr/bin/env python3
"""Print every NINJAL sentence the dictionary has for a headword, the ones an author may quote.

Each line shows the sense NINJAL files it under, the exact sentence (copy it as is), and
whether the deck already uses it.

    python tools/sentences.py ている
    python tools/sentences.py --point te-iru
"""

from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shikkuri import CONTENT_DIR  # noqa: E402
from shikkuri.content import load_content  # noqa: E402
from shikkuri.source import corpus_path  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("expression", nargs="?", help="A dictionary headword, e.g. ている")
    ap.add_argument("--point", help="A point id; its expression is looked up")
    ap.add_argument("--corpus", type=Path, default=None)
    args = ap.parse_args()

    content = load_content(CONTENT_DIR)
    expression = args.expression
    if args.point:
        expression = content.point(args.point).expression
    if not expression:
        ap.error("give an expression or --point")
    used = {}
    for p in content.points:
        for c in [*p.meet_items, *p.catch]:
            used[c.ja] = p.id

    raw = json.loads(gzip.open(args.corpus or corpus_path()).read())
    n = 0
    for e in raw["entries"]:
        if e["expression"] != expression:
            continue
        for c in e["contributions"]:
            if c["source"] != "ninjal_bunkei":
                continue
            senses = ((c.get("provenance") or {}).get("ninjalEntry") or {}).get("senses") or []
            label = {}
            for s in senses:
                for con in s.get("connections") or []:
                    for x in con.get("examples") or []:
                        label[x["index"]] = f'{s.get("category", "")} {con.get("connectionType", "")}'.strip()
            for i, x in enumerate(c.get("examples") or []):
                ja = (x.get("japanese") or "").strip()
                mark = f"  [used by {used[ja]}]" if ja in used else ""
                print(f"{label.get(i, '?')}\t{ja}{mark}")
                n += 1
    if not n:
        print(f"No NINJAL sentences for {expression}", file=sys.stderr)


if __name__ == "__main__":
    main()
