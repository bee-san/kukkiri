"""Modular `.apkg` deck packager, enrichment, formatting, and verification package."""

from __future__ import annotations

from kukkiri.apkg.builder import build_apkg, package_addon
from kukkiri.apkg.enrichment import (
    build_keisei_phonetics,
    build_verb_pair_index,
    build_vocab_confusables,
    enrich_kanji_components_with_keisei,
    format_kanji_hover_entry,
    load_kanjium_pitch,
)
from kukkiri.apkg.formatting import (
    dedup_display_readings,
    enrich_anchor_words,
    format_clean_vocab_glossary,
    format_kanji_meta,
    format_sentence_words,
    format_vocab_glossary,
)
from kukkiri.apkg.notetypes import (
    DECK_NAME,
    KIKU_TYPED_ID,
    KUKKIRI_INTRO_ID,
    KUKKIRI_KANJI_ID,
    KUKKIRI_VOCAB_ID,
    add_exact_kiku_typed_notetype,
    create_intro_notetype,
    create_kanji_notetype,
    create_vocab_notetype,
    load_kiku_typed_model,
    note_guid,
    safe_json_for_script,
)
from kukkiri.apkg.verify import verify_import_addon_and_i1

__all__ = [
    "DECK_NAME",
    "KIKU_TYPED_ID",
    "KUKKIRI_INTRO_ID",
    "KUKKIRI_KANJI_ID",
    "KUKKIRI_VOCAB_ID",
    "add_exact_kiku_typed_notetype",
    "build_apkg",
    "build_keisei_phonetics",
    "build_verb_pair_index",
    "build_vocab_confusables",
    "create_intro_notetype",
    "create_kanji_notetype",
    "create_vocab_notetype",
    "dedup_display_readings",
    "enrich_anchor_words",
    "enrich_kanji_components_with_keisei",
    "format_clean_vocab_glossary",
    "format_kanji_hover_entry",
    "format_kanji_meta",
    "format_sentence_words",
    "format_vocab_glossary",
    "load_kanjium_pitch",
    "load_kiku_typed_model",
    "note_guid",
    "package_addon",
    "safe_json_for_script",
    "verify_import_addon_and_i1",
]
