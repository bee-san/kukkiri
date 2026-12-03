"""Core `.apkg` deck builder and `kukkiri_gate.ankiaddon` packager."""

from __future__ import annotations

import json
import sys
import tempfile
import zipfile
from pathlib import Path

from anki.collection import Collection, ExportAnkiPackageOptions

from kukkiri import templates
from kukkiri.apkg.enrichment import (
    add_keyword_nuance,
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
    add_exact_kiku_typed_notetype,
    create_intro_notetype,
    create_kanji_notetype,
    create_vocab_notetype,
    load_kiku_typed_model,
    note_guid,
    safe_json_for_script,
)
from kukkiri.jiten import load_jiten
from kukkiri.jp import KANJI_RE, kata_to_hira, media_names, mora_count, strip_html
from kukkiri.paths import ADDON_SRC_DIR, DEFAULT_CURRICULUM_PATH, DIST_DIR, TOOLS_DIR

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
from grammar_breakdown import GrammarMatcher
from personal_dicts import build_personal_dict_cache, shorten_main_def


def _precompute_milestones(items: list[dict]) -> dict[int, dict]:
    lvl_kanji_map: dict[int, list[str]] = {}
    lvl_vocab_counts: dict[int, int] = {}
    for x in items:
        lv = x["level"]
        if x["kind"] == "kanji":
            lvl_kanji_map.setdefault(lv, []).append(x["kanji"])
        else:
            lvl_vocab_counts[lv] = lvl_vocab_counts.get(lv, 0) + 1

    total_study_cards = sum(2 if x["kind"] == "kanji" else 1 for x in items)
    milestones: dict[int, dict] = {}
    cum_k = 0
    cum_v = 0
    for lv in range(1, 60):
        lk = lvl_kanji_map.get(lv, [])
        lv_cnt = lvl_vocab_counts.get(lv, 0)
        cum_k += len(lk)
        cum_v += lv_cnt
        rem_cards = max(0, total_study_cards - (cum_k * 2 + cum_v))
        milestones[lv] = templates.build_level_milestone_card(
            level=lv,
            lvl_kanji=lk,
            lvl_vocab_count=lv_cnt,
            cum_kanji=cum_k,
            cum_vocab=cum_v,
            rem_study_cards=rem_cards,
            next_kanji=lvl_kanji_map.get(lv + 1, []),
        )
    return milestones


def _populate_kanji_note(
    note,
    item: dict,
    lvl_str: str,
    *,
    keisei_series: dict[str, dict],
    vocab_map: dict[str, dict],
    pitch_pair: dict[tuple[str, str], str],
    personal_dicts: dict[str, dict[str, str]],
    unlock_counts: dict[str, int],
) -> None:
    k = item["kanji"]
    has_twins = "1" if item["confusables"] else ""
    note.guid = note_guid("kanji", k)
    note["Kanji"] = k
    note["Keyword"] = item["keyword"]
    note["AcceptedMeanings"] = "/".join(item["accepted_meanings"])
    note["PrimaryReading"] = item["primary_reading"]
    note["AcceptedReadings"] = "/".join(item["accepted_readings"])
    note["ReadingsJson"] = safe_json_for_script(dedup_display_readings(item["display_readings"]))
    note["ComponentsJson"] = safe_json_for_script(enrich_kanji_components_with_keisei(item, keisei_series))
    note["ConfusablesJson"] = safe_json_for_script(item["confusables"])
    note["AnchorWordsJson"] = safe_json_for_script(
        enrich_anchor_words(item["anchor_words"], vocab_map, pitch_pair, personal_dicts)
    )
    note["Level"] = lvl_str
    note["Meta"] = format_kanji_meta(item)
    note["HasTwins"] = has_twins
    note["UnlockWordsCount"] = str(unlock_counts.get(k, 0))
    note["EnableTwinPicker"] = ""
    note["PersonalNotes"] = ""

    note.tags = [
        "kukkiri",
        "kukkiri::kanji",
        f"kukkiri::level::{lvl_str}",
        "kukkiri::joyo" if item["is_joyo"] else "kukkiri::immersion",
    ]
    if has_twins:
        note.tags.append("kukkiri::has_twins")


