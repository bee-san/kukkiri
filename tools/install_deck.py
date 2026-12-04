#!/usr/bin/env python3
"""
Puts a newer build of the deck into an Anki collection, keeping what Anki's import takes off.

Anki updates each note from the package: its fields and its tags. That takes off the tags
Kukkiri Gate set (it unlocks only the words tagged `kukkiri::locked`, so they'd stay locked),
your own tags, and the fields a build leaves empty for the collection to fill
(`EnableTwinPicker`, `PersonalNotes`). This puts them back after the import, and counts the
cards whose scheduling the import changed, which should be none.

Close Anki first. A backup is made in the profile's `backups` folder, where Anki's
File → Switch profile → Open backup finds it. Needs `anki`, as `build_apkg.py` does.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import sys
from collections import Counter
from pathlib import Path

from anki.collection import Collection, ImportAnkiPackageRequest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "addon" / "kukkiri_gate"))
from gate_engine import KNOWN_SKIP_TAG, LOCK_TAG, TWIN_REM_TAG, TWIN_RETIRED_TAG

GATE_TAGS = {LOCK_TAG, TWIN_REM_TAG, TWIN_RETIRED_TAG, KNOWN_SKIP_TAG}
OWN_FIELDS = ("EnableTwinPicker", "PersonalNotes")
SCHEDULING = "SELECT id, type, queue, due, ivl, factor, reps, lapses FROM cards"


def own_tags(tags: list[str]) -> set[str]:
    """The tags no build sets: Kukkiri Gate's and the user's."""
    return {tag for tag in tags if tag in GATE_TAGS or not tag.startswith("kukkiri::")}


def install(col: Collection, package: Path) -> dict:
    """Imports `package` into `col`, puts back each note's own tags and fields, and says what it did."""
    before = {}
    for nid in col.find_notes("note:kukkiri_*"):
        note = col.get_note(nid)
        before[nid] = (own_tags(note.tags), {name: note[name] for name in OWN_FIELDS if name in note and note[name]})
    cards = {row[0]: row[1:] for row in col.db.all(SCHEDULING)}

    col.import_anki_package(ImportAnkiPackageRequest(package_path=str(package)))

    tags_back, fields_back, changed = Counter(), Counter(), []
    for nid, (tags, fields) in before.items():
        note = col.get_note(nid)
        lost = tags - set(note.tags)
        emptied = {name: value for name, value in fields.items() if note[name] != value}
        if lost or emptied:
            note.tags = sorted(set(note.tags) | lost)
            for name, value in emptied.items():
                note[name] = value
            changed.append(note)
            tags_back.update(lost)
            fields_back.update(emptied.keys())
    col.update_notes(changed)

    return {
        "notes": len(before),
        "new notes": len(col.find_notes("note:kukkiri_*")) - len(before),
        "tags put back": dict(tags_back),
        "fields put back": dict(fields_back),
        "cards rescheduled": sum(1 for row in col.db.all(SCHEDULING) if row[0] in cards and cards[row[0]] != row[1:]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Put a newer build of the deck into Anki, keeping each note's own tags and fields.")
    parser.add_argument("package", type=Path, help="The deck, such as build/Kukkiri-i1.apkg")
    parser.add_argument("--collection", type=Path, default=Path(os.environ.get("APPDATA", "")) / "Anki2" / "User 1" / "collection.anki2", help="Anki must be closed")
    args = parser.parse_args()

    backups = args.collection.parent / "backups"
    col = Collection(str(args.collection))
    # Anki prints the stack of every call that takes over 0.2 seconds, as each of these does.
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            made = col.create_backup(backup_folder=str(backups), force=True, wait_for_completion=True)
            report = install(col, args.package)
        finally:
            col.close()
    print(f"Backup made in {backups}" if made else f"Nothing changed since the last backup in {backups}")
    for name, value in report.items():
        print(f"{name}: {value}")
    if report["cards rescheduled"]:
        sys.exit("The import changed some cards' scheduling. Open the backup in Anki to undo it.")


if __name__ == "__main__":
    main()
