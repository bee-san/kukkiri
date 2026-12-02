"""Modular Kukkiri curriculum builder package."""

from __future__ import annotations

from kukkiri.curriculum.data import (
    ATOMIC_DIFF_NOTES,
    COMMON_RANK,
    FIRST_MEANING,
    FURIGANA,
    GENERIC_RADICALS,
    KEPT_WORDS,
    LEFT_OUT,
    MANABI_FIXES,
    NUM_LEVELS,
    RADICAL_NAMES,
    RARE_RANK,
    UNRANKED,
    WAVE_SIZE,
)
from kukkiri.curriculum.kanji import (
    build_kanji_metadata,
    component_label,
    compute_component_diff,
    order_kanji_anti_blindness,
)
from kukkiri.curriculum.pipeline import main
from kukkiri.curriculum.sources import (
    clean_meaning_str,
    get_meanings,
    is_potential_form,
    load_kanji_sources,
    load_manabi,
    make_furigana,
    normalize_manabi_expr,
    parse_jmdict,
)
from kukkiri.curriculum.vocab import (
    add_common_words,
    balance_levels,
    drop_rare_words,
    select_vocab_per_kanji,
)

__all__ = [
    "ATOMIC_DIFF_NOTES", "COMMON_RANK", "FIRST_MEANING", "FURIGANA", "GENERIC_RADICALS",
    "KEPT_WORDS", "LEFT_OUT", "MANABI_FIXES", "NUM_LEVELS", "RADICAL_NAMES", "RARE_RANK",
    "UNRANKED", "WAVE_SIZE", "build_kanji_metadata", "component_label", "compute_component_diff",
    "order_kanji_anti_blindness", "clean_meaning_str", "get_meanings", "is_potential_form",
    "load_kanji_sources", "load_manabi", "make_furigana", "normalize_manabi_expr", "parse_jmdict",
    "add_common_words", "balance_levels", "drop_rare_words", "select_vocab_per_kanji", "main",
]
