"""Deterministic Anki IDs, note GUIDs, and Kukkiri notetype builders."""

from __future__ import annotations

import hashlib
import json
import shutil
import unicodedata
from pathlib import Path

from anki.collection import Collection

from kukkiri import templates
from kukkiri.paths import CACHED_KIKU_TYPED_JSON, LIVE_ANKI_COL

KIKU_TYPED_ID = 1793694075827
# Deterministic stable IDs for Kukkiri notetypes
KUKKIRI_KANJI_ID = 1796100420001
KUKKIRI_INTRO_ID = 1796100420002
KUKKIRI_VOCAB_ID = 1796100420003
DECK_NAME = "Kukkiri"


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


def add_exact_kiku_typed_notetype(col: Collection, kiku_typed_model: dict) -> dict:
    mm = col.models
    m = json.loads(json.dumps(kiku_typed_model))
    orig_mod = m.get("mod", 0)
    m["id"] = 0
    mm.add(m)
    res = _assign_stable_notetype_id(col, "kiku_typed", KIKU_TYPED_ID, mod=orig_mod)
    assert res is not None and res["name"] == "kiku_typed"
    return res
