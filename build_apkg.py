#!/usr/bin/env python3
"""
Package the Kukkiri (くっきり) anti-kanji-blindness Japanese Kanji + Vocab deck
into `dist/Kukkiri.apkg` and the optional `Kukkiri Gate` add-on into
`dist/kukkiri_gate.ankiaddon`, then run full end-to-end verification against a
throwaway copy of the user's Anki collection.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import html
import json
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

from anki.collection import Collection, ExportAnkiPackageOptions, ImportAnkiPackageRequest

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CURRICULUM_PATH = BASE_DIR / "build" / "curriculum.json"
DIST_DIR = BASE_DIR / "dist"
DIST_DIR.mkdir(parents=True, exist_ok=True)
ADDON_SRC_DIR = BASE_DIR / "addon" / "kukkiri_gate"

LIVE_ANKI_COL = Path("/home/bee/.local/share/Anki2/User 1/collection.anki2")
CACHED_KIKU_TYPED_JSON = BASE_DIR / "kiku_typed_model.json"
JITEN_FREQ_ZIP = BASE_DIR / "data" / "jiten_freq_global.zip"
KANJIUM_ACCENTS_TXT = BASE_DIR / "data" / "kanjium_accents.txt"

KIKU_TYPED_ID = 1793694075827
# Deterministic stable IDs for Kukkiri notetypes
KUKKIRI_KANJI_ID = 1796100420001
KUKKIRI_INTRO_ID = 1796100420002
KUKKIRI_VOCAB_ID = 1796100420003
DECK_NAME = "Kukkiri"

SOUND_RE = re.compile(r"\[sound:([^\]]+)\]")
IMG_RE = re.compile(r"""<img[^>]*\bsrc=["']([^"']+)["']""")
KANJI_CHAR_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
TAG_RE = re.compile(r"<[^>]+>")

sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "tools"))
import templates
from grammar_breakdown import GrammarMatcher, format_grammar_breakdown_html


def media_names(fields: str) -> list[str]:
    """The sound and picture files a note's fields name."""
    return SOUND_RE.findall(fields) + IMG_RE.findall(fields)


def note_guid(kind: str, key: str) -> str:
    """
    A note's ID, the same in every build. Anki tells notes apart by it, so a newer deck
    imported over an older one updates its notes instead of adding them all again.

    `kind` is "kanji", "vocab" or "slide", and `key` the kanji, the word, or the slide's
    place ("intro 1", "level 12"). Never change how the ID is worked out: every note
    would count as a new one.
    """
    # NFC, as Anki stores a note's text.
    key = unicodedata.normalize("NFC", key)
    return hashlib.sha256(f"kukkiri {kind} {key}".encode("utf-8")).hexdigest()[:16]


