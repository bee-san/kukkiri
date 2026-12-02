"""Note field formatting helpers for Kanji and Vocab cards."""

from __future__ import annotations

import html
import sys

from kukkiri.jp import SOUND_RE, kata_to_hira
from kukkiri.paths import TOOLS_DIR

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
from grammar_breakdown import format_grammar_breakdown_html
from personal_dicts import shorten_main_def


def format_sentence_words(words: list[list[str]]) -> str:
    """The words in a sentence the deck hasn't taught, each `[word, reading, meaning]`."""
    return "".join(
        '<div class="kv-new-word">'
        f'<span class="kv-gram-form">{html.escape(word)}{f"（{html.escape(reading)}）" if reading else ""}</span>'
        f'<span class="kv-gram-gloss">{html.escape(meaning)}</span>'
        "</div>"
        for word, reading, meaning in words
    )


def format_clean_vocab_glossary(item: dict) -> str:
    """Clean dictionary senses + optional usage note for `kukkiri_vocab` page 2."""
    blocks = []
    if item.get("notes"):
        blocks.append(f"<div><i>Note:</i> {html.escape(item['notes'])}</div>")
    if item.get("glossary"):
        blocks.append(f"<div>{item['glossary']}</div>")
    return "".join(blocks)


def format_kanji_meta(item: dict) -> str:
    parts = []
    if item["is_joyo"]:
        g = item["grade"]
        parts.append(f"Jōyō · Grade {g}" if 1 <= g <= 6 else "Jōyō · Secondary")
    else:
        parts.append("Immersion")
    if item["strokes"]:
        parts.append(f"{item['strokes']} strokes")
    if item["jiten_rank"] and item["jiten_rank"] < 99999:
        parts.append(f"Jiten #{item['jiten_rank']}")
    return " · ".join(parts)


def format_vocab_glossary(item: dict, kanji_kw_map: dict) -> str:
    blocks = []
    k_parts = []
    for k in item["kanji"]:
        kw = kanji_kw_map.get(k, "")
        k_parts.append(f"<b>{html.escape(k)}</b> ({html.escape(kw)})" if kw else f"<b>{html.escape(k)}</b>")
    if k_parts:
        blocks.append("<div><b>Kanji:</b> " + " · ".join(k_parts) + "</div>")
    if item.get("sentence_grammar") or item.get("word_grammar"):
        gb_html = format_grammar_breakdown_html(
            item.get("sentence", ""),
            item.get("sentence_grammar"),
            item.get("word_grammar"),
        )
        if gb_html:
            blocks.append(gb_html)
    if item.get("notes"):
        blocks.append(f"<div><i>Note:</i> {html.escape(item['notes'])}</div>")
    if item.get("glossary"):
        blocks.append(f"<div>{item['glossary']}</div>")
    return "".join(blocks)


def dedup_display_readings(display_readings: list[dict]) -> list[dict]:
    """Deduplicate display_readings by (kind, label), summing pct values cleanly."""
    dedup_rdgs: list[dict] = []
    seen_rdg_idx: dict[tuple[str, str], int] = {}
    for r in display_readings:
        key_r = (r.get("kind", ""), r.get("label") or r.get("reading") or "")
        if key_r in seen_rdg_idx:
            prev = dedup_rdgs[seen_rdg_idx[key_r]]
            if r.get("pct"):
                prev["pct"] = (prev.get("pct") or 0) + r["pct"]
        else:
            seen_rdg_idx[key_r] = len(dedup_rdgs)
            dedup_rdgs.append(dict(r))
    return dedup_rdgs


def enrich_anchor_words(
    anchor_words: list[dict],
    vocab_map: dict[str, dict],
    pitch_pair: dict[tuple[str, str], str],
    personal_dicts: dict[str, dict[str, str]],
) -> list[dict]:
    """Enrich each kanji anchor word with shortened gloss, bundled word audio, and pitch."""
    enriched: list[dict] = []
    for aw in anchor_words:
        aw_copy = dict(aw)
        v_ref = vocab_map.get(aw.get("expr", ""))
        if v_ref:
            aw_copy["def"] = shorten_main_def(v_ref.get("main_def", ""), v_ref.get("in_manabi", False))
            ea_m = SOUND_RE.search(v_ref.get("expression_audio", ""))
            if ea_m:
                aw_copy["audio"] = ea_m.group(1)
            v_rdg = kata_to_hira(v_ref.get("primary_reading", ""))
            aw_pitch = (
                v_ref.get("pitch_pos")
                or pitch_pair.get((v_ref["expr"], v_rdg))
                or (personal_dicts.get(f"{v_ref['expr']}|{v_rdg}") or {}).get("pitch")
                or ""
            )
            if aw_pitch:
                aw_copy["pitch"] = str(aw_pitch)
        else:
            aw_copy["def"] = shorten_main_def(aw_copy.get("def", ""), False)
        enriched.append(aw_copy)
    return enriched
