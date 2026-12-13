"""Pure Anki Collection engine for Kukkiri Gate (Kanji->Vocab unlock, Twin Picker remediation,
and Shikkuri Build unlock)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

KANJI_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
LOCK_TAG = "kukkiri::locked"
TWIN_REM_TAG = "kukkiri::twin_remediation"
# Marks a Shikkuri Build card the gate suspended. It lives in the card's custom data, not in a note
# tag, because importing a newer Shikkuri replaces note tags and would strand the card suspended.
BUILD_LOCK_KEY = "kg"

DEFAULT_CONFIG: dict[str, Any] = {
    "deck_name": "Kukkiri",
    "wk_lock_enabled": True,
    "guru_interval_days": 5,
    "require_both_meaning_and_reading": True,
    "count_mature_other_decks": False,
    "other_deck_mature_days": 21,
    "auto_enable_twin_picker_on_lapses": True,
    "twin_picker_lapse_threshold": 2,
    "auto_sync_on_review_end": True,
    "level60_celebrated": False,
    "shikkuri_deck_name": "Shikkuri",
    "build_cards_enabled": True,
    "build_lock_enabled": True,
    "build_unlock_days": 21,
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
    vision_rank: str = "ぼんやり (L01–10)"
    level60_complete: bool = False
    build_unlocked_now: int = 0
    build_locked_now: int = 0
    build_still_locked: int = 0
    build_disabled: int = 0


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


def _custom(card) -> dict[str, Any]:
    try:
        data = json.loads(card.custom_data or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _set_build_mark(col, card, on: bool) -> None:
    data = _custom(card)
    if on:
        data[BUILD_LOCK_KEY] = 1
    else:
        data.pop(BUILD_LOCK_KEY, None)
    card.custom_data = json.dumps(data, separators=(",", ":")) if data else ""
    col.update_card(card)


def sync_build(col, cfg: dict[str, Any], report: GateReport) -> None:
    """
    Keep each new Shikkuri Build card suspended until its point's Catch card has a review
    interval of `build_unlock_days`. Recognise first, then produce. With `build_cards_enabled`
    off, keep every Build card suspended, studied or not.
      - Marks each card it suspends in the card's custom data.
      - Only unsuspends Build cards carrying that mark (never overrides manual suspends).
      - A Build card you have already studied is never locked again, only switched off.
    """
    deck = cfg["shikkuri_deck_name"]
    build_cids = col.find_cards(f'deck:"{deck}" card:Build')
    if not build_cids:
        return
    days = int(cfg["build_unlock_days"])
    cards_on = bool(cfg["build_cards_enabled"])
    enabled = bool(cfg["build_lock_enabled"])
    ready: set[int] = set()
    for cid in col.find_cards(f'deck:"{deck}" card:Catch'):
        c = col.get_card(cid)
        if c.type == 2 and c.ivl >= days:
            ready.add(c.nid)

    to_suspend = []
    to_unsuspend = []
    for cid in build_cids:
        c = col.get_card(cid)
        marked = BUILD_LOCK_KEY in _custom(c)
        if not cards_on:
            if c.queue != -1:
                to_suspend.append(c)
            elif marked:
                report.build_disabled += 1
            continue
        if not enabled or c.nid in ready or c.type != 0:
            if marked:
                to_unsuspend.append(c)
        elif c.type == 0 and c.queue == 0:
            to_suspend.append(c)
        elif marked and c.queue == -1:
            report.build_still_locked += 1

    if to_suspend:
        col.sched.suspend_cards([c.id for c in to_suspend])
        for c in to_suspend:
            _set_build_mark(col, col.get_card(c.id), True)
        if cards_on:
            report.build_locked_now = len(to_suspend)
            report.build_still_locked += len(to_suspend)
        else:
            report.build_disabled += len(to_suspend)
    if to_unsuspend:
        col.sched.unsuspend_cards([c.id for c in to_unsuspend])
        for c in to_unsuspend:
            _set_build_mark(col, col.get_card(c.id), False)
        report.build_unlocked_now = len(to_unsuspend)


def unlock_all_build(col, raw_config: dict[str, Any] | None = None) -> int:
    """Release every Build card Kukkiri Gate suspended."""
    cfg = merge_config(raw_config)
    cfg["build_cards_enabled"] = True
    cfg["build_lock_enabled"] = False
    report = GateReport()
    sync_build(col, cfg, report)
    return report.build_unlocked_now


def sync_gate(col, raw_config: dict[str, Any] | None = None) -> GateReport:
    """
    Synchronize WaniKani-style kanji->vocab locks and lapse-triggered Twin Picker remediation.
    Safe & idempotent:
      - Never touches `kukkiri::intro` cards.
      - Only suspends NEW (type == 0) vocab cards, tagging them with `kukkiri::locked`.
      - Only unsuspends vocab cards carrying `kukkiri::locked` (never overrides manual suspends).
      - Automatically sets `EnableTwinPicker = 1` on kanji notes with lapses >= threshold.
      - Gates Shikkuri Build cards (see `sync_build`), with or without the Kukkiri deck.
    """
    cfg = merge_config(raw_config)
    report = GateReport()
    sync_build(col, cfg, report)
    deck_name = cfg["deck_name"]
    guru_ivl = int(cfg["guru_interval_days"])
    req_both = bool(cfg["require_both_meaning_and_reading"])

    kanji_nids = col.find_notes(f'deck:"{deck_name}" tag:kukkiri::kanji')
    if not kanji_nids:
        return report

    guru_kanji: set[str] = set()
    if cfg.get("count_mature_other_decks"):
        guru_kanji.update(
            _collect_mature_other_kanji(col, deck_name, int(cfg["other_deck_mature_days"]))
        )

    twins_to_activate: list[int] = []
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
                if c.queue == 2 and c.ivl >= guru_ivl:
                    meaning_ok = True
                max_lapses = max(max_lapses, c.lapses)
            elif c.ord == 1:
                if c.queue == 2 and c.ivl >= guru_ivl:
                    reading_ok = True
                max_lapses = max(max_lapses, c.lapses)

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


def compute_level_pace(col, raw_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Compute cross-device per-level progress and elapsed times directly from Anki's
    synced `revlog` table (works across Desktop + AnkiDroid).
    """
    cfg = merge_config(raw_config)
    deck_name = cfg["deck_name"]
    guru_ivl = int(cfg["guru_interval_days"])
    req_both = bool(cfg["require_both_meaning_and_reading"])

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
                    if c.type != 0:
                        any_seen = True
                    if c.ord == 0 and c.queue == 2 and c.ivl >= guru_ivl:
                        m_ok = True
                    elif c.ord == 1 and c.queue == 2 and c.ivl >= guru_ivl:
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
