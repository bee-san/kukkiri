#!/usr/bin/env python3
"""
A deck built again must update the notes of an earlier import, not add them again.

Builds a small deck twice, the second time with a sentence and a word more, imports
both into an empty collection, and checks every note is there once. Then checks that
`tools/install_deck.py` imports a third build without losing what a plain import takes off
each note. Needs `anki`, as `build_apkg.py` does.
"""

import copy
import json
import tempfile
import time
from pathlib import Path

from anki.collection import Collection, ImportAnkiPackageRequest

import build_apkg
from build_apkg import note_guid


def kanji(char: str, level: int, keyword: str, reading: str) -> dict:
    return {
        "kind": "kanji", "kanji": char, "level": level, "keyword": keyword, "accepted_meanings": [keyword],
        "primary_reading": reading, "accepted_readings": [reading], "display_readings": [], "components": [],
        "confusables": [], "anchor_words": [], "is_joyo": True, "grade": 1, "strokes": 2, "jiten_rank": 1,
    }


def vocab(expr: str, level: int, reading: str, meaning: str, unlock: str) -> dict:
    return {
        "kind": "vocab", "expr": expr, "level": level, "furigana": f"{expr}[{reading}]", "primary_reading": reading,
        "main_def": meaning, "kanji": [unlock], "unlock_kanji": unlock, "in_manabi": True, "accepted_readings": [reading],
    }


FIRST = {
    "items": [
        kanji("人", 1, "person", "ひと"), vocab("人", 1, "ひと", "person", "人"),
        kanji("見", 2, "see", "み"), vocab("見る", 2, "みる", "to see", "見"),
    ]
}
# The deck built later: 見る has a sentence now, and 見える is new.
SECOND = copy.deepcopy(FIRST)
SECOND["items"][3]["sentence"] = "人を<b>見る</b>"
SECOND["items"].append(vocab("見える", 2, "みえる", "to be visible", "見"))
# The deck built after that: 見える has a sentence too.
THIRD = copy.deepcopy(SECOND)
THIRD["items"][4]["sentence"] = "人が<b>見える</b>"


def build(folder: Path, name: str, curriculum: dict) -> Path:
    path = folder / f"{name}.json"
    path.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    return build_apkg.build_apkg(path, folder / f"{name}.apkg")


def notes(col: Collection) -> dict[str, int]:
    """Each note in the collection, by its ID in the deck."""
    by_guid = dict(col.db.all("SELECT guid, id FROM notes"))
    assert len(by_guid) == col.note_count(), "two notes share an ID"
    return by_guid


import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / "addon" / "kukkiri_gate"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import gate_engine
import install_deck

# 1. An ID is the same in every build, on every machine. These two must never change:
#    every note of every deck already imported would be added again.
assert note_guid("kanji", "人") == "614d1ba99293fe6c"
assert note_guid("vocab", "人") == "2ff3a5db0df1d92d"

