#!/usr/bin/env python3
"""
Package the Kukkiri (くっきり) anti-kanji-blindness Japanese Kanji + Vocab deck
into `dist/Kukkiri.apkg` and the optional `Kukkiri Gate` add-on into
`dist/kukkiri_gate.ankiaddon`, then run full end-to-end verification against a
throwaway copy of the user's Anki collection.
"""

from __future__ import annotations

import argparse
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

KIKU_TYPED_ID = 1793694075827
# Deterministic stable IDs for Kukkiri sibling notetypes
KUKKIRI_KANJI_ID = 1796100420001
KUKKIRI_INTRO_ID = 1796100420002
DECK_NAME = "Kukkiri"

SOUND_RE = re.compile(r"\[sound:([^\]]+)\]")
IMG_RE = re.compile(r"""<img[^>]*\bsrc=["']([^"']+)["']""")

sys.path.insert(0, str(BASE_DIR))
import templates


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


def create_kanji_notetype(col: Collection) -> dict:
    mm = col.models
    model = mm.new(templates.KIKU_TYPED_KANJI_MODEL_NAME)
    model["css"] = templates.KIKU_TYPED_KANJI_CSS
    model["sortf"] = 0
    for fname in templates.KIKU_TYPED_KANJI_FIELDS:
        mm.add_field(model, mm.new_field(fname))
    for tmpl_def in templates.KIKU_TYPED_KANJI_TEMPLATES:
        t = mm.new_template(tmpl_def["name"])
        t["qfmt"] = tmpl_def["qfmt"]
        t["afmt"] = tmpl_def["afmt"]
        mm.add_template(model, t)
    mm.add(model)
    return _assign_stable_notetype_id(col, templates.KIKU_TYPED_KANJI_MODEL_NAME, KUKKIRI_KANJI_ID)


def create_intro_notetype(col: Collection) -> dict:
    mm = col.models
    model = mm.new(templates.KUKKIRI_INTRO_MODEL_NAME)
    model["css"] = templates.KUKKIRI_INTRO_CSS
    model["sortf"] = 0
    for fname in templates.KUKKIRI_INTRO_FIELDS:
        mm.add_field(model, mm.new_field(fname))
    for tmpl_def in templates.KUKKIRI_INTRO_TEMPLATES:
        t = mm.new_template(tmpl_def["name"])
        t["qfmt"] = tmpl_def["qfmt"]
        t["afmt"] = tmpl_def["afmt"]
        mm.add_template(model, t)
    mm.add(model)
    return _assign_stable_notetype_id(col, templates.KUKKIRI_INTRO_MODEL_NAME, KUKKIRI_INTRO_ID)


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
    if item.get("notes"):
        blocks.append(f"<div><i>Note:</i> {html.escape(item['notes'])}</div>")
    if item.get("glossary"):
        blocks.append(f"<div>{item['glossary']}</div>")
    return "".join(blocks)


