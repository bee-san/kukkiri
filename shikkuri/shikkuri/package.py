"""Writing the .apkg: notetypes with fixed IDs, one note per grammar point and per contrast set.

The IDs follow Kukkiri's scheme (see ../build_apkg.py), so a newer Shikkuri imported over an
older one updates notes in place instead of duplicating them.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .content import Content
from .curriculum import Plan
from .render import (
    CONTRAST_FIELDS, CONTRAST_MODEL, POINT_FIELDS, POINT_MODEL, Sentences, contrast_fields,
    contrast_templates, css, point_fields, point_templates,
)

DECK = "Shikkuri"
READ_DECK = "Shikkuri::1 Read"
BUILD_DECK = "Shikkuri::2 Build"
# Fixed, in the same range as Kukkiri's notetypes (1796100420001-3) but never the same.
POINT_MODEL_ID = 1796100430001
CONTRAST_MODEL_ID = 1796100430002

DESCRIPTION = """<b>Shikkuri (しっくり)</b>: Japanese grammar you can catch in the wild.<br><br>
Each grammar point is one note. <b>Meet</b> introduces it once. <b>Catch</b> shows a different real sentence
each review and asks what the grammar does there; the wrong answers are the readings people mix it up with.
<b>Tell apart</b> cards come a few days after both twins of a look-alike pair. <b>Build</b> (optional, in its
own subdeck) asks you to type it; any natural answer counts.<br><br>
Recommended deck options: New card gather order <i>Ascending position</i>; Bury new and review siblings <i>on</i>;
about 5 new cards a day. Suspend the Build subdeck if you only want to read.<br><br>
Sentences from NINJAL 日本語文型データベース are CC BY 4.0. Everything else was written for this deck.
Full explanations: Bee's Ultimate Grammar Dictionary."""


def note_guid(kind: str, key: str) -> str:
    """A note's ID, the same in every build. Never change how it is worked out."""
    key = unicodedata.normalize("NFC", key)
    return hashlib.sha256(f"shikkuri {kind} {key}".encode("utf-8")).hexdigest()[:16]


def _stable_i64(label: str) -> int:
    val = int.from_bytes(hashlib.sha256(label.encode("utf-8")).digest()[:8], "big")
    return val - (1 << 64) if val >= (1 << 63) else val


def _stable_mod(name: str, fields: list[str], tmpls: list[dict], style: str) -> int:
    h = hashlib.sha256(json.dumps([name, fields, tmpls, style], ensure_ascii=False, sort_keys=True).encode()).digest()
    return 1_700_000_000 + (int.from_bytes(h[:4], "big") % 67_000_000)


def _add_notetype(col, name: str, target_id: int, fields: list[str], tmpls: list[dict], style: str) -> dict:
    mm = col.models
    model = mm.new(name)
    model["css"] = style
    model["sortf"] = 1  # sort the browser by Title
    for fname in fields:
        f = mm.new_field(fname)
        f["id"] = _stable_i64(f"shikkuri field {name} {fname}")
        mm.add_field(model, f)
    for td in tmpls:
        t = mm.new_template(td["name"])
        t["id"] = _stable_i64(f"shikkuri tmpl {name} {td['name']}")
        t["qfmt"], t["afmt"] = td["qfmt"], td["afmt"]
        mm.add_template(model, t)
    mm.add(model)
    mod = _stable_mod(name, fields, tmpls, style)
    old = mm.by_name(name)["id"]
    col.db.execute("UPDATE notetypes SET id=?, mtime_secs=? WHERE id=?", target_id, mod, old)
    col.db.execute("UPDATE fields SET ntid=? WHERE ntid=?", target_id, old)
    col.db.execute("UPDATE templates SET ntid=? WHERE ntid=?", target_id, old)
    mm._clear_cache()
    return mm.get(target_id)


@dataclass
class Stats:
    points: int = 0
    sets: int = 0
    cards: int = 0
    build_cards: int = 0
    audio: int = 0


