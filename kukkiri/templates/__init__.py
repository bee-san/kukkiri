"""Modular card templates, CSS, and JS for Kukkiri's three note types."""

from __future__ import annotations

from kukkiri.templates.intro import (
    KUKKIRI_FINALE_CARD,
    KUKKIRI_INTRO_BACK,
    KUKKIRI_INTRO_CARDS,
    KUKKIRI_INTRO_CSS,
    KUKKIRI_INTRO_FIELDS,
    KUKKIRI_INTRO_FRONT,
    KUKKIRI_INTRO_MODEL_NAME,
    KUKKIRI_INTRO_TEMPLATES,
    KUKKIRI_TRACKER_JS,
    build_level_milestone_card,
)
from kukkiri.templates.kanji import (
    KIKU_TYPED_KANJI_FIELDS,
    KIKU_TYPED_KANJI_MODEL_NAME,
    KIKU_TYPED_KANJI_TEMPLATES,
    MEANING_BACK,
    MEANING_FRONT,
    READING_BACK,
    READING_FRONT,
    TWIN_PICKER_BACK,
    TWIN_PICKER_FRONT,
)
from kukkiri.templates.kanji_css import KIKU_TYPED_KANJI_CSS
from kukkiri.templates.kanji_js import SHARED_KWK_CORE_JS
from kukkiri.templates.shared import (
    SHARED_FONT_FACES_CSS,
    SHARED_FONT_JS,
    SHARED_KANA_JS,
    SHARED_LVL_DECORATE_JS,
    SHARED_TYPEANS_JS,
    SHARED_UTIL_JS,
)
from kukkiri.templates.vocab import (
    KUKKIRI_VOCAB_FIELDS,
    KUKKIRI_VOCAB_MODEL_NAME,
    KUKKIRI_VOCAB_TEMPLATES,
    VOCAB_BACK,
    VOCAB_FRONT,
)
from kukkiri.templates.vocab_css import KUKKIRI_VOCAB_CSS
from kukkiri.templates.vocab_js import SHARED_VOCAB_JS

__all__ = [
    "SHARED_FONT_FACES_CSS",
    "SHARED_UTIL_JS",
    "SHARED_FONT_JS",
    "SHARED_TYPEANS_JS",
    "SHARED_KANA_JS",
    "SHARED_LVL_DECORATE_JS",
    "KUKKIRI_INTRO_MODEL_NAME",
    "KUKKIRI_INTRO_FIELDS",
    "KUKKIRI_INTRO_FRONT",
    "KUKKIRI_TRACKER_JS",
    "KUKKIRI_INTRO_BACK",
    "KUKKIRI_INTRO_CSS",
    "KUKKIRI_INTRO_TEMPLATES",
    "KUKKIRI_INTRO_CARDS",
    "KUKKIRI_FINALE_CARD",
    "build_level_milestone_card",
    "KIKU_TYPED_KANJI_MODEL_NAME",
    "KIKU_TYPED_KANJI_FIELDS",
    "SHARED_KWK_CORE_JS",
    "MEANING_FRONT",
    "MEANING_BACK",
    "READING_FRONT",
    "READING_BACK",
    "TWIN_PICKER_FRONT",
    "TWIN_PICKER_BACK",
    "KIKU_TYPED_KANJI_CSS",
    "KIKU_TYPED_KANJI_TEMPLATES",
    "KUKKIRI_VOCAB_MODEL_NAME",
    "KUKKIRI_VOCAB_FIELDS",
    "SHARED_VOCAB_JS",
    "VOCAB_FRONT",
    "VOCAB_BACK",
    "KUKKIRI_VOCAB_CSS",
    "KUKKIRI_VOCAB_TEMPLATES",
]