def build_apkg(curriculum_path: Path = DEFAULT_CURRICULUM_PATH, out_path: Path | None = None, media_dir: Path | None = None) -> Path:
    data = json.loads(curriculum_path.read_text(encoding="utf-8"))
    items = data["items"]
    kanji_kw_map = {x["kanji"]: x["keyword"] for x in items if x["kind"] == "kanji"}
    unlock_counts: dict[str, int] = {}
    for x in items:
        if x["kind"] == "vocab":
            uk = x["unlock_kanji"]
            unlock_counts[uk] = unlock_counts.get(uk, 0) + 1

    apkg_path = out_path or (DIST_DIR / "Kukkiri.apkg")

    with tempfile.TemporaryDirectory(prefix="kukkiri_build_") as tmp:
        tmp_dir = Path(tmp)
        print("1. Loading exact `kiku_typed` notetype...")
        kiku_typed_model = load_kiku_typed_model(tmp_dir)

        build_col_path = tmp_dir / "build.anki2"
        col = Collection(str(build_col_path))
        try:
            did = col.decks.id(DECK_NAME)
            vocab_model = add_exact_kiku_typed_notetype(col, kiku_typed_model)
            kanji_model = create_kanji_notetype(col)
            intro_model = create_intro_notetype(col)

            vocab_field_names = [f["name"] for f in vocab_model["flds"]]
            assert vocab_field_names[0] == "Expression"
            assert vocab_field_names[23] == "AcceptedReadings"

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
                    note.guid = note_guid("vocab", item["expr"])
                    note["Expression"] = item["expr"]
                    note["ExpressionFurigana"] = item["furigana"]
                    note["ExpressionReading"] = item["primary_reading"]
                    note["MainDefinition"] = item["main_def"]
                    note["Glossary"] = format_vocab_glossary(item, kanji_kw_map)
                    # Optional future i+1 sentence/audio/GIF fields (empty by default)
                    note["ExpressionAudio"] = item.get("expression_audio", "")
                    note["Sentence"] = item.get("sentence", "")
                    note["SentenceFurigana"] = item.get("sentence_furigana", "")
                    note["SentenceAudio"] = item.get("sentence_audio", "")
                    note["Picture"] = item.get("picture", "")
                    note["SentenceTranslation"] = item.get("sentence_translation", "")
                    for field in ("ExpressionAudio", "SentenceAudio", "Picture"):
                        media.update(media_names(note[field]))

                    jpdb_r = item.get("jpdb_rank")
                    note["Frequency"] = f"JPDB #{jpdb_r} · L{lvl_str}" if jpdb_r else f"L{lvl_str}"
                    note["FreqSort"] = str(jpdb_r if jpdb_r else 999999)
                    uk = item["unlock_kanji"]
                    uk_kw = kanji_kw_map.get(uk, "")
                    src_tag = "Manabi Core" if item["in_manabi"] else "JMdict + JPDB"
                    note["MiscInfo"] = f"Level {lvl_str} · {uk} ({uk_kw}) · {src_tag}"
                    note["AcceptedReadings"] = "/".join(item["accepted_readings"])

                    note.tags = [
                        "kukkiri",
                        "kukkiri::vocab",
                        f"kukkiri::level::{lvl_str}",
                        "kukkiri::manabi" if item["in_manabi"] else "kukkiri::jmdict",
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


def verify_import_addon_and_i1(apkg_path: Path) -> None:
    sys.path.insert(0, str(ADDON_SRC_DIR.parent))
    from kukkiri_gate.gate_engine import sync_gate, unlock_all_vocab
    sys.path.insert(0, str(BASE_DIR / "tools"))
    from apply_i1_sentences import apply_i1_sentences

    print("\n5. Running end-to-end import verification on throwaway copy of Bee's collection...")
    with tempfile.TemporaryDirectory(prefix="kukkiri_verify_") as tmp:
        copy_path = Path(tmp) / "bee_verify.anki2"
        shutil.copy2(LIVE_ANKI_COL, copy_path)
        col = Collection(str(copy_path))
        try:
            pre_kiku_typed_notes = col.db.scalar(
                "SELECT COUNT(*) FROM notes WHERE mid=?", KIKU_TYPED_ID
            )
            pre_nt_names = {m["name"] for m in col.models.all()}
            print(f"   Before import: kiku_typed notes={pre_kiku_typed_notes}")

            col.import_anki_package(ImportAnkiPackageRequest(package_path=str(apkg_path)))
            post_nt_names = {m["name"] for m in col.models.all()}
            added_nts = sorted(post_nt_names - pre_nt_names)
            post_kiku_typed_notes = col.db.scalar(
                "SELECT COUNT(*) FROM notes WHERE mid=?", KIKU_TYPED_ID
            )
            assert added_nts == ["kukkiri_intro", "kukkiri_kanji"], f"Unexpected notetypes: {added_nts}"
            print(f"   After import: added notetypes={added_nts} (ZERO kiku_typed duplicates!)")
            print(f"   kiku_typed notes: {pre_kiku_typed_notes} -> {post_kiku_typed_notes} (+{post_kiku_typed_notes - pre_kiku_typed_notes})")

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

            k_re = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
            due_violations = 0
            for v_flds, v_due in col.db.all(
                "SELECT n.flds, c.due FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? AND n.mid=?",
                did,
                KIKU_TYPED_ID,
            ):
                expr = v_flds.split("\x1f")[0]
                for k_ch in set(k_re.findall(expr)):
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
                    KIKU_TYPED_ID,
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
            assert rep1.vocab_locked_now == post_kiku_typed_notes - pre_kiku_typed_notes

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
    parser.add_argument("--skip-verify", action="store_true")
    args = parser.parse_args()

    apkg_path = build_apkg(args.curriculum, args.out, args.media_dir)
    package_addon()
    if not args.skip_verify and LIVE_ANKI_COL.exists():
        verify_import_addon_and_i1(apkg_path)


if __name__ == "__main__":
    main()