def safe_json_for_script(obj) -> str:
    """Serialize JSON safely for embedding inside <script type='application/json'>."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def load_kiku_typed_model(tmp_dir: Path) -> dict:
    """
    Load exact `kiku_typed` notetype JSON. Snapshots it cleanly from a read-only copy
    of the local collection if present so the repo stays reproducible on any machine.
    """
    if LIVE_ANKI_COL.exists():
        copy_path = tmp_dir / "bee_readonly_copy.anki2"
        shutil.copy2(LIVE_ANKI_COL, copy_path)
        col = Collection(str(copy_path))
        try:
            m = col.models.by_name("kiku_typed")
            assert m is not None, "Could not find kiku_typed in copied collection!"
            model_dict = dict(m)
        finally:
            col.close()
        CACHED_KIKU_TYPED_JSON.write_text(
            json.dumps(model_dict, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return model_dict
    assert CACHED_KIKU_TYPED_JSON.exists(), "kiku_typed_model.json missing and no local Anki DB found"
    return json.loads(CACHED_KIKU_TYPED_JSON.read_text(encoding="utf-8"))


def _assign_stable_notetype_id(col: Collection, name: str, target_id: int, mod: int | None = None):
    created = col.models.by_name(name)
    assert created is not None, f"Notetype {name} missing"
    old_id = created["id"]
    if old_id != target_id:
        if mod is not None:
            col.db.execute("UPDATE notetypes SET id=?, mtime_secs=? WHERE id=?", target_id, mod, old_id)
        else:
            col.db.execute("UPDATE notetypes SET id=? WHERE id=?", target_id, old_id)
        col.db.execute("UPDATE fields SET ntid=? WHERE ntid=?", target_id, old_id)
        col.db.execute("UPDATE templates SET ntid=? WHERE ntid=?", target_id, old_id)
        col.models._clear_cache()
    elif mod is not None:
        col.db.execute("UPDATE notetypes SET mtime_secs=? WHERE id=?", mod, target_id)
        col.models._clear_cache()
    return col.models.get(target_id)


def _stable_i64(label: str) -> int:
    """Deterministic signed 64-bit ID for Anki notetype fields and templates."""
    val = int.from_bytes(hashlib.sha256(label.encode("utf-8")).digest()[:8], "big")
    return val - (1 << 64) if val >= (1 << 63) else val


def _stable_notetype_mod(name: str, fields: list[str], tmpls: list[dict], css: str) -> int:
    """Deterministic mtime_secs derived from notetype content so re-imports never create `+` duplicates."""
    h = hashlib.sha256(
        json.dumps([name, fields, tmpls, css], ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).digest()
    # Map into a valid past Unix timestamp range [1700000000, 1767000000)
    return 1_700_000_000 + (int.from_bytes(h[:4], "big") % 67_000_000)


def _create_kukkiri_notetype(
    col: Collection,
    name: str,
    target_id: int,
    fields: list[str],
    tmpls: list[dict],
    css: str,
) -> dict:
    mm = col.models
    model = mm.new(name)
    model["css"] = css
    model["sortf"] = 0
    for fname in fields:
        f = mm.new_field(fname)
        f["id"] = _stable_i64(f"kukkiri field {name} {fname}")
        mm.add_field(model, f)
    for tmpl_def in tmpls:
        t = mm.new_template(tmpl_def["name"])
        t["id"] = _stable_i64(f"kukkiri tmpl {name} {tmpl_def['name']}")
        t["qfmt"] = tmpl_def["qfmt"]
        t["afmt"] = tmpl_def["afmt"]
        mm.add_template(model, t)
    mm.add(model)
    mod = _stable_notetype_mod(name, fields, tmpls, css)
    return _assign_stable_notetype_id(col, name, target_id, mod=mod)


def create_kanji_notetype(col: Collection) -> dict:
    return _create_kukkiri_notetype(
        col,
        templates.KIKU_TYPED_KANJI_MODEL_NAME,
        KUKKIRI_KANJI_ID,
        templates.KIKU_TYPED_KANJI_FIELDS,
        templates.KIKU_TYPED_KANJI_TEMPLATES,
        templates.KIKU_TYPED_KANJI_CSS,
    )


def create_intro_notetype(col: Collection) -> dict:
    return _create_kukkiri_notetype(
        col,
        templates.KUKKIRI_INTRO_MODEL_NAME,
        KUKKIRI_INTRO_ID,
        templates.KUKKIRI_INTRO_FIELDS,
        templates.KUKKIRI_INTRO_TEMPLATES,
        templates.KUKKIRI_INTRO_CSS,
    )


def create_vocab_notetype(col: Collection) -> dict:
    return _create_kukkiri_notetype(
        col,
        templates.KUKKIRI_VOCAB_MODEL_NAME,
        KUKKIRI_VOCAB_ID,
        templates.KUKKIRI_VOCAB_FIELDS,
        templates.KUKKIRI_VOCAB_TEMPLATES,
        templates.KUKKIRI_VOCAB_CSS,
    )


def _kata_to_hira(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in (text or ""))


@functools.lru_cache(maxsize=2)
def load_jiten_vocab_freq(path: Path = JITEN_FREQ_ZIP) -> tuple[dict[tuple[str, str], int], dict[str, int]]:
    """Load Jiten.moe Global word frequency ranks from a Yomitan zip if present."""
    by_pair: dict[tuple[str, str], int] = {}
    by_expr: dict[str, int] = {}
    if not path.is_file():
        return by_pair, by_expr
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            if not name.startswith("term_meta_bank_") or not name.endswith(".json"):
                continue
            for row in json.loads(zf.read(name)):
                if len(row) < 3 or row[1] != "freq":
                    continue
                expr, meta = row[0], row[2]
                if not isinstance(meta, dict):
                    continue
                reading = ""
                if "frequency" in meta and isinstance(meta["frequency"], dict):
                    reading = _kata_to_hira(meta.get("reading", ""))
                    val = meta["frequency"].get("value")
                else:
                    val = meta.get("value")
                if not isinstance(val, int) or val <= 0:
                    continue
                prev = by_expr.get(expr)
                if prev is None or val < prev:
                    by_expr[expr] = val
                if reading:
                    key = (expr, reading)
                    prev_p = by_pair.get(key)
                    if prev_p is None or val < prev_p:
                        by_pair[key] = val
    return by_pair, by_expr


@functools.lru_cache(maxsize=2)
def load_kanjium_pitch(path: Path = KANJIUM_ACCENTS_TXT) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """Load primary pitch accent positions from Kanjium's accents.txt if present."""
    by_pair: dict[tuple[str, str], str] = {}
    by_expr: dict[str, str] = {}
    if not path.is_file():
        return by_pair, by_expr
    with path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t")
            if len(parts) < 3:
                continue
            expr, rdg, pos = parts[0], _kata_to_hira(parts[1]), parts[2].strip()
            m = re.search(r"\d+", pos)
            if not m:
                continue
            first = m.group(0)
            by_pair.setdefault((expr, rdg), first)
            by_expr.setdefault(expr, first)
    return by_pair, by_expr


