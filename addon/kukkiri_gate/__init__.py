"""Anki Desktop entry point for Kukkiri Gate."""

from __future__ import annotations

import time

from aqt import gui_hooks, mw
from aqt.qt import QAction, QMenu
from aqt.utils import showInfo, tooltip

from .gate_engine import compute_level_pace, merge_config, sync_gate, unlock_all_build, unlock_all_vocab


def _get_cfg() -> dict:
    return merge_config(mw.addonManager.getConfig(__name__))


def _save_cfg(cfg: dict) -> None:
    mw.addonManager.writeConfig(__name__, cfg)


def run_sync(silent: bool = False) -> None:
    if not mw.col:
        return
    cfg = _get_cfg()
    rep = sync_gate(mw.col, cfg)
    if (rep.vocab_unlocked_now or rep.vocab_locked_now or rep.twin_pickers_activated
            or rep.build_unlocked_now or rep.build_locked_now):
        mw.reset()

    if rep.level60_complete and not cfg.get("level60_celebrated", False):
        cfg["level60_celebrated"] = True
        _save_cfg(cfg)
        showInfo(
            "Level 60 Complete — ばっちり ★\n\n"
            f"All {rep.total_kanji_count}/{rep.total_kanji_count} Kukkiri kanji have reached Guru "
            "(100% of Jōyō + 91 high-frequency immersion kanji).\n\n"
            "You now have ~98–99%+ kanji coverage across mainstream anime and ~95–98%+ across visual novels "
            "and light novels like Clannad, Steins;Gate, Death Note, and Frieren.\n\n"
            "おめでとうございます！"
        )

    if not silent:
        parts = []
        if rep.total_kanji_count:
            parts.append(f"[{rep.vision_rank}] Guru: {rep.guru_kanji_count}/{rep.total_kanji_count}")
            if rep.vocab_unlocked_now:
                parts.append(f"Unlocked {rep.vocab_unlocked_now} vocab")
            if rep.vocab_locked_now:
                parts.append(f"Locked {rep.vocab_locked_now} new vocab")
            if rep.twin_pickers_activated:
                parts.append(f"Activated {rep.twin_pickers_activated} Twin Picker cards")
            parts.append(f"Locked remaining: {rep.vocab_still_locked}")
        if rep.build_unlocked_now:
            parts.append(f"Unlocked {rep.build_unlocked_now} Build")
        if rep.build_still_locked:
            parts.append(f"Build waiting: {rep.build_still_locked}")
        if rep.build_disabled:
            parts.append("Build cards off")
        tooltip("Kukkiri Gate · " + (" | ".join(parts) or "nothing to do"), period=4500)
    elif rep.vocab_unlocked_now or rep.twin_pickers_activated or rep.build_unlocked_now:
        msg = [f"[{rep.vision_rank}]"] if rep.total_kanji_count else []
        if rep.vocab_unlocked_now:
            msg.append(f"Unlocked {rep.vocab_unlocked_now} vocab cards")
        if rep.twin_pickers_activated:
            msg.append(f"Activated {rep.twin_pickers_activated} Twin Picker cards")
        if rep.build_unlocked_now:
            msg.append(f"Unlocked {rep.build_unlocked_now} Shikkuri Build cards")
        tooltip("Kukkiri Gate · " + " · ".join(msg), period=4000)


def toggle_gate_mode() -> None:
    if not mw.col:
        return
    cfg = _get_cfg()
    if cfg["wk_lock_enabled"]:
        cfg["wk_lock_enabled"] = False
        _save_cfg(cfg)
        n = unlock_all_vocab(mw.col, cfg)
        mw.reset()
        showInfo(
            f"Kukkiri Gate Auto-Lock is now OFF.\n\n"
            f"Unsuspended {n} previously locked vocab cards (falling back to mini-wave deck order)."
        )
    else:
        cfg["wk_lock_enabled"] = True
        _save_cfg(cfg)
        rep = sync_gate(mw.col, cfg)
        mw.reset()
        showInfo(
            f"Kukkiri Gate Auto-Lock is now ON (Guru threshold: {cfg['guru_interval_days']} days).\n\n"
            f"Guru kanji: {rep.guru_kanji_count}/{rep.total_kanji_count}\n"
            f"Locked new vocab waiting on kanji: {rep.vocab_still_locked}\n"
            f"Unlocked right now: {rep.vocab_unlocked_now}"
        )


