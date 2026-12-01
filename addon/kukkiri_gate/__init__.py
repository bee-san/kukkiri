"""Anki Desktop entry point for Kukkiri Gate."""

from __future__ import annotations

from aqt import gui_hooks, mw
from aqt.qt import QAction, QMenu
from aqt.utils import showInfo, tooltip

from .gate_engine import merge_config, sync_gate, unlock_all_vocab


def _get_cfg() -> dict:
    return merge_config(mw.addonManager.getConfig(__name__))


def _save_cfg(cfg: dict) -> None:
    mw.addonManager.writeConfig(__name__, cfg)


def run_sync(silent: bool = False) -> None:
    if not mw.col:
        return
    cfg = _get_cfg()
    rep = sync_gate(mw.col, cfg)
    if rep.vocab_unlocked_now or rep.vocab_locked_now or rep.twin_pickers_activated:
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
        parts = [f"[{rep.vision_rank}] Guru: {rep.guru_kanji_count}/{rep.total_kanji_count}"]
        if rep.vocab_unlocked_now:
            parts.append(f"Unlocked {rep.vocab_unlocked_now} vocab")
        if rep.vocab_locked_now:
            parts.append(f"Locked {rep.vocab_locked_now} new vocab")
        if rep.twin_pickers_activated:
            parts.append(f"Activated {rep.twin_pickers_activated} Twin Picker cards")
        parts.append(f"Locked remaining: {rep.vocab_still_locked}")
        tooltip("Kukkiri Gate · " + " | ".join(parts), period=4500)
    elif rep.vocab_unlocked_now or rep.twin_pickers_activated:
        msg = [f"[{rep.vision_rank}]"]
        if rep.vocab_unlocked_now:
            msg.append(f"Unlocked {rep.vocab_unlocked_now} vocab cards")
        if rep.twin_pickers_activated:
            msg.append(f"Activated {rep.twin_pickers_activated} Twin Picker cards")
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


def _on_auto_hook(*_args, **_kwargs) -> None:
    cfg = _get_cfg()
    if cfg.get("auto_sync_on_review_end", True):
        run_sync(silent=True)


def _setup_menu() -> None:
    menu = QMenu("Kukkiri Gate", mw)
    act_sync = QAction("Sync Kanji Unlocks Now", mw)
    act_sync.triggered.connect(lambda: run_sync(silent=False))
    menu.addAction(act_sync)

    act_toggle = QAction("Toggle Vocab Auto-Lock (On/Off)", mw)
    act_toggle.triggered.connect(toggle_gate_mode)
    menu.addAction(act_toggle)

    mw.form.menuTools.addMenu(menu)


gui_hooks.main_window_did_init.append(_setup_menu)
gui_hooks.profile_did_open.append(_on_auto_hook)
gui_hooks.sync_did_finish.append(_on_auto_hook)
gui_hooks.reviewer_will_end.append(_on_auto_hook)
