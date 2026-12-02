"""Pure Anki Collection engine for Kukkiri Gate (Kanji->Vocab unlock, Twin Picker, Onboarding & PersonalNotes)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

KANJI_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
LOCK_TAG = "kukkiri::locked"
TWIN_REM_TAG = "kukkiri::twin_remediation"
TWIN_RETIRED_TAG = "kukkiri::twin_retired"
KNOWN_SKIP_TAG = "kukkiri::known_skip"

CURATED_GAME_FONTS: list[dict[str, str]] = [
    {
        "id": "tsukumin",
        "family": "KukkiriTsukuMin",
        "file": "kukkiri_tsukumin.otf",
        "label": "Tsukushi Mincho · 7'scarlet",
        "fallback": '"Hiragino Mincho ProN", "Yu Mincho", "Noto Serif JP", serif',
    },
    {
        "id": "matisse",
        "family": "KukkiriMatisse",
        "file": "kukkiri_matisse.otf",
        "label": "SCE Matisse · Vita",
        "fallback": '"Hiragino Mincho ProN", "Noto Serif JP", serif',
    },
    {
        "id": "rodin",
        "family": "KukkiriRodin",
        "file": "kukkiri_rodin.otf",
        "label": "SCE Rodin · Vita",
        "fallback": '"Hiragino Kaku Gothic ProN", "Noto Sans JP", sans-serif',
    },
    {
        "id": "tsukurd",
        "family": "KukkiriTsukuRd",
        "file": "kukkiri_tsukurd.otf",
        "label": "Tsukushi Round · Ayakashi Gohan",
        "fallback": '"Hiragino Maru Gothic ProN", "Meiryo", sans-serif',
    },
    {
        "id": "anito",
        "family": "KukkiriAnito",
        "file": "kukkiri_anito.otf",
        "label": "FOT-Anito · Goes!",
        "fallback": '"UD Digi Kyokasho N-R", "Noto Sans JP", sans-serif',
    },
]

CURATED_SYSTEM_FONTS: list[dict[str, str]] = [
    {
        "id": "kyokasho",
        "label": "UD Digi Kyokasho",
        "stack": '"UD Digi Kyokasho N-R", "UD Digi Kyokasho NK-R", "Klee One", "Hiragino Maru Gothic ProN", serif',
    },
    {
        "id": "gothic",
        "label": "BIZ UDGothic / Noto Sans",
        "stack": '"BIZ UDGothic", "Noto Sans CJK JP", "Noto Sans JP", "Hiragino Kaku Gothic ProN", "Yu Gothic", sans-serif',
    },
]

DEFAULT_CONFIG: dict[str, Any] = {
    "deck_name": "Kukkiri",
    "wk_lock_enabled": True,
    "guru_interval_days": 5,
    "require_both_meaning_and_reading": True,
    "treat_suspended_kanji_as_known": True,
    "count_mature_other_decks": False,
    "other_deck_mature_days": 21,
    "auto_enable_twin_picker_on_lapses": True,
    "twin_picker_lapse_threshold": 2,
    "auto_retire_twin_picker": True,
    "twin_picker_retire_days": 21,
    "font_randomization_enabled": True,
    "protect_personal_notes": True,
    "auto_sync_on_review_end": True,
    "level60_celebrated": False,
}


def get_vision_rank(guru_count: int, total_count: int) -> tuple[str, bool]:
    """Return (display_stage_label, is_level60_complete) from Guru kanji progress."""
    if total_count > 0 and guru_count >= total_count:
        return ("ばっちり · Level 60 Complete ★", True)
    ratio = (guru_count / total_count) if total_count > 0 else 0.0
    if ratio < 1 / 6:
        return ("ぼんやり (L01–10)", False)
    if ratio < 2 / 6:
        return ("うっすら (L11–20)", False)
    if ratio < 3 / 6:
        return ("すっきり (L21–30)", False)
    if ratio < 4 / 6:
        return ("はっきり (L31–40)", False)
    if ratio < 5 / 6:
        return ("くっきり (L41–50)", False)
    return ("ばっちり (L51–60)", False)


@dataclass
class GateReport:
    guru_kanji_count: int = 0
    total_kanji_count: int = 0
    vocab_unlocked_now: int = 0
    vocab_locked_now: int = 0
    vocab_still_locked: int = 0
    twin_pickers_activated: int = 0
    twin_pickers_retired: int = 0
    vision_rank: str = "ぼんやり (L01–10)"
    level60_complete: bool = False


def merge_config(raw: dict[str, Any] | None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    if raw:
        cfg.update(raw)
    return cfg


def extract_kanji(text: str) -> set[str]:
    return set(KANJI_RE.findall(text or ""))


def _collect_mature_other_kanji(col, deck_name: str, mature_days: int) -> set[str]:
    known: set[str] = set()
    cids = col.find_cards(f'-deck:"{deck_name}" is:review prop:ivl>={int(mature_days)}')
    seen_nids = set()
    for cid in cids:
        card = col.get_card(cid)
        if card.nid in seen_nids:
            continue
        seen_nids.add(card.nid)
        note = col.get_note(card.nid)
        if note.fields:
            known.update(extract_kanji(note.fields[0]))
    return known


def sync_gate(col, raw_config: dict[str, Any] | None = None) -> GateReport:
    """
    Synchronize WaniKani-style kanji->vocab locks and lapse-triggered Twin Picker remediation.
    Safe & idempotent:
      - Never touches `kukkiri::intro` or `kukkiri::milestone` cards.
      - Only suspends NEW (type == 0) vocab cards, tagging them with `kukkiri::locked`.
      - Only unsuspends vocab cards carrying `kukkiri::locked` (never overrides manual suspends).
      - Treats manually suspended kanji cards as known when `treat_suspended_kanji_as_known` is enabled.
      - Activates `EnableTwinPicker = 1` on kanji with lapses >= threshold, and auto-retires (suspends)
        mature Twin Picker cards once their interval reaches `twin_picker_retire_days`.
    """
    cfg = merge_config(raw_config)
    report = GateReport()
    deck_name = cfg["deck_name"]
    guru_ivl = int(cfg["guru_interval_days"])
    req_both = bool(cfg["require_both_meaning_and_reading"])
    susp_known = bool(cfg.get("treat_suspended_kanji_as_known", True))
    auto_retire = bool(cfg.get("auto_retire_twin_picker", True))
    retire_days = int(cfg.get("twin_picker_retire_days", 21))

    kanji_nids = col.find_notes(f'deck:"{deck_name}" tag:kukkiri::kanji')
    if not kanji_nids:
        return report

    guru_kanji: set[str] = set()
    if cfg.get("count_mature_other_decks"):
        guru_kanji.update(
            _collect_mature_other_kanji(col, deck_name, int(cfg["other_deck_mature_days"]))
        )

    twins_to_activate: list[int] = []
    twins_to_retire: list[tuple[int, int]] = []
    lapse_thresh = int(cfg["twin_picker_lapse_threshold"])
    auto_twins = bool(cfg["auto_enable_twin_picker_on_lapses"])

    for nid in kanji_nids:
        note = col.get_note(nid)
        if not note.fields:
            continue
        kanji_ch = note.fields[0].strip()
        if not kanji_ch:
            continue
        report.total_kanji_count += 1
        cards = note.cards()

        meaning_ok = False
        reading_ok = False
        max_lapses = 0

        for c in cards:
            if c.ord == 0:
                if (c.queue == 2 and c.ivl >= guru_ivl) or (susp_known and c.queue == -1):
                    meaning_ok = True
                max_lapses = max(max_lapses, c.lapses)
            elif c.ord == 1:
                if (c.queue == 2 and c.ivl >= guru_ivl) or (susp_known and c.queue == -1):
                    reading_ok = True
                max_lapses = max(max_lapses, c.lapses)
            elif c.ord == 2:
                if (
                    auto_retire
                    and c.queue == 2
                    and c.ivl >= retire_days
                    and not note.has_tag(TWIN_RETIRED_TAG)
                ):
                    twins_to_retire.append((c.id, nid))

        is_guru = (meaning_ok and reading_ok) if req_both else (meaning_ok or reading_ok)
        if is_guru:
            guru_kanji.add(kanji_ch)

        has_twins = "HasTwins" in note and bool(note["HasTwins"].strip())
        twin_enabled = "EnableTwinPicker" in note and bool(note["EnableTwinPicker"].strip())
        if (
            auto_twins
            and has_twins
            and not twin_enabled
            and max_lapses >= lapse_thresh
            and not note.has_tag(TWIN_REM_TAG)
        ):
            twins_to_activate.append(nid)

    report.guru_kanji_count = len(guru_kanji)
    report.vision_rank, report.level60_complete = get_vision_rank(
        report.guru_kanji_count, report.total_kanji_count
    )

    if twins_to_activate:
        for nid in twins_to_activate:
            note = col.get_note(nid)
            note["EnableTwinPicker"] = "1"
            note.add_tag(TWIN_REM_TAG)
            col.update_note(note)
            for c in note.cards():
                if c.ord == 2 and c.type == 0:
                    c.due = 5  # right after intro cards, front of new queue
                    col.update_card(c)
        report.twin_pickers_activated = len(twins_to_activate)

    if twins_to_retire:
        col.sched.suspend_cards([cid for cid, _ in twins_to_retire])
        for _, nid in twins_to_retire:
            note = col.get_note(nid)
            note.add_tag(TWIN_RETIRED_TAG)
            col.update_note(note)
        report.twin_pickers_retired = len(twins_to_retire)

    vocab_nids = col.find_notes(f'deck:"{deck_name}" tag:kukkiri::vocab')
    if not vocab_nids:
        return report

    lock_enabled = bool(cfg["wk_lock_enabled"])
    to_suspend: list[tuple[int, int]] = []
    to_unsuspend: list[tuple[int, int]] = []

    for nid in vocab_nids:
        note = col.get_note(nid)
        if not note.fields:
            continue
        expr_kanji = extract_kanji(note.fields[0])
        is_locked_tag = note.has_tag(LOCK_TAG)
        cards = note.cards()
        if not cards:
            continue
        c = cards[0]

        if not lock_enabled:
            if is_locked_tag and c.queue == -1:
                to_unsuspend.append((c.id, nid))
            continue

        all_ready = bool(expr_kanji) and expr_kanji.issubset(guru_kanji)
        if all_ready:
            if is_locked_tag and c.queue == -1:
                to_unsuspend.append((c.id, nid))
        else:
            if c.type == 0 and c.queue == 0:
                to_suspend.append((c.id, nid))
            elif is_locked_tag and c.queue == -1:
                report.vocab_still_locked += 1

    if to_suspend:
        col.sched.suspend_cards([cid for cid, _ in to_suspend])
        for _, nid in to_suspend:
            note = col.get_note(nid)
            note.add_tag(LOCK_TAG)
            col.update_note(note)
        report.vocab_locked_now = len(to_suspend)
        report.vocab_still_locked += len(to_suspend)

    if to_unsuspend:
        col.sched.unsuspend_cards([cid for cid, _ in to_unsuspend])
        for _, nid in to_unsuspend:
            note = col.get_note(nid)
            note.remove_tag(LOCK_TAG)
            col.update_note(note)
        report.vocab_unlocked_now = len(to_unsuspend)

    return report


def unlock_all_vocab(col, raw_config: dict[str, Any] | None = None) -> int:
    """Release all Kukkiri Gate managed `kukkiri::locked` vocab cards."""
    cfg = merge_config(raw_config)
    cfg["wk_lock_enabled"] = False
    rep = sync_gate(col, cfg)
    return rep.vocab_unlocked_now


def mark_levels_known(col, max_level: int, raw_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Non-beginner onboarding: suspend all kanji & vocab in Levels 1..max_level (tagging them
    `kukkiri::known_skip` and clearing any `kukkiri::locked` tag), then run `sync_gate` so
    dependent vocab in Level max_level+1 unlocks immediately.
    """
    cfg = merge_config(raw_config)
    deck_name = cfg["deck_name"]
    max_level = max(1, min(60, int(max_level)))

    cids_to_suspend: list[int] = []
    kanji_skipped = 0
    vocab_skipped = 0

    for lv in range(1, max_level + 1):
        lv_tag = f"kukkiri::level::{lv:02d}"
        nids = col.find_notes(f'deck:"{deck_name}" tag:{lv_tag} (tag:kukkiri::kanji OR tag:kukkiri::vocab)')
        for nid in nids:
            note = col.get_note(nid)
            changed = False
            if note.has_tag(LOCK_TAG):
                note.remove_tag(LOCK_TAG)
                changed = True
            if not note.has_tag(KNOWN_SKIP_TAG):
                note.add_tag(KNOWN_SKIP_TAG)
                changed = True
            if changed:
                col.update_note(note)
            is_kanji = note.has_tag("kukkiri::kanji")
            any_susp = False
            for c in note.cards():
                if c.queue != -1:
                    cids_to_suspend.append(c.id)
                    any_susp = True
            if any_susp:
                if is_kanji:
                    kanji_skipped += 1
                else:
                    vocab_skipped += 1

    if cids_to_suspend:
        col.sched.suspend_cards(cids_to_suspend)

    rep = sync_gate(col, cfg)
    return {
        "max_level": max_level,
        "kanji_skipped": kanji_skipped,
        "vocab_skipped": vocab_skipped,
        "cards_suspended": len(cids_to_suspend),
        "vocab_unlocked_now": rep.vocab_unlocked_now,
        "guru_kanji_count": rep.guru_kanji_count,
    }


