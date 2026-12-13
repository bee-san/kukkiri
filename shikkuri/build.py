#!/usr/bin/env python3
"""Build Shikkuri, the grammar deck in the Kukkiri family.

    python build.py fetch       download the pinned dictionary corpus into data/
    python build.py readings    add furigana for new deck-written sentences to content/readings.json
    python build.py words       add tap-to-look-up words for new sentences to content/words.json
    python build.py check       validate content against the corpus (no Anki needed)
    python build.py build       check, then write dist/Shikkuri.apkg and re-import it to verify

`--personal` also reads local/, where sentences from the commercial sources may go, with their
furigana and word lookups in local/readings.json and local/words.json (never content/). A
personal build is for your own use only and is written to dist/Shikkuri-personal.apkg.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from shikkuri import CONTENT_DIR, DATA_DIR, DIST_DIR, LOCAL_CONTENT_DIR, ROOT as ROOT_DIR  # noqa: E402
from shikkuri.content import ContentError, load_content, validate  # noqa: E402
from shikkuri.corpus import load_corpus  # noqa: E402
from shikkuri.curriculum import CurriculumError, plan  # noqa: E402
from shikkuri.corpus import needs_reading  # noqa: E402
from shikkuri.furigana import fill_readings, load_readings  # noqa: E402
from shikkuri.lookup import fill_words, load_words  # noqa: E402
from shikkuri.source import corpus_path, fetch_corpus  # noqa: E402

READINGS = CONTENT_DIR / "readings.json"
WORDS = CONTENT_DIR / "words.json"
LOCAL_READINGS = LOCAL_CONTENT_DIR / "readings.json"
LOCAL_WORDS = LOCAL_CONTENT_DIR / "words.json"


def _content(personal: bool):
    dirs = [CONTENT_DIR / "points", CONTENT_DIR / "sets"]
    if personal:
        dirs.append(LOCAL_CONTENT_DIR)
    return load_content(*dirs)


def cmd_fetch(args) -> int:
    path = fetch_corpus(DATA_DIR / "corpus.json.gz")
    print(f"Corpus ready at {path}")
    return 0


def _readings(personal: bool) -> dict:
    """Furigana for deck-written sentences, and for quoted ones whose source gives none."""
    if not personal:
        return load_readings(READINGS)
    return {**load_readings(LOCAL_READINGS), **load_readings(READINGS)}


def _words(personal: bool) -> dict:
    if not personal:
        return load_words(WORDS)
    return {**load_words(LOCAL_WORDS), **load_words(WORDS)}


def cmd_readings(args) -> int:
    content = _content(args.personal)
    corpus = load_corpus(corpus_path(args.corpus))
    need = content.deck_sentences() + [ja for src, ja in content.quoted_sentences()
                                       if needs_reading(corpus.sentence(src, ja))]
    target = LOCAL_READINGS if args.personal else READINGS
    known = load_readings(READINGS) if args.personal else None
    target.parent.mkdir(parents=True, exist_ok=True)
    added = fill_readings(need, target, known)
    print(f"Added furigana for {added} new sentence(s) to {target.relative_to(ROOT_DIR)}.")
    if added:
        print("Check the new entries by eye before committing: the tagger is good, not perfect.")
    return 0


def cmd_words(args) -> int:
    content = _content(args.personal)
    target = LOCAL_WORDS if args.personal else WORDS
    known = load_words(WORDS) if args.personal else None
    target.parent.mkdir(parents=True, exist_ok=True)
    added = fill_words(content.card_sentences(), target, DATA_DIR / "JMdict_e.gz", known)
    print(f"Added word lookups for {added} new sentence(s) to {target.relative_to(ROOT_DIR)}.")
    return 0


def _checked(args):
    content = _content(args.personal)
    corpus = load_corpus(corpus_path(args.corpus))
    readings = _readings(args.personal)
    errors, warnings = validate(content, corpus, readings, public=not args.personal)
    words = _words(args.personal)
    unlooked = [x for x in content.card_sentences() if x not in words]
    if unlooked:
        errors.append(f"{len(unlooked)} sentence(s) have no word lookups, e.g. 「{unlooked[0]}」; run `make words`")
    p = None
    if not errors:
        try:
            p = plan(content)
        except CurriculumError as e:
            errors.append(str(e))
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"{len(content.points)} points, {len(content.sets)} contrast sets, "
          f"{sum(len(x.catch) for x in content.points)} catch sentences, "
          f"{sum(len(x.build) for x in content.points)} build sentences: "
          f"{len(errors)} error(s), {len(warnings)} warning(s).")
    return content, corpus, readings, p, errors


def cmd_check(args) -> int:
    *_, errors = _checked(args)
    return 1 if errors else 0


def cmd_build(args) -> int:
    from shikkuri.package import build_apkg, verify_apkg
    from shikkuri.render import Sentences

    content, corpus, readings, p, errors = _checked(args)
    if errors:
        return 1
    out = Path(args.out) if args.out else DIST_DIR / ("Shikkuri-personal.apkg" if args.personal else "Shikkuri.apkg")
    sents = Sentences(corpus, readings, words=_words(args.personal))
    media = []
    if args.audio:
        from shikkuri.audio import available

        found = available(content, sents, Path(args.audio), public=not args.personal)
        sents.audio = {ja: path.name for ja, path in found.items()}
        media = sorted(set(found.values()))
        print(f"Audio: {len(found)} sentences have a recording in {args.audio}.")
    stats = build_apkg(content, p, sents, out, public=not args.personal, media=media)
    print(f"Wrote {out}: {stats.points} grammar notes, {stats.sets} contrast notes, "
          f"{stats.cards} cards ({stats.build_cards} Build).")
    problems = verify_apkg(out, stats)
    for x in problems:
        print(f"verify: {x}")
    if problems:
        return 1
    print("Verified: imports cleanly into an empty collection.")
    if args.personal:
        print("This is a personal build. It contains commercial sentences: do not share it.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", help="corpus.json.gz, or a clone of bees-ultimate-grammar-dictionary (default: data/corpus.json.gz)")
    ap.add_argument("--personal", action="store_true", help="also read local/ (never publish the result)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch")
    sub.add_parser("readings")
    sub.add_parser("words")
    sub.add_parser("check")
    b = sub.add_parser("build")
    b.add_argument("--out", help="where to write the .apkg")
    b.add_argument("--audio", help="a folder of recordings from tools/tts_audio.py; sentences that have one get a play button")
    args = ap.parse_args(argv)
    try:
        return {"fetch": cmd_fetch, "readings": cmd_readings, "words": cmd_words, "check": cmd_check, "build": cmd_build}[args.cmd](args)
    except ContentError as e:
        print(f"error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