def format_kanji_hover_entry(k_item: dict) -> dict:
    """Compact offline metadata for Kiku-style hover-over-kanji popovers."""
    rdgs = []
    for r in (k_item.get("display_readings") or [])[:3]:
        lbl = r.get("label") or r.get("reading") or ""
        pct = r.get("pct")
        if lbl:
            rdgs.append(f"{lbl} {pct}%" if pct else lbl)
    parts = [
        {"g": c.get("g") or c.get("glyph") or "", "n": c.get("n") or c.get("name") or ""}
        for c in (k_item.get("components") or [])[:4]
        if (c.get("g") or c.get("glyph"))
    ]
    diff = ""
    confs = k_item.get("confusables") or []
    if confs:
        c0 = confs[0]
        if c0.get("note"):
            diff = c0["note"]
        elif c0.get("selfDiff") and c0.get("twinDiff"):
            sd = c0["selfDiff"][0]
            td = c0["twinDiff"][0]
            diff = f"{k_item['kanji']} has {sd['g']} ({sd['n']}); {c0['k']} has {td['g']} ({td['n']})"
    words = [
        [w["expr"], w["rdg"]]
        for w in (k_item.get("anchor_words") or [])[:3]
        if w.get("expr")
    ]
    return {
        "kw": k_item.get("keyword", ""),
        "lv": k_item.get("level", 0),
        "rdgs": " · ".join(rdgs),
        "parts": parts,
        "diff": diff,
        "words": words,
    }


def build_vocab_confusables(item: dict, kanji_map: dict[str, dict], vocab_map: dict[str, dict]) -> list[dict]:
    """Find real twin-word lookalikes formed by swapping one kanji for its visual twin."""
    expr = item["expr"]
    acc = {_kata_to_hira(r) for r in item.get("accepted_readings") or [item.get("primary_reading", "")]}
    out: list[dict] = []
    seen: set[str] = {expr}

    for k in item.get("kanji") or []:
        ki = kanji_map.get(k)
        if not ki:
            continue
        for tw in ki.get("confusables") or []:
            tk = tw.get("k") or ""
            if not tk or tk == k:
                continue
            alt_expr = expr.replace(k, tk)
            if alt_expr in seen or alt_expr not in vocab_map:
                continue
            tv = vocab_map[alt_expr]
            tv_rdgs = [_kata_to_hira(r) for r in tv.get("accepted_readings") or [tv.get("primary_reading", "")]]
            if any(r in acc for r in tv_rdgs):
                continue
            seen.add(alt_expr)

            self_diff = tw.get("selfDiff") or []
            twin_diff = tw.get("twinDiff") or []
            sd = next((x for x in self_diff if x.get("g") != tk), self_diff[0] if self_diff else None)
            td = next((x for x in twin_diff if x.get("g") != k), twin_diff[0] if twin_diff else None)

            out.append(
                {
                    "word": alt_expr,
                    "reading": tv.get("primary_reading", ""),
                    "readings": tv_rdgs,
                    "def": tv.get("main_def", ""),
                    "selfK": k,
                    "selfKw": ki.get("keyword", ""),
                    "selfRad": sd.get("g", "") if sd else "",
                    "selfRadName": sd.get("n", "") if sd else "",
                    "twinK": tk,
                    "twinKw": tw.get("kw", ""),
                    "twinRad": td.get("g", "") if td else "",
                    "twinRadName": td.get("n", "") if td else "",
                    "note": tw.get("note", ""),
                }
            )
            if len(out) >= 4:
                return out
    return out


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


def add_exact_kiku_typed_notetype(col: Collection, kiku_typed_model: dict) -> dict:
    mm = col.models
    m = json.loads(json.dumps(kiku_typed_model))
    orig_mod = m.get("mod", 0)
    m["id"] = 0
    mm.add(m)
    res = _assign_stable_notetype_id(col, "kiku_typed", KIKU_TYPED_ID, mod=orig_mod)
    assert res is not None and res["name"] == "kiku_typed"
    return res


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