def sync_personal_notes_backup(
    col,
    backup_path: Path,
    raw_config: dict[str, Any] | None = None,
) -> tuple[int, int]:
    """
    Preserve user-written `PersonalNotes` across deck `.apkg` re-imports:
      - Any non-empty `PersonalNotes` in the collection is saved to `backup_path` keyed by note `guid`.
      - If a note's `PersonalNotes` is empty in the collection (e.g. overwritten by a deck update)
        while `backup_path` has saved text for its `guid`, restore it automatically.
    Returns `(saved_total, restored_now)`.
    """
    cfg = merge_config(raw_config)
    deck_name = cfg["deck_name"]

    backup: dict[str, str] = {}
    if backup_path.is_file():
        try:
            raw = json.loads(backup_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                backup = {str(k): str(v) for k, v in raw.items() if str(v).strip()}
        except Exception:
            backup = {}

    nids = col.find_notes(f'deck:"{deck_name}" (tag:kukkiri::kanji OR tag:kukkiri::vocab)')
    restored = 0
    dirty = False

    for nid in nids:
        note = col.get_note(nid)
        if "PersonalNotes" not in note:
            continue
        val = note["PersonalNotes"]
        guid = note.guid
        if val.strip():
            if backup.get(guid) != val:
                backup[guid] = val
                dirty = True
        elif guid in backup:
            note["PersonalNotes"] = backup[guid]
            col.update_note(note)
            restored += 1

    if dirty or (backup and not backup_path.is_file()):
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = backup_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(backup_path)

    return len(backup), restored


def compute_level_pace(col, raw_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Compute cross-device per-level progress and elapsed times directly from Anki's
    synced `revlog` table (works across Desktop + AnkiDroid).
    """
    cfg = merge_config(raw_config)
    deck_name = cfg["deck_name"]
    guru_ivl = int(cfg["guru_interval_days"])
    req_both = bool(cfg["require_both_meaning_and_reading"])
    susp_known = bool(cfg.get("treat_suspended_kanji_as_known", True))

    level_stats: list[dict[str, Any]] = []
    first_overall_ms: int | None = None
    last_completed_lvl = 0
    total_guru = 0
    total_kanji = 0

    for lvl in range(1, 61):
        nids = col.find_notes(f'deck:"{deck_name}" tag:kukkiri::kanji tag:kukkiri::level::{lvl:02d}')
        if not nids:
            continue
        lvl_total = len(nids)
        lvl_started = 0
        lvl_guru = 0
        cids_all: list[int] = []
        for nid in nids:
            note = col.get_note(nid)
            m_ok = r_ok = False
            any_seen = False
            for c in note.cards():
                if c.ord in (0, 1):
                    cids_all.append(c.id)
                    if c.type != 0 or (susp_known and c.queue == -1):
                        any_seen = True
                    if c.ord == 0 and ((c.queue == 2 and c.ivl >= guru_ivl) or (susp_known and c.queue == -1)):
                        m_ok = True
                    elif c.ord == 1 and ((c.queue == 2 and c.ivl >= guru_ivl) or (susp_known and c.queue == -1)):
                        r_ok = True
            if any_seen:
                lvl_started += 1
            if (m_ok and r_ok) if req_both else (m_ok or r_ok):
                lvl_guru += 1

        total_kanji += lvl_total
        total_guru += lvl_guru

        min_ts = max_ts = None
        if cids_all:
            placeholders = ",".join("?" for _ in cids_all)
            row = col.db.first(
                f"SELECT MIN(id), MAX(id) FROM revlog WHERE cid IN ({placeholders})",
                *cids_all,
            )
            if row and row[0] is not None:
                min_ts, max_ts = int(row[0]), int(row[1])
                if first_overall_ms is None or min_ts < first_overall_ms:
                    first_overall_ms = min_ts

        if lvl_started == lvl_total and lvl_total > 0:
            last_completed_lvl = lvl

        level_stats.append(
            {
                "level": lvl,
                "total": lvl_total,
                "started": lvl_started,
                "guru": lvl_guru,
                "min_ts": min_ts,
                "max_ts": max_ts,
            }
        )

    rank, l60_done = get_vision_rank(total_guru, total_kanji)
    return {
        "vision_rank": rank,
        "level60_complete": l60_done,
        "total_kanji": total_kanji,
        "total_guru": total_guru,
        "last_completed_level": last_completed_lvl,
        "first_review_ms": first_overall_ms,
        "levels": level_stats,
    }