def _populate_vocab_note(
    note,
    item: dict,
    cur_lvl: int,
    lvl_str: str,
    *,
    legacy_kiku: bool,
    jiten: dict[tuple[str, str], int],
    pitch_pair: dict[tuple[str, str], str],
    personal_dicts: dict[str, dict[str, str]],
    kanji_map: dict[str, dict],
    vocab_map: dict[str, dict],
    kanji_kw_map: dict[str, str],
    kanji_hover_cache: dict[str, dict],
    verb_pairs: dict[str, list[tuple[dict, str, str]]],
) -> list[str]:
    expr = item["expr"]
    rdg_hira = kata_to_hira(item["primary_reading"])
    note.guid = note_guid("vocab", expr)
    note["Expression"] = expr
    note["ExpressionFurigana"] = item["furigana"]
    note["ExpressionReading"] = item["primary_reading"]
    note["AcceptedReadings"] = "/".join(item["accepted_readings"])
    note["MainDefinition"] = (
        item["main_def"]
        if legacy_kiku
        else shorten_main_def(item["main_def"], item.get("in_manabi", False))
    )
    note["ExpressionAudio"] = item.get("expression_audio", "")
    note["Sentence"] = item.get("sentence", "")
    note["SentenceFurigana"] = item.get("sentence_furigana", "")
    note["SentenceAudio"] = item.get("sentence_audio", "")
    note["Picture"] = item.get("picture", "")
    note["SentenceTranslation"] = item.get("sentence_translation", "")

    used_media: list[str] = []
    for field in ("ExpressionAudio", "SentenceAudio", "Picture"):
        used_media.extend(media_names(note[field]))

    jiten_r = jiten.get((expr, rdg_hira))

    if legacy_kiku:
        note["Glossary"] = format_vocab_glossary(item, kanji_kw_map)
        note["Frequency"] = f"Jiten #{jiten_r}" if jiten_r else f"Level {cur_lvl}"
        note["FreqSort"] = str(jiten_r if jiten_r else 999999)
        uk = item["unlock_kanji"]
        uk_kw = kanji_kw_map.get(uk, "")
        note["MiscInfo"] = f"Level {cur_lvl} · {uk} ({uk_kw})"
    else:
        pd_entry = personal_dicts.get(f"{expr}|{rdg_hira}") or {}
        pitch_pos = (
            item.get("pitch_pos")
            or pitch_pair.get((expr, rdg_hira))
            or pd_entry.get("pitch")
            or ""
        )
        if pitch_pos and str(pitch_pos).isdigit():
            mc = mora_count(rdg_hira)
            if mc > 0 and int(pitch_pos) > mc:
                pitch_pos = ""
        note["PitchPosition"] = str(pitch_pos)
        note["Glossary"] = format_clean_vocab_glossary(item)
        note["Sankoku"] = pd_entry.get("sk", "")
        note["Daijirin"] = pd_entry.get("dj", "")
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

        sent_plain = strip_html(item.get("sentence", ""))
        hover_kanji: dict[str, dict] = {}
        for k_ch in KANJI_RE.findall(expr + sent_plain):
            if k_ch not in hover_kanji and k_ch in kanji_hover_cache:
                hover_kanji[k_ch] = kanji_hover_cache[k_ch]
        note["KanjiJson"] = safe_json_for_script(hover_kanji) if hover_kanji else ""

        v_confs = build_vocab_confusables(item, kanji_map, vocab_map, verb_pairs=verb_pairs)
        note["ConfusablesJson"] = safe_json_for_script(v_confs) if v_confs else ""
        note["PersonalNotes"] = ""

    note.tags = [
        "kukkiri",
        "kukkiri::vocab",
        f"kukkiri::level::{lvl_str}",
    ]
    return used_media


