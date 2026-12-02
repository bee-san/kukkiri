#!/usr/bin/env python3
"""
CLI entrypoint to package Kukkiri into `dist/Kukkiri.apkg` and `dist/kukkiri_gate.ankiaddon`,
and run end-to-end verification against a throwaway Anki collection.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from kukkiri.apkg import (
    DECK_NAME,
    KIKU_TYPED_ID,
    KUKKIRI_INTRO_ID,
    KUKKIRI_KANJI_ID,
    KUKKIRI_VOCAB_ID,
    add_exact_kiku_typed_notetype,
    build_apkg,
    build_keisei_phonetics,
    build_verb_pair_index,
    build_vocab_confusables,
    create_intro_notetype,
    create_kanji_notetype,
    create_vocab_notetype,
    dedup_display_readings,
    enrich_anchor_words,
    enrich_kanji_components_with_keisei,
    format_clean_vocab_glossary,
    format_kanji_hover_entry,
    format_kanji_meta,
    format_sentence_words,
    format_vocab_glossary,
    load_kanjium_pitch,
    load_kiku_typed_model,
    note_guid,
    package_addon,
    safe_json_for_script,
    verify_import_addon_and_i1,
)
from kukkiri.jp import IMG_RE, KANJI_RE as KANJI_CHAR_RE, SOUND_RE, TAG_RE, media_names
from kukkiri.paths import (
    ADDON_SRC_DIR,
    BASE_DIR,
    CACHED_KIKU_TYPED_JSON,
    DEFAULT_CURRICULUM_PATH,
    DIST_DIR,
    KANJIUM_ACCENTS_TXT,
    LIVE_ANKI_COL,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--curriculum", type=Path, default=DEFAULT_CURRICULUM_PATH)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument(
        "--media-dir",
        type=Path,
        default=None,
        help="Folder holding the audio and pictures the curriculum names",
    )
    parser.add_argument(
        "--grammar-dict",
        type=Path,
        default=None,
        help="Optional path to Bee's grammar_search_en.json to attach grammar breakdowns on the fly",
    )
    parser.add_argument(
        "--legacy-kiku",
        action="store_true",
        help="Use legacy `kiku_typed` vocab notetype instead of native `kukkiri_vocab`",
    )
    parser.add_argument("--skip-verify", action="store_true")
    args = parser.parse_args()

    apkg_path = build_apkg(
        args.curriculum,
        args.out,
        args.media_dir,
        grammar_dict=args.grammar_dict,
        legacy_kiku=args.legacy_kiku,
    )
    package_addon()
    if not args.skip_verify:
        verify_import_addon_and_i1(apkg_path, legacy_kiku=args.legacy_kiku)


if __name__ == "__main__":
    main()