def build_apkg(
    curriculum_path: Path = DEFAULT_CURRICULUM_PATH,
    out_path: Path | None = None,
    media_dir: Path | None = None,
    grammar_dict: Path | None = None,
    legacy_kiku: bool = False,
) -> Path:
    data = json.loads(curriculum_path.read_text(encoding="utf-8"))
    items = data["items"]
    if grammar_dict is not None:
        matcher = GrammarMatcher(grammar_dict)
        for item in items:
            if item["kind"] != "vocab":
                continue
            if "word_grammar" not in item:
                wg = matcher.match_vocab_grammar(item["expr"])
                if wg:
                    item["word_grammar"] = wg
            if item.get("sentence") and "sentence_grammar" not in item:
                pts = matcher.analyze_sentence(item["sentence"], target_expr=item["expr"])
                if pts:
                    item["sentence_grammar"] = pts

    kanji_map = {x["kanji"]: x for x in items if x["kind"] == "kanji"}
    vocab_map = {x["expr"]: x for x in items if x["kind"] == "vocab"}
    kanji_kw_map = {k: v["keyword"] for k, v in kanji_map.items()}
    kanji_hover_cache = {k: format_kanji_hover_entry(v) for k, v in kanji_map.items()}
    jiten_pair, jiten_expr = load_jiten_vocab_freq()
    pitch_pair, pitch_expr = load_kanjium_pitch()

    unlock_counts: dict[str, int] = {}
    for x in items:
        if x["kind"] == "vocab":
            uk = x["unlock_kanji"]
            unlock_counts[uk] = unlock_counts.get(uk, 0) + 1

    apkg_path = out_path or (DIST_DIR / "Kukkiri.apkg")

    with tempfile.TemporaryDirectory(prefix="kukkiri_build_") as tmp:
        tmp_dir = Path(tmp)
        kiku_typed_model = None
        if legacy_kiku:
            print("1. Loading legacy `kiku_typed` notetype...")
            kiku_typed_model = load_kiku_typed_model(tmp_dir)
        else:
            print("1. Creating native `kukkiri_vocab`, `kukkiri_kanji`, and `kukkiri_intro` notetypes...")

        build_col_path = tmp_dir / "build.anki2"
        col = Collection(str(build_col_path))
        try:
            did = col.decks.id(DECK_NAME)
            if legacy_kiku:
                assert kiku_typed_model is not None
                vocab_model = add_exact_kiku_typed_notetype(col, kiku_typed_model)
                vocab_field_names = [f["name"] for f in vocab_model["flds"]]
                assert vocab_field_names[0] == "Expression"
                assert vocab_field_names[23] == "AcceptedReadings"
            else:
                vocab_model = create_vocab_notetype(col)
                vocab_field_names = [f["name"] for f in vocab_model["flds"]]
                assert vocab_field_names[0] == "Expression"
            kanji_model = create_kanji_notetype(col)
            intro_model = create_intro_notetype(col)

            due_counter = 1

            def add_slide_note(card_def: dict, tags: list[str], key: str) -> None:
                nonlocal due_counter
                note = col.new_note(intro_model)
                note.guid = note_guid("slide", key)
                note["Step"] = card_def["Step"]
                note["Title"] = card_def["Title"]
                note["FrontHtml"] = card_def["FrontHtml"]
                note["BackHtml"] = card_def["BackHtml"]
                note.tags = tags
                col.add_note(note, did)
                for c in note.cards():
                    c.due = due_counter
                    due_counter += 1
                    col.update_card(c)

            # 1. Insert 4 onboarding intro slides right at the very front (due 1..4)!
            for n, intro_card in enumerate(templates.KUKKIRI_INTRO_CARDS, 1):
                add_slide_note(intro_card, ["kukkiri", "kukkiri::intro"], f"intro {n}")

            # Precompute per-level kanji/vocab totals for all 59 per-level completion cards (L01..L59)
            lvl_kanji_map: dict[int, list[str]] = {}
            lvl_vocab_counts: dict[int, int] = {}
            for x in items:
                lv = x["level"]
                if x["kind"] == "kanji":
                    lvl_kanji_map.setdefault(lv, []).append(x["kanji"])
                else:
                    lvl_vocab_counts[lv] = lvl_vocab_counts.get(lv, 0) + 1

            total_study_cards = sum(2 if x["kind"] == "kanji" else 1 for x in items)
            milestones_by_lvl: dict[int, dict] = {}
            cum_k = 0
            cum_v = 0
            for lv in range(1, 60):
                lk = lvl_kanji_map.get(lv, [])
                lv_cnt = lvl_vocab_counts.get(lv, 0)
                cum_k += len(lk)
                cum_v += lv_cnt
                rem_cards = max(0, total_study_cards - (cum_k * 2 + cum_v))
                milestones_by_lvl[lv] = templates.build_level_milestone_card(
                    level=lv,
                    lvl_kanji=lk,
                    lvl_vocab_count=lv_cnt,
                    cum_kanji=cum_k,
                    cum_vocab=cum_v,
                    rem_study_cards=rem_cards,
                    next_kanji=lvl_kanji_map.get(lv + 1, []),
                )
            emitted_milestones: set[int] = set()

            print(
                f"2. Adding {len(templates.KUKKIRI_INTRO_CARDS)} intro cards, "
                f"{len(milestones_by_lvl)} per-level completion cards (L01–L59), "
                f"1 Level 60 Finale card, and {len(items)} curriculum notes into `{DECK_NAME}`..."
            )
            kanji_notes_added = 0
            vocab_notes_added = 0
            media: set[str] = set()
            prev_lvl = 0

            for item in items:
                cur_lvl = item["level"]
                # Emit per-level completion card strictly between Level N and Level N+1
                if prev_lvl in milestones_by_lvl and cur_lvl > prev_lvl and prev_lvl not in emitted_milestones:
                    add_slide_note(
                        milestones_by_lvl[prev_lvl],
                        ["kukkiri", "kukkiri::milestone", f"kukkiri::level::{prev_lvl:02d}"],
                        f"level {prev_lvl}",
                    )
                    emitted_milestones.add(prev_lvl)
                prev_lvl = cur_lvl

                lvl_str = f"{cur_lvl:02d}"
                if item["kind"] == "kanji":
                    note = col.new_note(kanji_model)
                    k = item["kanji"]
                    note.guid = note_guid("kanji", k)
                    has_twins = "1" if item["confusables"] else ""
                    note["Kanji"] = k
                    note["Keyword"] = item["keyword"]
                    note["AcceptedMeanings"] = "/".join(item["accepted_meanings"])
                    note["PrimaryReading"] = item["primary_reading"]
                    note["AcceptedReadings"] = "/".join(item["accepted_readings"])
                    note["ReadingsJson"] = safe_json_for_script(item["display_readings"])
                    note["ComponentsJson"] = safe_json_for_script(item["components"])
                    note["ConfusablesJson"] = safe_json_for_script(item["confusables"])
                    note["AnchorWordsJson"] = safe_json_for_script(item["anchor_words"])
                    note["Level"] = lvl_str
                    note["Meta"] = format_kanji_meta(item)
                    note["HasTwins"] = has_twins
                    note["UnlockWordsCount"] = str(unlock_counts.get(k, 0))
                    note["EnableTwinPicker"] = ""

                    note.tags = [
                        "kukkiri",
                        "kukkiri::kanji",
                        f"kukkiri::level::{lvl_str}",
                        "kukkiri::joyo" if item["is_joyo"] else "kukkiri::immersion",
                    ]
                    if has_twins:
                        note.tags.append("kukkiri::has_twins")

                    col.add_note(note, did)
                    kanji_notes_added += 1
                    for c in sorted(note.cards(), key=lambda x: x.ord):
                        c.due = due_counter
                        due_counter += 1
                        col.update_card(c)
                else:
                    note = col.new_note(vocab_model)
                    expr = item["expr"]
                    rdg_hira = _kata_to_hira(item["primary_reading"])
                    note.guid = note_guid("vocab", expr)
                    note["Expression"] = expr
                    note["ExpressionFurigana"] = item["furigana"]
                    note["ExpressionReading"] = item["primary_reading"]
                    note["AcceptedReadings"] = "/".join(item["accepted_readings"])
                    note["MainDefinition"] = item["main_def"]
                    note["ExpressionAudio"] = item.get("expression_audio", "")
                    note["Sentence"] = item.get("sentence", "")
                    note["SentenceFurigana"] = item.get("sentence_furigana", "")
                    note["SentenceAudio"] = item.get("sentence_audio", "")
                    note["Picture"] = item.get("picture", "")
                    note["SentenceTranslation"] = item.get("sentence_translation", "")
                    for field in ("ExpressionAudio", "SentenceAudio", "Picture"):
                        media.update(media_names(note[field]))

                    jiten_r = (
                        item.get("jiten_rank")
                        or jiten_pair.get((expr, rdg_hira))
                        or jiten_expr.get(expr)
                    )

                    if legacy_kiku:
                        note["Glossary"] = format_vocab_glossary(item, kanji_kw_map)
                        rank_v = jiten_r or item.get("jpdb_rank")
                        note["Frequency"] = f"Jiten #{jiten_r}" if jiten_r else (f"Level {cur_lvl}")
                        note["FreqSort"] = str(rank_v if rank_v else 999999)
                        uk = item["unlock_kanji"]
                        uk_kw = kanji_kw_map.get(uk, "")
                        note["MiscInfo"] = f"Level {cur_lvl} · {uk} ({uk_kw})"
                    else:
                        pitch_pos = (
                            item.get("pitch_pos")
                            or pitch_pair.get((expr, rdg_hira))
                            or pitch_expr.get(expr)
                            or ""
                        )
                        note["PitchPosition"] = str(pitch_pos)
                        note["Glossary"] = format_clean_vocab_glossary(item)
                        note["WordGrammarJson"] = (
                            safe_json_for_script(item["word_grammar"]) if item.get("word_grammar") else ""
                        )
                        note["SentenceGrammarJson"] = (
                            safe_json_for_script(item["sentence_grammar"]) if item.get("sentence_grammar") else ""
                        )
                        note["SentenceWords"] = format_sentence_words(item.get("sentence_words", []))
                        note["Level"] = str(cur_lvl)
                        note["JitenRank"] = str(jiten_r) if jiten_r else ""
                        note["FreqSort"] = str(jiten_r if jiten_r else 999999)

                        sent_plain = TAG_RE.sub("", item.get("sentence", ""))
                        hover_kanji: dict[str, dict] = {}
                        for k_ch in KANJI_CHAR_RE.findall(expr + sent_plain):
                            if k_ch not in hover_kanji and k_ch in kanji_hover_cache:
                                hover_kanji[k_ch] = kanji_hover_cache[k_ch]
                        note["KanjiJson"] = safe_json_for_script(hover_kanji) if hover_kanji else ""

                        v_confs = build_vocab_confusables(item, kanji_map, vocab_map)
                        note["ConfusablesJson"] = safe_json_for_script(v_confs) if v_confs else ""

                    note.tags = [
                        "kukkiri",
                        "kukkiri::vocab",
                        f"kukkiri::level::{lvl_str}",
                    ]

                    col.add_note(note, did)
                    vocab_notes_added += 1
                    for c in note.cards():
                        c.due = due_counter
                        due_counter += 1
                        col.update_card(c)

            # Final Grand Graduation Boss Card right at the very end after Level 60!
            add_slide_note(
                templates.KUKKIRI_FINALE_CARD,
                ["kukkiri", "kukkiri::milestone", "kukkiri::finale", "kukkiri::level::60"],
                "level 60",
            )

            print(
                f"   Added {len(templates.KUKKIRI_INTRO_CARDS)} intro cards, "
                f"{len(emitted_milestones)} Rank-Up checkpoints, 1 Level 60 Finale card, "
                f"{kanji_notes_added} kanji notes ({kanji_notes_added * 2} Meaning+Reading cards), "
                f"and {vocab_notes_added} vocab notes."
            )

            # Bundle only the media the vocab notes name, and never a deck with a link to nothing.
            if media:
                if media_dir is None:
                    raise SystemExit(f"The curriculum names {len(media)} media files. Say where they are with --media-dir.")
                missing = sorted(name for name in media if not (media_dir / name).is_file())
                if missing:
                    raise SystemExit(
                        f"{len(missing)} of {len(media)} media files are missing from {media_dir}: "
                        + ", ".join(missing[:10]) + (" …" if len(missing) > 10 else "")
                    )
                for name in sorted(media):
                    stored = col.media.add_file(str(media_dir / name))
                    assert stored == name, f"Anki stored {name} as {stored}"
                print(f"   Bundled {len(media)} media files from {media_dir}")

            print(f"3. Exporting {apkg_path}...")
            col.export_anki_package(
                out_path=str(apkg_path),
                options=ExportAnkiPackageOptions(
                    with_scheduling=False,
                    with_deck_configs=False,
                    with_media=bool(media),
                    legacy=False,
                ),
                limit=None,
            )
            print(f"   Exported {apkg_path} ({apkg_path.stat().st_size / 1e6:.2f} MB)")
        finally:
            col.close()

    return apkg_path