def build_apkg(
    curriculum_path: Path = DEFAULT_CURRICULUM_PATH,
    out_path: Path | None = None,
    media_dir: Path | None = None,
    grammar_dict: Path | None = None,
    legacy_kiku: bool = False,
) -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(curriculum_path.read_text(encoding="utf-8"))
    items = data["items"]
    if grammar_dict is not None:
        matcher = GrammarMatcher(grammar_dict)
        for item in items:
            if item["kind"] != "vocab":
                continue
            if "word_grammar" not in item:
                wg = matcher.match_vocab_grammar(item["expr"], item["primary_reading"])
                if wg:
                    item["word_grammar"] = wg
            if item.get("sentence") and "sentence_grammar" not in item:
                pts = matcher.analyze_sentence(item["sentence"], target_expr=item["expr"])
                if pts:
                    item["sentence_grammar"] = pts

    kanji_items = [x for x in items if x["kind"] == "kanji"]
    add_keyword_nuance(kanji_items)
    kanji_map = {x["kanji"]: x for x in kanji_items}
    vocab_items = [x for x in items if x["kind"] == "vocab"]
    vocab_map = {x["expr"]: x for x in vocab_items}
    kanji_kw_map = {k: v["keyword"] for k, v in kanji_map.items()}
    kanji_hover_cache = {k: format_kanji_hover_entry(v) for k, v in kanji_map.items()}
    keisei_series = build_keisei_phonetics(kanji_items) if len(kanji_items) >= 10 else {}
    jiten = load_jiten()
    pitch_pair = load_kanjium_pitch()

    # Load Sankoku 8 + Daijirin 4 enrichment cache (fast <0.5s when cached; skipped on tiny synthetic unit tests)
    personal_dicts: dict[str, dict[str, str]] = {}
    if not legacy_kiku and len(vocab_items) >= 50:
        personal_dicts = build_personal_dict_cache(vocab_items)
    verb_pairs = build_verb_pair_index(vocab_items, personal_dicts) if not legacy_kiku else {}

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

            # 1. Insert 4 onboarding intro slides right at the very front (due 1..4)
            for n, intro_card in enumerate(templates.KUKKIRI_INTRO_CARDS, 1):
                add_slide_note(intro_card, ["kukkiri", "kukkiri::intro"], f"intro {n}")

            milestones_by_lvl = _precompute_milestones(items)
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
                    _populate_kanji_note(
                        note,
                        item,
                        lvl_str,
                        keisei_series=keisei_series,
                        vocab_map=vocab_map,
                        pitch_pair=pitch_pair,
                        personal_dicts=personal_dicts,
                        unlock_counts=unlock_counts,
                    )
                    col.add_note(note, did)
                    kanji_notes_added += 1
                    for c in sorted(note.cards(), key=lambda x: x.ord):
                        c.due = due_counter
                        due_counter += 1
                        col.update_card(c)
                else:
                    note = col.new_note(vocab_model)
                    used_media = _populate_vocab_note(
                        note,
                        item,
                        cur_lvl,
                        lvl_str,
                        legacy_kiku=legacy_kiku,
                        jiten=jiten,
                        pitch_pair=pitch_pair,
                        personal_dicts=personal_dicts,
                        kanji_map=kanji_map,
                        vocab_map=vocab_map,
                        kanji_kw_map=kanji_kw_map,
                        kanji_hover_cache=kanji_hover_cache,
                        verb_pairs=verb_pairs,
                    )
                    media.update(used_media)
                    col.add_note(note, did)
                    vocab_notes_added += 1
                    for c in note.cards():
                        c.due = due_counter
                        due_counter += 1
                        col.update_card(c)

            # Final Grand Graduation Boss Card right at the very end after Level 60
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
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    addon_out = DIST_DIR / "kukkiri_gate.ankiaddon"
    with zipfile.ZipFile(addon_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(ADDON_SRC_DIR.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and "user_files" not in p.parts:
                zf.write(p, p.relative_to(ADDON_SRC_DIR))
    print(f"4. Packaged add-on {addon_out} ({addon_out.stat().st_size / 1024:.1f} KB)")
    return addon_out
