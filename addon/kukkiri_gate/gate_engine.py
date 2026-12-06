"""Pure Anki Collection engine for Kukkiri Gate (Kanji->Vocab unlock, Twin Picker, Onboarding & PersonalNotes)."""

from __future__ import annotations

import html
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
PACE_DAYS = 14  # the finish date goes by the new cards started over this many days

CURATED_GAME_FONTS: list[dict[str, str]] = [
    {
        "id": "tsukumin",
        "family": "KukkiriTsukuMin",
        "file": "kukkiri_tsukumin.woff2",
        "legacy_file": "kukkiri_tsukumin.otf",
        "label": "Tsukushi Mincho · 7'scarlet",
        "fallback": '"Hiragino Mincho ProN", "Yu Mincho", "Noto Serif JP", serif',
    },
    {
        "id": "matisse",
        "family": "KukkiriMatisse",
        "file": "kukkiri_matisse.woff2",
        "legacy_file": "kukkiri_matisse.otf",
        "label": "SCE Matisse · Vita",
        "fallback": '"Hiragino Mincho ProN", "Noto Serif JP", serif',
    },
    {
        "id": "rodin",
        "family": "KukkiriRodin",
        "file": "kukkiri_rodin.woff2",
        "legacy_file": "kukkiri_rodin.otf",
        "label": "SCE Rodin · Vita",
        "fallback": '"Hiragino Kaku Gothic ProN", "Noto Sans JP", sans-serif',
    },
    {
        "id": "tsukurd",
        "family": "KukkiriTsukuRd",
        "file": "kukkiri_tsukurd.woff2",
        "legacy_file": "kukkiri_tsukurd.otf",
        "label": "Tsukushi Round · Ayakashi Gohan",
        "fallback": '"Hiragino Maru Gothic ProN", "Meiryo", sans-serif',
    },
    {
        "id": "anito",
        "family": "KukkiriAnito",
        "file": "kukkiri_anito.woff2",
        "legacy_file": "kukkiri_anito.otf",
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
    "twin_picker_again_threshold": 3,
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
    waiting_on_reading: int = 0
    waiting_on_meaning: int = 0
    vocab_unlocked_now: int = 0
    vocab_locked_now: int = 0
    vocab_still_locked: int = 0
    twin_pickers_activated: int = 0
    twin_pickers_retired: int = 0
    vision_rank: str = "ぼんやり (L01–10)"
    level60_complete: bool = False

    @property
    def half_guru_count(self) -> int:
        return self.waiting_on_reading + self.waiting_on_meaning


def merge_config(raw: dict[str, Any] | None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    if raw:
        cfg.update(raw)
    return cfg


def extract_kanji(text: str) -> set[str]:
    return set(KANJI_RE.findall(text or ""))


def _has_tag(tags_str: str, tag: str) -> bool:
    """Case-insensitive Anki space-delimited tag membership check."""
    tl = tag.lower()
    return any(t.lower() == tl for t in (tags_str or "").split())


def _is_card_guru(c_type: int, c_queue: int, c_ivl: int, guru_ivl: int, susp_known: bool) -> bool:
    """
    A kanji card counts as Guru when it is in Review state (`type == 2`) with `ivl >= guru_ivl`
    (including when sibling-buried `queue == -3` or user-buried `queue == -2` for the day!),
    or when manually suspended (`queue == -1`) and `treat_suspended_kanji_as_known` is enabled.
    """
    if c_queue == -1:
        return susp_known
    return c_type == 2 and c_ivl >= guru_ivl


def _model_field_indices(col) -> dict[int, dict[str, int]]:
    out: dict[int, dict[str, int]] = {}
    for m in col.models.all():
        out[int(m["id"])] = {f["name"]: idx for idx, f in enumerate(m["flds"])}
    return out


def _batched_sql_rows(col, query_prefix: str, ids: list[int], chunk_size: int = 900) -> list[tuple]:
    rows: list[tuple] = []
    for i in range(0, len(ids), chunk_size):
        chunk = ids[i : i + chunk_size]
        ph = ",".join("?" for _ in chunk)
        rows.extend(col.db.all(f"{query_prefix} ({ph})", *chunk))
    return rows


def _collect_mature_other_kanji(col, deck_name: str, mature_days: int) -> set[str]:
    known: set[str] = set()
    cids = list(col.find_cards(f'-deck:"{deck_name}" is:review prop:ivl>={int(mature_days)}'))
    if not cids:
        return known
    rows = _batched_sql_rows(
        col,
        "SELECT DISTINCT n.flds FROM cards c JOIN notes n ON c.nid = n.id WHERE c.id IN",
        cids,
    )
    for (flds_str,) in rows:
        if flds_str:
            known.update(extract_kanji(flds_str.split("\x1f", 1)[0]))
    return known


def sync_gate(col, raw_config: dict[str, Any] | None = None) -> GateReport:
    """
    Synchronize WaniKani-style kanji->vocab locks and lapse-triggered Twin Picker remediation.
    Fast & UI-safe: uses batched SQLite reads + bulk tag operations (milliseconds instead of
    thousands of per-note IPC round-trips).
    Safe & idempotent:
      - Never touches `kukkiri::intro` or `kukkiri::milestone` cards.
      - Only suspends NEW (`type == 0, queue == 0`) vocab cards, tagging them with `kukkiri::locked`.
      - Only unsuspends vocab cards carrying `kukkiri::locked` (never overrides manual suspends).
      - Preserves Guru credit even while a kanji sibling is buried (`queue in (-2, -3)`).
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

    kanji_nids = list(col.find_notes(f'deck:"{deck_name}" tag:kukkiri::kanji'))
    if not kanji_nids:
        return report

    fld_idx = _model_field_indices(col)
    guru_kanji: set[str] = set()
    if cfg.get("count_mature_other_decks"):
        guru_kanji.update(
            _collect_mature_other_kanji(col, deck_name, int(cfg["other_deck_mature_days"]))
        )

    # Batch-fetch kanji notes & their cards in 2 fast SQL queries
    k_note_rows = _batched_sql_rows(col, "SELECT id, mid, tags, flds FROM notes WHERE id IN", kanji_nids)
    k_card_rows = _batched_sql_rows(
        col, "SELECT id, nid, ord, type, queue, ivl, lapses FROM cards WHERE nid IN", kanji_nids
    )
    cards_by_nid: dict[int, list[tuple]] = {}
    for row in k_card_rows:
        cards_by_nid.setdefault(int(row[1]), []).append(row)

    deck_kanji: set[str] = set()
    twins_to_activate: list[int] = []
    twins_to_retire: list[tuple[int, int]] = []
    lapse_thresh = int(cfg["twin_picker_lapse_threshold"])
    again_thresh = int(cfg.get("twin_picker_again_threshold", 3))
    auto_twins = bool(cfg["auto_enable_twin_picker_on_lapses"])

    # Count revlog `Again` (ease == 1) presses on already-seen Meaning/Reading cards so
    # struggling Learning cards (where Anki keeps `cards.lapses == 0`) also activate Twin Picker.
    agains_by_cid: dict[int, int] = {}
    if auto_twins and again_thresh > 0:
        seen_mr_cids = [
            int(row[0])
            for row in k_card_rows
            if int(row[2]) in (0, 1) and int(row[3]) != 0
        ]
        for i in range(0, len(seen_mr_cids), 900):
            chunk = seen_mr_cids[i : i + 900]
            ph = ",".join("?" for _ in chunk)
            for cid_r, cnt_r in col.db.all(
                f"SELECT cid, COUNT(*) FROM revlog WHERE ease = 1 AND cid IN ({ph}) GROUP BY cid",
                *chunk,
            ):
                agains_by_cid[int(cid_r)] = int(cnt_r)

    for nid, mid, tags_str, flds_str in k_note_rows:
        fields = flds_str.split("\x1f")
        if not fields:
            continue
        kanji_ch = fields[0].strip()
        if not kanji_ch:
            continue
        deck_kanji.add(kanji_ch)
        report.total_kanji_count += 1

        meaning_ok = False
        reading_ok = False
        max_lapses = 0
        max_agains = 0
        retired_tag = _has_tag(tags_str, TWIN_RETIRED_TAG)

        for cid, _nid, c_ord, c_type, c_queue, c_ivl, c_lapses in cards_by_nid.get(int(nid), ()):
            if c_ord == 0:
                if _is_card_guru(c_type, c_queue, c_ivl, guru_ivl, susp_known):
                    meaning_ok = True
                if c_lapses > max_lapses:
                    max_lapses = c_lapses
                c_agains = agains_by_cid.get(int(cid), 0)
                if c_agains > max_agains:
                    max_agains = c_agains
            elif c_ord == 1:
                if _is_card_guru(c_type, c_queue, c_ivl, guru_ivl, susp_known):
                    reading_ok = True
                if c_lapses > max_lapses:
                    max_lapses = c_lapses
                c_agains = agains_by_cid.get(int(cid), 0)
                if c_agains > max_agains:
                    max_agains = c_agains
            elif c_ord == 2:
                if auto_retire and c_type == 2 and c_queue != -1 and c_ivl >= retire_days and not retired_tag:
                    twins_to_retire.append((int(cid), int(nid)))

        is_guru = (meaning_ok and reading_ok) if req_both else (meaning_ok or reading_ok)
        if is_guru:
            guru_kanji.add(kanji_ch)
        elif req_both and kanji_ch not in guru_kanji:
            if meaning_ok and not reading_ok:
                report.waiting_on_reading += 1
            elif reading_ok and not meaning_ok:
                report.waiting_on_meaning += 1

        fmap = fld_idx.get(int(mid), {})
        ht_i = fmap.get("HasTwins")
        etp_i = fmap.get("EnableTwinPicker")
        has_twins = ht_i is not None and ht_i < len(fields) and bool(fields[ht_i].strip())
        twin_enabled = etp_i is not None and etp_i < len(fields) and bool(fields[etp_i].strip())
        needs_twin_remediation = (
            (lapse_thresh > 0 and max_lapses >= lapse_thresh)
            or (again_thresh > 0 and max_agains >= again_thresh)
        )
        if (
            auto_twins
            and has_twins
            and not twin_enabled
            and needs_twin_remediation
            and not _has_tag(tags_str, TWIN_REM_TAG)
        ):
            twins_to_activate.append(int(nid))

    # Intersect with deck_kanji so `count_mature_other_decks` never inflates count past total_kanji_count
    report.guru_kanji_count = len(guru_kanji & deck_kanji)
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
        col.tags.bulk_add([nid for _, nid in twins_to_retire], TWIN_RETIRED_TAG)
        report.twin_pickers_retired = len(twins_to_retire)

    vocab_nids = list(col.find_notes(f'deck:"{deck_name}" tag:kukkiri::vocab'))
    if not vocab_nids:
        return report

    # Batch-fetch vocab notes (sfld = Expression, avoiding 25 MB of dictionary HTML in flds!) & primary cards
    v_note_rows = _batched_sql_rows(col, "SELECT id, tags, sfld FROM notes WHERE id IN", vocab_nids)
    v_card_rows = _batched_sql_rows(
        col, "SELECT id, nid, type, queue FROM cards WHERE nid IN", vocab_nids
    )
    v_card_by_nid: dict[int, tuple[int, int, int]] = {}
    for cid, nid, c_type, c_queue in v_card_rows:
        if int(nid) not in v_card_by_nid:
            v_card_by_nid[int(nid)] = (int(cid), int(c_type), int(c_queue))

    lock_enabled = bool(cfg["wk_lock_enabled"])
    to_suspend: list[tuple[int, int]] = []
    to_unsuspend: list[tuple[int, int]] = []

    for nid, tags_str, expr in v_note_rows:
        card_info = v_card_by_nid.get(int(nid))
        if not card_info:
            continue
        cid, c_type, c_queue = card_info
        is_locked_tag = _has_tag(tags_str, LOCK_TAG)

        if not lock_enabled:
            if is_locked_tag and c_queue == -1:
                to_unsuspend.append((cid, int(nid)))
            continue

        expr_kanji = extract_kanji(expr)
        # A kana word (する, それ) waits on no kanji.
        all_ready = expr_kanji.issubset(guru_kanji)
        if all_ready:
            if is_locked_tag and c_queue == -1:
                to_unsuspend.append((cid, int(nid)))
        else:
            if c_type == 0 and c_queue == 0:
                to_suspend.append((cid, int(nid)))
            elif is_locked_tag and c_queue == -1:
                report.vocab_still_locked += 1

    if to_suspend:
        col.sched.suspend_cards([cid for cid, _ in to_suspend])
        col.tags.bulk_add([nid for _, nid in to_suspend], LOCK_TAG)
        report.vocab_locked_now = len(to_suspend)
        report.vocab_still_locked += len(to_suspend)

    if to_unsuspend:
        col.sched.unsuspend_cards([cid for cid, _ in to_unsuspend])
        col.tags.bulk_remove([nid for _, nid in to_unsuspend], LOCK_TAG)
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
    Non-beginner onboarding: suspend all kanji, vocab, and level-milestone cards in Levels 1..max_level
    (tagging them `kukkiri::known_skip` and clearing any `kukkiri::locked` tag), then run `sync_gate` so
    dependent vocab in Level max_level+1 unlocks immediately.
    """
    cfg = merge_config(raw_config)
    deck_name = cfg["deck_name"]
    max_level = max(1, min(60, int(max_level)))

    level_terms = " OR ".join(f"tag:kukkiri::level::{lv:02d}" for lv in range(1, max_level + 1))
    nids = list(
        col.find_notes(
            f'deck:"{deck_name}" ({level_terms}) (tag:kukkiri::kanji OR tag:kukkiri::vocab OR tag:kukkiri::milestone)'
        )
    )
    if not nids:
        rep = sync_gate(col, cfg)
        return {
            "max_level": max_level,
            "kanji_skipped": 0,
            "vocab_skipped": 0,
            "milestones_skipped": 0,
            "cards_suspended": 0,
            "vocab_unlocked_now": rep.vocab_unlocked_now,
            "guru_kanji_count": rep.guru_kanji_count,
        }

    note_rows = _batched_sql_rows(col, "SELECT id, tags FROM notes WHERE id IN", nids)
    card_rows = _batched_sql_rows(col, "SELECT id, nid, queue FROM cards WHERE nid IN", nids)
    unsusp_by_nid: dict[int, list[int]] = {}
    for cid, nid, c_queue in card_rows:
        if c_queue != -1:
            unsusp_by_nid.setdefault(int(nid), []).append(int(cid))

    cids_to_suspend: list[int] = []
    nids_to_unlock_tag: list[int] = []
    nids_to_skip_tag: list[int] = []
    kanji_skipped = 0
    vocab_skipped = 0
    milestones_skipped = 0

    for nid, tags_str in note_rows:
        nid_i = int(nid)
        if _has_tag(tags_str, LOCK_TAG):
            nids_to_unlock_tag.append(nid_i)
        if not _has_tag(tags_str, KNOWN_SKIP_TAG):
            nids_to_skip_tag.append(nid_i)
        cids = unsusp_by_nid.get(nid_i, [])
        if cids:
            cids_to_suspend.extend(cids)
            if _has_tag(tags_str, "kukkiri::kanji"):
                kanji_skipped += 1
            elif _has_tag(tags_str, "kukkiri::vocab"):
                vocab_skipped += 1
            elif _has_tag(tags_str, "kukkiri::milestone"):
                milestones_skipped += 1

    if nids_to_unlock_tag:
        col.tags.bulk_remove(nids_to_unlock_tag, LOCK_TAG)
    if nids_to_skip_tag:
        col.tags.bulk_add(nids_to_skip_tag, KNOWN_SKIP_TAG)
    if cids_to_suspend:
        col.sched.suspend_cards(cids_to_suspend)

    rep = sync_gate(col, cfg)
    return {
        "max_level": max_level,
        "kanji_skipped": kanji_skipped,
        "vocab_skipped": vocab_skipped,
        "milestones_skipped": milestones_skipped,
        "cards_suspended": len(cids_to_suspend),
        "vocab_unlocked_now": rep.vocab_unlocked_now,
        "guru_kanji_count": rep.guru_kanji_count,
    }


def _load_pnotes_backup(backup_path: Path) -> dict[str, str]:
    if not backup_path.is_file():
        return {}
    try:
        raw = json.loads(backup_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return {str(k): str(v) for k, v in raw.items() if str(v).strip()}
    except Exception:
        pass
    return {}


def _write_pnotes_backup(backup_path: Path, backup: dict[str, str]) -> None:
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = backup_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(backup_path)


def update_personal_note_backup_entry(guid: str, val: str, backup_path: Path) -> None:
    """
    Update a single note's entry in `personal_notes_backup.json` when the user actively edits
    or clears `PersonalNotes` (so deliberate deletions stay deleted and never resurrect).
    """
    backup = _load_pnotes_backup(backup_path)
    cleaned = (val or "").strip()
    if cleaned:
        if backup.get(guid) != val:
            backup[guid] = val
            _write_pnotes_backup(backup_path, backup)
    elif guid in backup:
        del backup[guid]
        _write_pnotes_backup(backup_path, backup)


def save_personal_note(col, note, plain_text: str, backup_path: Path) -> str:
    """
    Save plain text from the inline card editor into a Kukkiri note's `PersonalNotes` field
    and synchronize `personal_notes_backup.json` atomically. Returns the stored HTML value.
    """
    if "PersonalNotes" not in note:
        return ""
    cleaned = (plain_text or "").replace("\r\n", "\n").strip()
    stored = html.escape(cleaned).replace("\n", "<br>") if cleaned else ""
    note["PersonalNotes"] = stored
    col.update_note(note)
    update_personal_note_backup_entry(note.guid, stored, backup_path)
    return stored


def sync_personal_notes_backup(
    col,
    backup_path: Path,
    raw_config: dict[str, Any] | None = None,
) -> tuple[int, int]:
    """
    Preserve user-written `PersonalNotes` across deck `.apkg` re-imports (fast batched SQL):
      - Any non-empty `PersonalNotes` in the collection is saved to `backup_path` keyed by note `guid`.
      - If a note's `PersonalNotes` is empty in the collection (e.g. overwritten by a deck update)
        while `backup_path` has saved text for its `guid`, restore it automatically.
    Returns `(saved_total, restored_now)`.
    """
    cfg = merge_config(raw_config)
    deck_name = cfg["deck_name"]

    backup = _load_pnotes_backup(backup_path)
    nids = list(col.find_notes(f'deck:"{deck_name}" (tag:kukkiri::kanji OR tag:kukkiri::vocab)'))
    if not nids:
        return len(backup), 0

    fld_idx = _model_field_indices(col)
    # Fast-path: when PersonalNotes is the final field of a model (all Kukkiri notetypes), an empty
    # PersonalNotes makes `flds` end with '\x1f'. Filter in SQLite so we never haul 25 MB of HTML across IPC!
    pnote_mids = {
        mid: (fmap["PersonalNotes"], fmap["PersonalNotes"] == len(fmap) - 1)
        for mid, fmap in fld_idx.items()
        if "PersonalNotes" in fmap
    }
    if not pnote_mids:
        return len(backup), 0

    all_last_field = all(is_last for _, is_last in pnote_mids.values())
    if all_last_field:
        # Fetch only notes whose PersonalNotes is non-empty OR whose guid is in backup (needs check/restore)
        rows = _batched_sql_rows(
            col,
            "SELECT id, guid, mid, flds FROM notes WHERE substr(flds, -1) != char(31) AND id IN",
            nids,
        )
        seen_nids = {int(r[0]) for r in rows}
        if backup:
            b_guids = list(backup.keys())
            for i in range(0, len(b_guids), 900):
                chunk = b_guids[i : i + 900]
                ph = ",".join("?" for _ in chunk)
                for r in col.db.all(f"SELECT id, guid, mid, flds FROM notes WHERE guid IN ({ph})", *chunk):
                    if int(r[0]) not in seen_nids:
                        rows.append(r)
                        seen_nids.add(int(r[0]))
    else:
        rows = _batched_sql_rows(col, "SELECT id, guid, mid, flds FROM notes WHERE id IN", nids)

    to_restore: list[tuple[int, str]] = []
    dirty = False

    for nid, guid, mid, flds_str in rows:
        pinfo = pnote_mids.get(int(mid))
        if pinfo is None:
            continue
        pn_i = pinfo[0]
        fields = flds_str.split("\x1f")
        if pn_i >= len(fields):
            continue
        val = fields[pn_i]
        if val.strip():
            if backup.get(guid) != val:
                backup[guid] = val
                dirty = True
        elif guid in backup:
            to_restore.append((int(nid), backup[guid]))

    if to_restore:
        notes_to_update = []
        for nid, saved_val in to_restore:
            note = col.get_note(nid)
            if "PersonalNotes" in note:
                note["PersonalNotes"] = saved_val
                notes_to_update.append(note)
        if notes_to_update:
            if hasattr(col, "update_notes"):
                col.update_notes(notes_to_update)
            else:
                for n in notes_to_update:
                    col.update_note(n)

    if dirty or (backup and not backup_path.is_file()):
        _write_pnotes_backup(backup_path, backup)

    return len(backup), len(to_restore)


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

    kanji_nids = list(col.find_notes(f'deck:"{deck_name}" tag:kukkiri::kanji'))
    if not kanji_nids:
        return {
            "vision_rank": "ぼんやり (L01–10)",
            "level60_complete": False,
            "total_kanji": 0,
            "total_guru": 0,
            "waiting_on_reading": 0,
            "waiting_on_meaning": 0,
            "half_guru_count": 0,
            "last_completed_level": 0,
            "first_review_ms": None,
            "levels": [],
        }

    note_rows = _batched_sql_rows(col, "SELECT id, tags FROM notes WHERE id IN", kanji_nids)
    card_rows = _batched_sql_rows(
        col, "SELECT id, nid, ord, type, queue, ivl FROM cards WHERE nid IN", kanji_nids
    )
    cards_by_nid: dict[int, list[tuple]] = {}
    for row in card_rows:
        cards_by_nid.setdefault(int(row[1]), []).append(row)

    lvl_re = re.compile(r"kukkiri::level::(\d{2})", re.I)
    nids_by_lvl: dict[int, list[int]] = {}
    for nid, tags_str in note_rows:
        m = lvl_re.search(tags_str or "")
        if m:
            nids_by_lvl.setdefault(int(m.group(1)), []).append(int(nid))

    level_stats: list[dict[str, Any]] = []
    first_overall_ms: int | None = None
    last_completed_lvl = 0
    total_guru = 0
    total_kanji = 0
    total_waiting_reading = 0
    total_waiting_meaning = 0

    for lvl in range(1, 61):
        lv_nids = nids_by_lvl.get(lvl)
        if not lv_nids:
            continue
        lvl_total = len(lv_nids)
        lvl_started = 0
        lvl_guru = 0
        cids_all: list[int] = []
        for nid in lv_nids:
            m_ok = r_ok = False
            any_seen = False
            for cid, _nid, c_ord, c_type, c_queue, c_ivl in cards_by_nid.get(nid, ()):
                if c_ord in (0, 1):
                    cids_all.append(int(cid))
                    if c_type != 0 or (susp_known and c_queue == -1):
                        any_seen = True
                    if c_ord == 0 and _is_card_guru(c_type, c_queue, c_ivl, guru_ivl, susp_known):
                        m_ok = True
                    elif c_ord == 1 and _is_card_guru(c_type, c_queue, c_ivl, guru_ivl, susp_known):
                        r_ok = True
            if any_seen:
                lvl_started += 1
            if (m_ok and r_ok) if req_both else (m_ok or r_ok):
                lvl_guru += 1
            elif req_both:
                if m_ok and not r_ok:
                    total_waiting_reading += 1
                elif r_ok and not m_ok:
                    total_waiting_meaning += 1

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
        "waiting_on_reading": total_waiting_reading,
        "waiting_on_meaning": total_waiting_meaning,
        "half_guru_count": total_waiting_reading + total_waiting_meaning,
        "last_completed_level": last_completed_lvl,
        "first_review_ms": first_overall_ms,
        "levels": level_stats,
    }


def compute_finish(col, raw_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    How many cards of the deck are still new, and how many days they will take at the pace
    new cards have been started lately.

    A card is left when it is new and either not suspended or locked by the gate: cards
    suspended by hand or skipped as known are never coming. The pace is the number of cards
    first answered over the last `PACE_DAYS` whole days (fewer when the deck is younger than
    that, and today alone on the deck's first day), so days off count against it.
    """
    cfg = merge_config(raw_config)
    deck_name = cfg["deck_name"]
    cards_left = len(col.find_cards(f'deck:"{deck_name}" is:new (-is:suspended OR tag:{LOCK_TAG})'))

    seen_cids = list(col.find_cards(f'deck:"{deck_name}" -is:new'))
    firsts: list[int] = []  # when each card was first answered, in seconds
    for i in range(0, len(seen_cids), 900):
        chunk = seen_cids[i : i + 900]
        ph = ",".join("?" for _ in chunk)
        firsts.extend(
            int(row[0]) // 1000
            for row in col.db.all(
                f"SELECT MIN(id) FROM revlog WHERE ease > 0 AND cid IN ({ph}) GROUP BY cid", *chunk
            )
        )
    per_day = 0.0
    today_start = col.sched.day_cutoff - 86400
    if firsts:
        days = min(PACE_DAYS, -(-(today_start - min(firsts)) // 86400))
        if days > 0:
            since, until = today_start - days * 86400, today_start
        else:
            days, since, until = 1, today_start, col.sched.day_cutoff
        per_day = sum(1 for ts in firsts if since <= ts < until) / days

    days_left = None
    if cards_left == 0:
        days_left = 0
    elif per_day > 0:
        days_left = -(-cards_left // per_day)
    return {
        "cards_left": cards_left,
        "cards_started": len(seen_cids),
        "per_day": per_day,
        "days_left": None if days_left is None else int(days_left),
        # Anki's day, which starts at the rollover hour, so not always the calendar's
        "finish_on": None if days_left is None else today_start + int(days_left) * 86400,
    }