def toggle_build_cards() -> None:
    if not mw.col:
        return
    cfg = _get_cfg()
    cfg["build_cards_enabled"] = not cfg["build_cards_enabled"]
    _save_cfg(cfg)
    rep = sync_gate(mw.col, cfg)
    mw.reset()
    if cfg["build_cards_enabled"]:
        showInfo(
            "Shikkuri Build cards are ON.\n\n"
            f"Turned back on: {rep.build_unlocked_now}\n"
            f"Waiting for their Catch card: {rep.build_still_locked}"
        )
    else:
        showInfo(
            "Shikkuri Build cards are OFF.\n\n"
            f"Suspended {rep.build_disabled} Build cards. Turn them back on from this menu."
        )


def toggle_build_gate() -> None:
    if not mw.col:
        return
    cfg = _get_cfg()
    cfg["build_lock_enabled"] = not cfg["build_lock_enabled"]
    _save_cfg(cfg)
    if cfg["build_lock_enabled"]:
        rep = sync_gate(mw.col, cfg)
        mw.reset()
        showInfo(
            "Shikkuri Build lock is now ON.\n\n"
            f"Each Build card waits until its Catch card reaches a {cfg['build_unlock_days']}-day interval.\n"
            f"Waiting now: {rep.build_still_locked}"
        )
    else:
        n = unlock_all_build(mw.col, cfg)
        mw.reset()
        showInfo(
            "Shikkuri Build lock is now OFF.\n\n"
            f"Unsuspended {n} Build cards (falling back to deck order)."
        )


def _on_auto_hook(*_args, **_kwargs) -> None:
    cfg = _get_cfg()
    if cfg.get("auto_sync_on_review_end", True):
        run_sync(silent=True)


def show_level_pace() -> None:
    if not mw.col:
        return
    cfg = _get_cfg()
    info = compute_level_pace(mw.col, cfg)
    if not info["total_kanji"]:
        showInfo("No Kukkiri kanji notes found in deck: " + cfg["deck_name"])
        return

    lines = [
        f"Stage: {info['vision_rank']}",
        f"Guru kanji: {info['total_guru']} / {info['total_kanji']}",
        f"Levels cleared (all kanji started): {info['last_completed_level']} / 60",
    ]
    if info["first_review_ms"] and info["last_completed_level"] > 0:
        now_ms = int(time.time() * 1000)
        elapsed_days = max(0.1, (now_ms - info["first_review_ms"]) / 86_400_000)
        avg_days = elapsed_days / info["last_completed_level"]
        rem_days = avg_days * (60 - info["last_completed_level"])
        eta_str = time.strftime("%b %d, %Y", time.localtime(time.time() + rem_days * 86400))
        lines.append(f"Average pace: {avg_days:.1f} days / level")
        if info["last_completed_level"] < 60:
            lines.append(f"Projected Level 60 finish: {eta_str}")

    recent = [lv for lv in info["levels"] if lv["started"] > 0][-5:]
    if recent:
        lines.append("\nRecent Levels:")
        for lv in recent:
            dur = ""
            if lv["min_ts"] and lv["max_ts"] and lv["max_ts"] > lv["min_ts"]:
                d_days = (lv["max_ts"] - lv["min_ts"]) / 86_400_000
                dur = f" ({d_days:.1f}d span)" if d_days >= 1 else f" ({d_days * 24:.1f}h span)"
            lines.append(
                f"  L{lv['level']:02d}: {lv['started']}/{lv['total']} started · {lv['guru']}/{lv['total']} Guru{dur}"
            )
    showInfo("\n".join(lines), title="Kukkiri Gate — Level Pace & ETA")


def _setup_menu() -> None:
    menu = QMenu("Kukkiri Gate", mw)
    act_sync = QAction("Sync Unlocks Now", mw)
    act_sync.triggered.connect(lambda: run_sync(silent=False))
    menu.addAction(act_sync)

    act_pace = QAction("View Level Pace & ETA", mw)
    act_pace.triggered.connect(show_level_pace)
    menu.addAction(act_pace)

    act_toggle = QAction("Toggle Vocab Auto-Lock (On/Off)", mw)
    act_toggle.triggered.connect(toggle_gate_mode)
    menu.addAction(act_toggle)

    act_cards = QAction("Toggle Shikkuri Build Cards (On/Off)", mw)
    act_cards.triggered.connect(toggle_build_cards)
    menu.addAction(act_cards)

    act_build = QAction("Toggle Shikkuri Build Lock (On/Off)", mw)
    act_build.triggered.connect(toggle_build_gate)
    menu.addAction(act_build)

    mw.form.menuTools.addMenu(menu)


gui_hooks.main_window_did_init.append(_setup_menu)
gui_hooks.profile_did_open.append(_on_auto_hook)
gui_hooks.sync_did_finish.append(_on_auto_hook)
gui_hooks.reviewer_will_end.append(_on_auto_hook)