with tempfile.TemporaryDirectory(prefix="kukkiri_reimport_") as tmp:
    first_deck = build(Path(tmp), "first", FIRST)

    col = Collection(str(Path(tmp) / "collection.anki2"))
    try:
        col.import_anki_package(ImportAnkiPackageRequest(package_path=str(first_deck)))
        first = notes(col)
        cards = col.card_count()
        # 4 intro slides, the level 1 card, the finale, 2 kanji and 2 words.
        assert len(first) == 10, len(first)
        assert first.keys() >= {note_guid("kanji", "人"), note_guid("vocab", "人"), note_guid("slide", "intro 1"), note_guid("slide", "level 60")}

        # User writes a PersonalNotes mnemonic on 人 and 見る BEFORE a newer deck is built later
        backup_json = Path(tmp) / "personal_notes_backup.json"
        k_note = col.get_note(first[note_guid("kanji", "人")])
        k_note["PersonalNotes"] = "Two legs walking — person!"
        col.update_note(k_note)
        v_note = col.get_note(first[note_guid("vocab", "見る")])
        v_note["PersonalNotes"] = "Watch closely!"
        col.update_note(v_note)
        saved_n, restored_n = gate_engine.sync_personal_notes_backup(col, backup_json)
        assert saved_n == 2 and restored_n == 0

        # Anki updates a note only from one changed later, and keeps those times in whole seconds.
        time.sleep(1.2)
        second_deck = build(Path(tmp), "second", SECOND)

        col.import_anki_package(ImportAnkiPackageRequest(package_path=str(second_deck)))
        second = notes(col)

        # 2. Every note of the first import is still the one note it was...
        assert all(second[guid] == nid for guid, nid in first.items())
        # 3. ...only the new word was added, with its one card...
        assert second.keys() - first.keys() == {note_guid("vocab", "見える")}
        assert col.card_count() == cards + 1
        # 4. ...and the note that changed has what the newer deck gives it.
        assert col.get_note(second[note_guid("vocab", "見る")])["Sentence"] == "人を<b>見る</b>"

        # 5. Kukkiri Gate restores PersonalNotes automatically after the newer deck overwrote them!
        saved_n2, restored_n2 = gate_engine.sync_personal_notes_backup(col, backup_json)
        assert saved_n2 == 2 and restored_n2 == 2, (saved_n2, restored_n2)
        assert col.get_note(second[note_guid("kanji", "人")])["PersonalNotes"] == "Two legs walking — person!"
        assert col.get_note(second[note_guid("vocab", "見る")])["PersonalNotes"] == "Watch closely!"

        # 5b. Inline save_personal_note + intentional deletion must NOT resurrect on next backup sync!
        v_note2 = col.get_note(second[note_guid("vocab", "見る")])
        gate_engine.save_personal_note(col, v_note2, "Line 1\nLine 2", backup_json)
        assert col.get_note(v_note2.id)["PersonalNotes"] == "Line 1<br>Line 2"
        gate_engine.save_personal_note(col, col.get_note(v_note2.id), "", backup_json)
        assert col.get_note(v_note2.id)["PersonalNotes"] == ""
        _, restored_after_del = gate_engine.sync_personal_notes_backup(col, backup_json)
        assert restored_after_del == 0 and col.get_note(v_note2.id)["PersonalNotes"] == ""

        # 6. Sibling-buried review kanji (type=2, queue=-3, ivl>=5) MUST keep Guru status!
        gate_engine.sync_gate(col)
        kn_seen = col.get_note(second[note_guid("kanji", "見")])
        for c in kn_seen.cards():
            if c.ord == 0:
                c.type = 2; c.queue = 2; c.ivl = 10; col.update_card(c)
            elif c.ord == 1:
                c.type = 2; c.queue = -3; c.ivl = 10; col.update_card(c)  # sibling-buried!
        rep_buried = gate_engine.sync_gate(col)
        assert rep_buried.guru_kanji_count == 1, f"Buried sibling lost Guru: {rep_buried}"
        assert rep_buried.vocab_unlocked_now >= 2, f"Vocab failed to unlock with buried sibling: {rep_buried}"

        # 7. Suspended-kanji-as-known + mark_levels_known suspends L1 kanji, vocab AND L1 milestone!
        skip_res = gate_engine.mark_levels_known(col, 1)
        assert skip_res["kanji_skipped"] == 1 and skip_res["milestones_skipped"] == 1
        assert skip_res["guru_kanji_count"] == 2

        # 8. Auto-retire mature Twin Picker cards
        kn2 = col.get_note(second[note_guid("kanji", "見")])
        kn2["HasTwins"] = "1"
        kn2["EnableTwinPicker"] = "1"
        col.update_note(kn2)
        tp_card = [c for c in kn2.cards() if c.ord == 2][0]
        tp_card.type = 2
        tp_card.queue = 2
        tp_card.ivl = 25
        col.update_card(tp_card)
        rep_ret = gate_engine.sync_gate(col)
        assert rep_ret.twin_pickers_retired == 1
        assert col.get_card(tp_card.id).queue == -1

        # 9. tools/install_deck.py puts back what importing a newer deck takes off each note:
        #    Kukkiri Gate's tags, the user's own, and the fields a build leaves empty.
        seen = col.get_note(second[note_guid("vocab", "見える")])
        seen.tags += [gate_engine.LOCK_TAG, "mine"]
        col.update_note(seen)
        own_tags = lambda: {nid: install_deck.own_tags(tags.split()) for nid, tags in col.db.all("SELECT id, tags FROM notes")}
        tags_before = own_tags()
        time.sleep(1.2)
        report = install_deck.install(col, build(Path(tmp), "third", THIRD))
        assert col.get_note(seen.id)["Sentence"] == "人が<b>見える</b>"
        # The import did take them off: Gate's tag on 見える and on the retired Twin Picker, and "mine"...
        assert report["tags put back"].keys() >= {gate_engine.LOCK_TAG, gate_engine.TWIN_RETIRED_TAG, "mine"}, report
        # ...and every note has its own tags again, and the fields set on 見 and 人.
        assert own_tags() == tags_before
        assert report["fields put back"] == {"EnableTwinPicker": 1, "PersonalNotes": 1}, report
        assert col.get_note(kn2.id)["EnableTwinPicker"] == "1"
        assert col.get_note(second[note_guid("kanji", "人")])["PersonalNotes"] == "Two legs walking — person!"
        # No note was added, and no card lost its place: the retired Twin Picker is still suspended.
        assert report["new notes"] == 0 and report["cards rescheduled"] == 0, report
        assert col.get_card(tp_card.id).queue == -1
    finally:
        col.close()

print("ALL RE-IMPORT & KUKKIRI GATE TESTS PASSED!")