def package_addon() -> Path:
    addon_out = DIST_DIR / "kukkiri_gate.ankiaddon"
    with zipfile.ZipFile(addon_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(ADDON_SRC_DIR.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                zf.write(p, p.relative_to(ADDON_SRC_DIR))
    print(f"4. Packaged add-on {addon_out} ({addon_out.stat().st_size / 1024:.1f} KB)")
    return addon_out


def verify_import_addon_and_i1(apkg_path: Path, legacy_kiku: bool = False) -> None:
    sys.path.insert(0, str(ADDON_SRC_DIR))
    from gate_engine import sync_gate, unlock_all_vocab
    sys.path.insert(0, str(BASE_DIR / "tools"))
    from apply_i1_sentences import apply_i1_sentences

    use_live = LIVE_ANKI_COL.exists()
    target_desc = "throwaway copy of Bee's collection" if use_live else "fresh throwaway Anki collection"
    print(f"\n5. Running end-to-end import verification on {target_desc}...")
    vocab_nt_id = KIKU_TYPED_ID if legacy_kiku else KUKKIRI_VOCAB_ID

    with tempfile.TemporaryDirectory(prefix="kukkiri_verify_") as tmp:
        copy_path = Path(tmp) / "verify.anki2"
        if use_live:
            shutil.copy2(LIVE_ANKI_COL, copy_path)
        col = Collection(str(copy_path))
        try:
            pre_vocab_notes = col.db.scalar(
                "SELECT COUNT(*) FROM notes WHERE mid=?", vocab_nt_id
            )
            pre_nt_names = {m["name"] for m in col.models.all()}

            col.import_anki_package(ImportAnkiPackageRequest(package_path=str(apkg_path)))
            post_nt_names = {m["name"] for m in col.models.all()}
            added_nts = sorted(post_nt_names - pre_nt_names)
            post_vocab_notes = col.db.scalar(
                "SELECT COUNT(*) FROM notes WHERE mid=?", vocab_nt_id
            )
            if legacy_kiku and use_live:
                assert added_nts == ["kukkiri_intro", "kukkiri_kanji"], f"Unexpected notetypes: {added_nts}"
            elif not legacy_kiku:
                assert added_nts == ["kukkiri_intro", "kukkiri_kanji", "kukkiri_vocab"], f"Unexpected notetypes: {added_nts}"
            print(f"   After import: added notetypes={added_nts}")
            print(f"   Vocab notes: {pre_vocab_notes} -> {post_vocab_notes} (+{post_vocab_notes - pre_vocab_notes})")

            did = col.decks.id_for_name(DECK_NAME)
            assert did is not None
            kanji_nt = col.models.by_name("kukkiri_kanji")
            intro_nt = col.models.by_name("kukkiri_intro")

            # Verify first 4 cards in Kukkiri are the 4 Intro cards, and the last card is the Level 60 Finale!
            first_cards = col.db.all(
                "SELECT n.mid, n.flds, c.due FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? ORDER BY c.due ASC LIMIT 6",
                did,
            )
            for idx in range(4):
                assert first_cards[idx][0] == intro_nt["id"], f"Card #{idx+1} is not an intro card!"
            assert first_cards[4][0] == kanji_nt["id"], "Card #5 should be first Kanji!"
            print("   Verified first 4 cards are Intro 1/4..4/4, followed by Kanji #1:", first_cards[4][1].split("\x1f")[0])

            milestone_cids = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::milestone')
            expected_ms = 60
            assert len(milestone_cids) == expected_ms, f"Expected {expected_ms} level completion cards (L01–L60), got {len(milestone_cids)}"
            last_card_row = col.db.first(
                "SELECT c.id, n.mid, n.flds FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? ORDER BY c.due DESC LIMIT 1",
                did,
            )
            assert last_card_row is not None and last_card_row[1] == intro_nt["id"]
            assert "LEVEL 60 COMPLETE" in last_card_row[2], "Last card should be the Level 60 Completion card!"
            fin_card = col.get_card(last_card_row[0])
            fin_q, fin_a = fin_card.question(), fin_card.answer()
            assert "kwk-confetti-stage" in fin_a and "kwk-lvl-tracker" in fin_a and "Clannad" in fin_a
            assert "Invalid template" not in fin_q and "Invalid template" not in fin_a
            # Also verify Intro 1/4 Goal Calculator & Level 01 Complete card render cleanly
            intro1_cid = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::intro "Step:INTRO 1 / 4"')[0]
            assert "kwk-goal-calc" in col.get_card(intro1_cid).answer()
            lvl1_cid = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::milestone tag:kukkiri::level::01')[0]
            lvl1_a = col.get_card(lvl1_cid).answer()
            assert "kwk-lvl-tracker" in lvl1_a and "Naruto" in lvl1_a
            print("   Verified Intro 1/4 Goal Calculator + all 60 Per-Level Completion cards (L01–L60)!")

            # Verify ZERO Kanji-before-Vocab due violations
            kanji_max_due: dict[str, int] = {}
            for k_flds, due in col.db.all(
                "SELECT n.flds, c.due FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? AND n.mid=? AND c.ord IN (0, 1)",
                did,
                kanji_nt["id"],
            ):
                k_ch = k_flds.split("\x1f")[0]
                kanji_max_due[k_ch] = max(kanji_max_due.get(k_ch, -1), due)

            due_violations = 0
            for v_flds, v_due in col.db.all(
                "SELECT n.flds, c.due FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? AND n.mid=?",
                did,
                vocab_nt_id,
            ):
                expr = v_flds.split("\x1f")[0]
                for k_ch in set(KANJI_CHAR_RE.findall(expr)):
                    if k_ch not in kanji_max_due or kanji_max_due[k_ch] >= v_due:
                        due_violations += 1
            assert due_violations == 0, f"Found {due_violations} due violations!"
            print("   Strict Kanji-before-Vocab due violations: 0")

            # Verify every sound and picture a vocab note names came in with the deck
            imported_media = Path(col.media.dir())
            named = {
                name
                for flds in col.db.list(
                    "SELECT n.flds FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? AND n.mid=?",
                    did,
                    vocab_nt_id,
                )
                for name in media_names(flds)
            }
            dangling = sorted(name for name in named if not (imported_media / name).is_file())
            assert not dangling, f"{len(dangling)} media files are named but missing after import: {dangling[:10]}"
            print(f"   Media files named by vocab notes: {len(named)} (0 missing after import)")

            # Verify all 4 base templates render cleanly (Intro, Kanji Meaning, Kanji Reading, Vocab)
            sample_cids = col.db.list(
                "SELECT MIN(c.id) FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? GROUP BY n.mid, c.ord",
                did,
            )
            for cid in sample_cids:
                card = col.get_card(cid)
                q, a = card.question(), card.answer()
                assert "Invalid template" not in q and "Invalid template" not in a
                assert "Back template has a problem" not in a
            if not legacy_kiku:
                matsu_cids = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::vocab "Expression:待つ"')
                assert len(matsu_cids) == 1
                mc = col.get_card(matsu_cids[0])
                mq, ma = mc.question(), mc.answer()
                assert "Level 3" in mq and "kv-front-word" in mq
                assert "kv-hero-row" in ma and "kv-j-kanji" in ma and "kv-j-confs" in ma
                assert "持つ" in ma  # Lookalike twin word wired into ConfusablesJson!
                if JITEN_FREQ_ZIP.is_file():
                    assert "Jiten #" in ma
            print(f"   Rendered {len(sample_cids)} base card templates cleanly (0 template errors)!")

            # Verify Kukkiri Gate add-on engine end-to-end
            print("\n6. Testing Kukkiri Gate add-on engine on imported deck...")
            rep1 = sync_gate(col)
            print(
                f"   Initial gate lock: guru={rep1.guru_kanji_count}/{rep1.total_kanji_count}, "
                f"locked_now={rep1.vocab_locked_now}"
            )
            # Intro & milestone/finale cards must NEVER be suspended by Kukkiri Gate!
            intro_susp = col.find_cards(f'deck:"{DECK_NAME}" (tag:kukkiri::intro OR tag:kukkiri::milestone) is:suspended')
            assert len(intro_susp) == 0, "Intro/milestone cards should NEVER be suspended by Kukkiri Gate!"
            assert rep1.vision_rank == "ぼんやり (L01–10)" and not rep1.level60_complete
            assert rep1.vocab_locked_now == post_vocab_notes - pre_vocab_notes

            # Simulate Guru on 人, 一, 目, 見 + 2 lapses on 見
            for target_k in ("人", "一", "目", "見"):
                nids = col.find_notes(f'deck:"{DECK_NAME}" tag:kukkiri::kanji "Kanji:{target_k}"')
                assert len(nids) == 1
                note = col.get_note(nids[0])
                for c in note.cards():
                    if c.ord in (0, 1):
                        c.type = 2
                        c.queue = 2
                        c.ivl = 6
                        if target_k == "見" and c.ord == 0:
                            c.lapses = 2
                        col.update_card(c)

            rep2 = sync_gate(col)
            print(
                f"   After Guru(人,一,目,見) + 2 lapses on 見: guru={rep2.guru_kanji_count}, "
                f"unlocked_now={rep2.vocab_unlocked_now}, twin_pickers_activated={rep2.twin_pickers_activated}"
            )
            assert rep2.guru_kanji_count == 4
            assert rep2.vocab_unlocked_now >= 10
            assert rep2.twin_pickers_activated == 1

            tp_cids = col.find_cards(f'deck:"{DECK_NAME}" card:"Twin Picker"')
            assert len(tp_cids) == 1
            tp_q, tp_a = col.get_card(tp_cids[0]).question(), col.get_card(tp_cids[0]).answer()
            assert "TWIN PICKER" in tp_q and "Invalid template" not in tp_q and "Invalid template" not in tp_a
            print("   Activated Twin Picker card for 見 rendered cleanly!")

            released = unlock_all_vocab(col)
            assert released == rep2.vocab_still_locked
            print(f"   unlock_all_vocab released: {released} cards")
        finally:
            col.close()

    # 7. Smoke-test tools/apply_i1_sentences.py
    print("\n7. Testing tools/apply_i1_sentences.py i+1 sentence matcher & constrained reorderer...")
    curr = json.loads(DEFAULT_CURRICULUM_PATH.read_text(encoding="utf-8"))
    mock_cands = {
        "見る": [
            {"Expression": "見る", "Sentence": "宇宙船を<b>見る</b>", "Words": ["宇宙船", "見る"]},
            {"Expression": "見る", "Sentence": "あの<b>人</b>を<b>見る</b>", "Words": ["あの人", "見る"]},
        ],
        "人": [
            {"Expression": "人", "Sentence": "あの<b>人</b>だ", "Words": ["人"]},
        ],
    }
    out_curr, s_stats = apply_i1_sentences(curr, mock_cands, reorder_vocab=True)
    miru = next(x for x in out_curr["items"] if x["kind"] == "vocab" and x["expr"] == "見る")
    assert miru["sentence"] == "あの<b>人</b>を<b>見る</b>", f"Expected i+1 sentence, got {miru['sentence']}"
    assert s_stats["strict_i1_kanji"] == 2
    print("   i+1 sentence matcher chose `あの<b>人</b>を<b>見る</b>` over `宇宙船を<b>見る</b>`! (PASSED)")
    print("ALL END-TO-END VERIFICATION TESTS PASSED!")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--curriculum", type=Path, default=DEFAULT_CURRICULUM_PATH)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--media-dir", type=Path, default=None, help="Folder holding the audio and pictures the curriculum names")
    parser.add_argument("--grammar-dict", type=Path, default=None, help="Optional path to Bee's grammar_search_en.json to attach grammar breakdowns on the fly")
    parser.add_argument("--legacy-kiku", action="store_true", help="Use legacy `kiku_typed` vocab notetype instead of native `kukkiri_vocab`")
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