def build_apkg(content: Content, plan: Plan, sents: Sentences, out_path: Path, *, public: bool,
               media: list[Path] | None = None) -> Stats:
    from anki.collection import Collection, ExportAnkiPackageOptions

    stats = Stats()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="shikkuri_") as tmp:
        col = Collection(str(Path(tmp) / "build.anki2"))
        try:
            style = css()
            point_model = _add_notetype(col, POINT_MODEL, POINT_MODEL_ID, POINT_FIELDS, point_templates(), style)
            contrast_model = _add_notetype(col, CONTRAST_MODEL, CONTRAST_MODEL_ID, CONTRAST_FIELDS, contrast_templates(), style)
            root = col.decks.id(DECK)
            deck = col.decks.get(root)
            deck["desc"] = DESCRIPTION
            col.decks.save(deck)
            read_did = col.decks.id(READ_DECK)
            build_did = col.decks.id(BUILD_DECK)

            # Due numbers: each point owns a block of ten, so Meet, Catch and Build sort together
            # and a contrast set (position x.5) lands between two points.
            for pid in plan.order:
                p = content.point(pid)
                pos = plan.position[pid]
                note = col.new_note(point_model)
                note.guid = note_guid("point", pid)
                for k, v in point_fields(p, content, plan, sents, public=public).items():
                    note[k] = v
                note.tags = [
                    "shikkuri", f"shikkuri::level::{plan.level[pid]:02d}", f"shikkuri::{p.status}",
                    *([f"shikkuri::jlpt::{p.jlpt}"] if p.jlpt else []),
                ]
                col.add_note(note, read_did)
                for card in note.cards():
                    name = card.template()["name"]
                    card.due = pos * 10 + {"Meet": 0, "Catch": 1, "Build": 2}[name]
                    if name == "Build":
                        card.did = build_did
                        stats.build_cards += 1
                    col.update_card(card)
                    stats.cards += 1
                stats.points += 1

            for s in content.sets:
                note = col.new_note(contrast_model)
                note.guid = note_guid("set", s.id)
                for k, v in contrast_fields(s, content, sents).items():
                    note[k] = v
                note.tags = ["shikkuri", "shikkuri::contrast", f"shikkuri::{s.status}"]
                col.add_note(note, read_did)
                for card in note.cards():
                    card.due = int(plan.set_position[s.id] * 10)
                    col.update_card(card)
                    stats.cards += 1
                stats.sets += 1

            for path in media or []:
                col.media.write_data(path.name, path.read_bytes())
                stats.audio += 1

            col.export_anki_package(
                out_path=str(out_path),
                options=ExportAnkiPackageOptions(
                    with_scheduling=False, with_deck_configs=False, with_media=bool(media), legacy=False,
                ),
                limit=None,
            )
        finally:
            col.close()
    return stats


def verify_apkg(path: Path, expect: Stats) -> list[str]:
    """Import the package into an empty collection and check what arrived. Returns problems."""
    from anki.collection import Collection, ImportAnkiPackageRequest

    problems: list[str] = []
    with tempfile.TemporaryDirectory(prefix="shikkuri_verify_") as tmp:
        col = Collection(str(Path(tmp) / "verify.anki2"))
        try:
            col.import_anki_package(ImportAnkiPackageRequest(package_path=str(path)))
            for name, mid in [(POINT_MODEL, POINT_MODEL_ID), (CONTRAST_MODEL, CONTRAST_MODEL_ID)]:
                m = col.models.by_name(name)
                if m is None or m["id"] != mid:
                    problems.append(f"notetype {name} missing or has the wrong ID")
            notes = col.db.scalar("SELECT COUNT(*) FROM notes")
            cards = col.db.scalar("SELECT COUNT(*) FROM cards")
            if notes != expect.points + expect.sets:
                problems.append(f"{notes} notes imported, expected {expect.points + expect.sets}")
            if cards != expect.cards:
                problems.append(f"{cards} cards imported, expected {expect.cards}")
            build_did = col.decks.id_for_name(BUILD_DECK)
            in_build = col.db.scalar("SELECT COUNT(*) FROM cards WHERE did=?", build_did) if build_did else 0
            if in_build != expect.build_cards:
                problems.append(f"{in_build} cards in {BUILD_DECK}, expected {expect.build_cards}")
            for cid in col.find_cards("deck:Shikkuri"):
                card = col.get_card(cid)
                q = card.question()
                if "sk-pool" not in q:
                    problems.append(f"card {cid} ({card.template()['name']}) renders without its data")
                    break
        finally:
            col.close()
    return problems
