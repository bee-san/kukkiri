#!/usr/bin/env python3
"""CLI entrypoint for building Kukkiri's anti-kanji-blindness curriculum (`build/curriculum.json`)."""

from __future__ import annotations

from kukkiri.curriculum import (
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
    add_common_words,
    balance_levels,
    build_kanji_metadata,
    clean_meaning_str,
    component_label,
    compute_component_diff,
    drop_rare_words,
    get_meanings,
    is_potential_form,
    load_kanji_sources,
    load_manabi as _load_manabi,
    main,
    make_furigana,
    normalize_manabi_expr,
    order_kanji_anti_blindness,
    parse_jmdict as _parse_jmdict,
    select_vocab_per_kanji,
)
from kukkiri.jp import KANA_RE, KANJI_RE, POTENTIAL, extract_word_kanji, is_kanji, kata_to_hira
from kukkiri.paths import (
    BASE_DIR,
    BUILD_DIR as OUT_DIR,
    DATA_DIR,
    JMDICT_GZ_PATH,
    KANJI_DB_PATH,
    KIKU_DB_TAR_PATH,
    MANABI_CSV_PATH,
    SIMILAR_TSV_PATH,
)


def load_manabi():
    """Thin wrapper honoring monkeypatched `MANABI_CSV_PATH` in tests."""
    return _load_manabi(MANABI_CSV_PATH)


def parse_jmdict(target_kanji: set[str], manabi: dict, jiten: dict):
    """Thin wrapper honoring monkeypatched `JMDICT_GZ_PATH` / `LEFT_OUT` in tests."""
    return _parse_jmdict(
        target_kanji,
        manabi,
        jiten,
        jmdict_path=JMDICT_GZ_PATH,
        left_out=LEFT_OUT,
    )


if __name__ == "__main__":
    main()
