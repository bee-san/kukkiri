"""Anki Desktop entry point for Kukkiri Gate (Kanji->Vocab Gate, Real Game Font Shuffler, Onboarding & PersonalNotes)."""

from __future__ import annotations

import html
import json
import re
import shutil
import time
from datetime import date
from pathlib import Path

from aqt import gui_hooks, mw
from aqt.operations import QueryOp
from anki import hooks as anki_hooks
from aqt.qt import (
    QAction,
    QEvent,
    QInputDialog,
    QKeyEvent,
    QMenu,
    QObject,
    Qt,
    QTimer,
    qconnect,
)
from aqt.utils import showInfo, tooltip

from .gate_engine import (
    CURATED_GAME_FONTS,
    CURATED_SYSTEM_FONTS,
    compute_finish,
    compute_level_pace,
    mark_levels_known,
    merge_config,
    save_personal_note,
    sync_gate,
    sync_personal_notes_backup,
    unlock_all_vocab,
    update_personal_note_backup_entry,
)

ADDON_DIR = Path(__file__).resolve().parent
USER_FILES_DIR = ADDON_DIR / "user_files"
FONTS_DIR = USER_FILES_DIR / "fonts"
NOTES_BACKUP_PATH = USER_FILES_DIR / "personal_notes_backup.json"


_CFG_CACHE: dict | None = None
_FONT_BUNDLE_CACHE: tuple[str, str, str] | None = None  # (css_rules, pool_json, pkg)
_HOISTED_CSS: dict[str, int] = {}  # nt_name -> hash(css_body) hoisted into reviewer <head>
_HOISTED_LIBS: set[str] = set()  # shared JS library blocks already evaluated in reviewer window
_ACTIVE_KUKKIRI_CARD: bool = False
_ACTIVE_TYPED_QUESTION: bool = False
_PNOTE_EDITING: bool = False
_DECK_INFO: str = ""  # the deck's progress for the deck list, as last worked out
_DECK_TABLE_COLUMNS = 9  # of Anki's deck table: the name over five, three counts, the gear
_SHORTCUT_GUARD: QObject | None = None

_STYLE_TAG_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S | re.I)
_LIB_BLOCK_RE = re.compile(
    r"/\*__KWK_LIB_START:([a-z0-9_]+)__\*/.*?/\*__KWK_LIB_END:\1__\*/", re.S
)
_KUKKIRI_HOIST_NTS = ("kukkiri_kanji", "kukkiri_vocab")


def _is_typing_shortcut_override(ev: QKeyEvent) -> bool:
    """Return True when a ShortcutOverride key event is a plain typing key meant for an input box."""
    mods = ev.modifiers()
    if mods & (
        Qt.KeyboardModifier.ControlModifier
        | Qt.KeyboardModifier.AltModifier
        | Qt.KeyboardModifier.MetaModifier
    ):
        return False
    key = ev.key()
    if key in (
        Qt.Key.Key_Escape,
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Tab,
        Qt.Key.Key_Backtab,
    ):
        return False
    if Qt.Key.Key_F1 <= key <= Qt.Key.Key_F35:
        return False
    txt = ev.text()
    if txt and txt.isprintable():
        return True
    return key in (Qt.Key.Key_Space, Qt.Key.Key_Backspace, Qt.Key.Key_Delete)


def _should_guard_typing_shortcut() -> bool:
    """Return True while the live reviewer webview is focused on an active Kukkiri typing box."""
    if not mw or getattr(mw, "state", None) != "review":
        return False
    if not _ACTIVE_KUKKIRI_CARD:
        return False
    rev = getattr(mw, "reviewer", None)
    web = getattr(mw, "web", None)
    if not rev or not web:
        return False
    rev_state = getattr(rev, "state", None)
    if rev_state == "question":
        if not _ACTIVE_TYPED_QUESTION:
            return False
    elif rev_state == "answer":
        if not _PNOTE_EDITING:
            return False
    else:
        return False
    app = getattr(mw, "app", None)
    fw = app.focusWidget() if app else None
    if fw is None:
        return False
    fp = web.focusProxy()
    return fw is web or (fp is not None and fw is fp)


class _KukkiriTypingShortcutGuard(QObject):
    """Prevent Qt6 QWebEngineView WA_InputMethodEnabled IPC lag from leaking typing keys to Anki QShortcuts."""

    def eventFilter(self, obj, ev) -> bool:
        if ev is None or ev.type() != QEvent.Type.ShortcutOverride:
            return False
        if not isinstance(ev, QKeyEvent):
            return False
        if not _should_guard_typing_shortcut():
            return False
        if _is_typing_shortcut_override(ev):
            ev.accept()
            return True
        return False


def _ensure_shortcut_guard() -> None:
    """Ensure the typing ShortcutOverride guard is attached to mw.web and its current focusProxy."""
    global _SHORTCUT_GUARD
    web = getattr(mw, "web", None) if mw else None
    if web is None:
        return
    if _SHORTCUT_GUARD is None:
        # Parentless on purpose: kept alive by this module global.
        _SHORTCUT_GUARD = _KukkiriTypingShortcutGuard()
    web.removeEventFilter(_SHORTCUT_GUARD)
    web.installEventFilter(_SHORTCUT_GUARD)
    fp = web.focusProxy()
    if fp is not None:
        fp.removeEventFilter(_SHORTCUT_GUARD)
        fp.installEventFilter(_SHORTCUT_GUARD)


def _clear_typing_state() -> None:
    global _ACTIVE_KUKKIRI_CARD, _ACTIVE_TYPED_QUESTION, _PNOTE_EDITING
    _ACTIVE_KUKKIRI_CARD = False
    _ACTIVE_TYPED_QUESTION = False
    _PNOTE_EDITING = False


def _reset_hoist_cache() -> None:
    _HOISTED_CSS.clear()
    _HOISTED_LIBS.clear()


def _invalidate_caches() -> None:
    global _CFG_CACHE, _FONT_BUNDLE_CACHE
    _CFG_CACHE = None
    _FONT_BUNDLE_CACHE = None
    _reset_hoist_cache()


def _get_cfg() -> dict:
    global _CFG_CACHE
    if _CFG_CACHE is None:
        _CFG_CACHE = merge_config(mw.addonManager.getConfig(__name__))
    return _CFG_CACHE


def _save_cfg(cfg: dict) -> None:
    global _CFG_CACHE
    mw.addonManager.writeConfig(__name__, cfg)
    _CFG_CACHE = merge_config(cfg)


def _addon_pkg_name() -> str:
    try:
        return mw.addonManager.addonFromModule(__name__)
    except Exception:
        return ADDON_DIR.name


def _available_game_fonts() -> list[dict[str, str]]:
    """Return available curated game/VN fonts, preferring compact .woff2 over legacy .otf."""
    if not FONTS_DIR.is_dir():
        return []
    out: list[dict[str, str]] = []
    for f in CURATED_GAME_FONTS:
        woff2 = f.get("file", "")
        otf = f.get("legacy_file", "")
        if woff2 and (FONTS_DIR / woff2).is_file():
            entry = dict(f)
            entry["_active_file"] = woff2
            entry["_format"] = "woff2"
            entry["_ext"] = ".woff2"
            out.append(entry)
        elif otf and (FONTS_DIR / otf).is_file():
            entry = dict(f)
            entry["_active_file"] = otf
            entry["_format"] = "opentype"
            entry["_ext"] = ".otf"
            out.append(entry)
    return out


def _get_font_bundle() -> tuple[str, str]:
    """Build and cache (css_rules, pool_json) so card flips perform zero disk I/O."""
    global _FONT_BUNDLE_CACHE
    pkg = _addon_pkg_name()
    if _FONT_BUNDLE_CACHE is not None and _FONT_BUNDLE_CACHE[2] == pkg:
        return _FONT_BUNDLE_CACHE[0], _FONT_BUNDLE_CACHE[1]

    game_fonts = _available_game_fonts()
    css_rules: list[str] = []
    pool: list[dict[str, str]] = []
    for gf in game_fonts:
        url = f"/_addons/{pkg}/user_files/fonts/{gf['_active_file']}"
        fmt = gf["_format"]
        ext = gf["_ext"]
        gate_fam = f"Gate{gf['family']}"
        css_rules.append(
            f'@font-face{{font-family:"{gate_fam}";'
            f'src:url("{url}") format("{fmt}"),url("_kukkiri_font_{gf["id"]}{ext}") format("{fmt}");'
            f'font-display:swap;}}'
        )
        pool.append(
            {
                "id": gf["id"],
                "label": gf["label"],
                "family": gate_fam,
                "url": url,
                "fallbackUrl": f"_kukkiri_font_{gf['id']}{ext}",
                "format": fmt,
                "stack": f'"{gate_fam}", "{gf["family"]}", {gf["fallback"]}',
            }
        )
    pool.extend(CURATED_SYSTEM_FONTS)
    css_str = "".join(css_rules)
    pool_json = json.dumps(pool, ensure_ascii=False).replace("</", "<\\/")
    _FONT_BUNDLE_CACHE = (css_str, pool_json, pkg)
    return css_str, pool_json


def _on_webview_will_set_content(web_content, context) -> None:
    """Reset per-webview CSS/JS hoist caches whenever the live Reviewer reloads its document."""
    reviewer = getattr(mw, "reviewer", None) if mw else None
    if reviewer is not None and context is reviewer:
        _reset_hoist_cache()
        _ensure_shortcut_guard()


def _disable_hoisted_kukkiri_css_script() -> str:
    ids_js = ",".join(f'"kukkiri-css-{n}"' for n in _KUKKIRI_HOIST_NTS)
    return (
        "<script>(function(){"
        f"var ids=[{ids_js}];"
        "for(var i=0;i<ids.length;i++){var s=document.getElementById(ids[i]);if(s)s.disabled=true;}"
        "})();</script>"
    )


def _hoist_kukkiri_assets(text: str, nt_name: str) -> tuple[str, str]:
    """Hoist static <style> into <head> and strip already-evaluated shared JS libs during live review."""
    head_ops: list[str] = []
    style_id = f"kukkiri-css-{nt_name}"
    other_id = "kukkiri-css-kukkiri_vocab" if nt_name == "kukkiri_kanji" else "kukkiri-css-kukkiri_kanji"

    m = _STYLE_TAG_RE.search(text)
    if m:
        css_body = m.group(1)
        css_sig = hash(css_body)
        text = text[: m.start()] + text[m.end() :]
        if _HOISTED_CSS.get(nt_name) != css_sig:
            _HOISTED_CSS[nt_name] = css_sig
            css_json = json.dumps(css_body, ensure_ascii=False).replace("</", "<\\/")
            head_ops.append(
                f'var o=document.getElementById("{other_id}");if(o)o.disabled=true;'
                f'var s=document.getElementById("{style_id}");'
                f'if(!s){{s=document.createElement("style");s.id="{style_id}";(document.head||document.documentElement).appendChild(s);}}'
                f"s.textContent={css_json};s.disabled=false;"
            )
        else:
            head_ops.append(
                f'var o=document.getElementById("{other_id}");if(o)o.disabled=true;'
                f'var s=document.getElementById("{style_id}");if(s)s.disabled=false;'
            )

    if "/*__KWK_LIB_START:" in text:
        def _strip_if_loaded(match: re.Match) -> str:
            lib_name = match.group(1)
            if lib_name in _HOISTED_LIBS:
                return ""
            _HOISTED_LIBS.add(lib_name)
            return match.group(0)

        text = _LIB_BLOCK_RE.sub(_strip_if_loaded, text)

    return text, "".join(head_ops)


def _inject_kukkiri_fonts(text: str, card, kind: str) -> str:
    """Inject lazy font config, PersonalNotes bridge flag, and Desktop reviewer CSS/JS hoisting."""
    global _ACTIVE_KUKKIRI_CARD, _ACTIVE_TYPED_QUESTION, _PNOTE_EDITING
    try:
        nt = card.note_type()
        nt_name = nt["name"] if nt else ""
    except Exception:
        return text
    is_live_review = kind in ("reviewQuestion", "reviewAnswer")
    if nt_name not in _KUKKIRI_HOIST_NTS:
        if is_live_review:
            _clear_typing_state()
            if _HOISTED_CSS:
                return _disable_hoisted_kukkiri_css_script() + text
        return text

    if is_live_review:
        _PNOTE_EDITING = False
        _ACTIVE_KUKKIRI_CARD = True
        rev = getattr(mw, "reviewer", None) if mw else None
        _ACTIVE_TYPED_QUESTION = kind == "reviewQuestion" and bool(getattr(rev, "typeCorrect", None))
        _ensure_shortcut_guard()

    cfg = _get_cfg()
    css_str, pool_json = _get_font_bundle()

    enabled_js = "true" if cfg.get("font_randomization_enabled", True) else "false"
    can_edit_js = "true" if kind == "reviewAnswer" else "false"

    # Modern templates lazily inject only the picked @font-face via ensureFontFace();
    # keep legacy eager <style id="kukkiri-gate-fonts"> only for older templates without it.
    has_lazy_font_loader = ("ensureFontFace" in text) or ("font" in _HOISTED_LIBS)
    head_css_js = ""
    if css_str and not has_lazy_font_loader:
        css_json = json.dumps(css_str, ensure_ascii=False).replace("</", "<\\/")
        head_css_js = (
            'if(!document.getElementById("kukkiri-gate-fonts")){'
            'var s=document.createElement("style");s.id="kukkiri-gate-fonts";'
            f"s.textContent={css_json};(document.head||document.documentElement).appendChild(s);"
            "}"
        )

    hoist_js = ""
    if is_live_review:
        text, hoist_js = _hoist_kukkiri_assets(text, nt_name)

    script_tag = (
        f"<script>(function(){{"
        f"{head_css_js}{hoist_js}"
        f"window.__kukkiriGateActive={can_edit_js};"
        f"window.__kukkiriAddonFonts={pool_json};"
        f"window.__kukkiriFontRandDefault={enabled_js};"
        f"}})();</script>"
    )
    return script_tag + text


def _on_js_message(handled: tuple[bool, object], message: str, context) -> tuple[bool, object]:
    """Handle inline PersonalNotes saves & typing-guard focus state from the live reviewer webview."""
    global _PNOTE_EDITING
    if not isinstance(message, str):
        return handled
    if message in ("kukkiri_pnote_focus:1", "kukkiri_pnote_focus:0"):
        if context is getattr(mw, "reviewer", None):
            _PNOTE_EDITING = message.endswith(":1") and _ACTIVE_KUKKIRI_CARD
            if _PNOTE_EDITING:
                _ensure_shortcut_guard()
        return (True, None)
    if not message.startswith("kukkiri_save_pnote:"):
        return handled
    if context is not mw.reviewer or not mw.col or not mw.reviewer or not mw.reviewer.card:
        return (True, None)
    try:
        payload = json.loads(message[len("kukkiri_save_pnote:") :])
        text = str(payload.get("text", ""))
        note = mw.reviewer.card.note()
        if "PersonalNotes" in note:
            stored = save_personal_note(mw.col, note, text, NOTES_BACKUP_PATH)
            tooltip("Personal note saved ✓" if stored else "Personal note cleared", period=1800)
    except Exception:
        pass
    return (True, None)


def _half_guru_summary(waiting_reading: int, waiting_meaning: int, verbose: bool = False) -> str:
    """Format a concise diagnostic when kanji have one Guru side while waiting on their sibling."""
    chunks: list[str] = []
    if waiting_reading > 0:
        chunks.append(f"{waiting_reading} kanji waiting on Reading")
    if waiting_meaning > 0:
        chunks.append(f"{waiting_meaning} kanji waiting on Meaning")
    if not chunks:
        return ""
    base = ", ".join(chunks)
    if verbose:
        return (
            f"Waiting on sibling card: {base} "
            "(turn 'Bury new siblings' OFF in Deck Options to study both in one session, "
            "or finish tomorrow's sibling cards)."
        )
    if waiting_reading > 0:
        return f"{base} (check 'Bury new siblings: OFF' or finish Reading cards)"
    return base


def _safe_deferred_reset() -> None:
    if mw and mw.col and getattr(mw, "state", None) in ("deckBrowser", "overview"):
        mw.reset()


def run_sync(silent: bool = False, sync_pnotes: bool = True, defer_reset: bool = False) -> None:
    if not mw.col:
        return
    cfg = _get_cfg()

    restored_notes = 0
    if sync_pnotes and cfg.get("protect_personal_notes", True):
        _, restored_notes = sync_personal_notes_backup(mw.col, NOTES_BACKUP_PATH, cfg)

    rep = sync_gate(mw.col, cfg)
    if (
        rep.vocab_unlocked_now
        or rep.vocab_locked_now
        or rep.twin_pickers_activated
        or rep.twin_pickers_retired
        or restored_notes
    ):
        if defer_reset:
            QTimer.singleShot(0, _safe_deferred_reset)
        else:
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
            parts.append(f"Activated {rep.twin_pickers_activated} Twin Pickers")
        if rep.twin_pickers_retired:
            parts.append(f"Retired {rep.twin_pickers_retired} mature Twin Pickers")
        if restored_notes:
            parts.append(f"Restored {restored_notes} PersonalNotes")
        if rep.half_guru_count:
            parts.append(_half_guru_summary(rep.waiting_on_reading, rep.waiting_on_meaning, verbose=False))
        parts.append(f"Locked remaining: {rep.vocab_still_locked}")
        tooltip("Kukkiri Gate · " + " | ".join(parts), period=6000 if rep.half_guru_count else 4500)
    elif rep.vocab_unlocked_now or rep.twin_pickers_activated or rep.twin_pickers_retired or restored_notes:
        msg = [f"[{rep.vision_rank}]"]
        if rep.vocab_unlocked_now:
            msg.append(f"Unlocked {rep.vocab_unlocked_now} vocab cards")
        if rep.twin_pickers_activated:
            msg.append(f"Activated {rep.twin_pickers_activated} Twin Pickers")
        if rep.twin_pickers_retired:
            msg.append(f"Retired {rep.twin_pickers_retired} Twin Pickers")
        if restored_notes:
            msg.append(f"Restored {restored_notes} PersonalNotes")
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
        extra = ""
        if rep.half_guru_count:
            extra = "\n" + _half_guru_summary(rep.waiting_on_reading, rep.waiting_on_meaning, verbose=True)
        showInfo(
            f"Kukkiri Gate Auto-Lock is now ON (Guru threshold: {cfg['guru_interval_days']} days).\n\n"
            f"Guru kanji: {rep.guru_kanji_count}/{rep.total_kanji_count}\n"
            f"Locked new vocab waiting on kanji: {rep.vocab_still_locked}\n"
            f"Unlocked right now: {rep.vocab_unlocked_now}{extra}"
        )


def toggle_font_randomization() -> None:
    cfg = _get_cfg()
    nxt = not bool(cfg.get("font_randomization_enabled", True))
    cfg["font_randomization_enabled"] = nxt
    _save_cfg(cfg)
    game_cnt = len(_available_game_fonts())
    total_cnt = game_cnt + len(CURATED_SYSTEM_FONTS)
    state = "ON" if nxt else "OFF"
    try:
        if mw.reviewer and mw.reviewer.web:
            mw.reviewer.web.eval(
                f'try{{localStorage.setItem("kukkiri_font_rand_v1","{"1" if nxt else "0"}");}}catch(e){{}}'
            )
    except Exception:
        pass
    showInfo(
        f"Kukkiri Font Randomization is now {state}.\n\n"
        f"Active font pool: {total_cnt} Japanese fonts ({game_cnt} real game/VN fonts + {len(CURATED_SYSTEM_FONTS)} system fonts).\n"
        "You can also toggle it per-session via the Aa button on Kanji cards or the gear menu on Vocab cards."
    )


def prompt_mark_levels_known() -> None:
    if not mw.col:
        return
    lv, ok = QInputDialog.getInt(
        mw,
        "Kukkiri Gate — Mark Levels 1–N Known",
        "Skip ahead by marking Levels 1 through N as already known.\n"
        "All Kanji, Vocab & Milestone cards in Levels 1..N will be suspended (tagged kukkiri::known_skip)\n"
        "and dependent vocab in Level N+1 will unlock automatically.\n\n"
        "Enter max level to mark known (1–60):",
        5,
        1,
        60,
        1,
    )
    if not ok:
        return
    cfg = _get_cfg()
    res = mark_levels_known(mw.col, lv, cfg)
    mw.reset()
    showInfo(
        f"Marked Levels 1–{res['max_level']} as known (tagged kukkiri::known_skip).\n\n"
        f"Kanji suspended: {res['kanji_skipped']}\n"
        f"Vocab suspended: {res['vocab_skipped']}\n"
        f"Milestones suspended: {res['milestones_skipped']}\n"
        f"Next-level vocab unlocked now: {res['vocab_unlocked_now']}\n"
        f"Total Guru / Known kanji: {res['guru_kanji_count']}"
    )


def sync_fonts_to_mobile_media() -> None:
    _invalidate_caches()
    if not mw.col:
        return
    game_fonts = _available_game_fonts()
    if not game_fonts:
        showInfo(
            f"No local game/VN font files found in:\n{FONTS_DIR}\n\n"
            "System Japanese fonts (UD Digi Kyokasho, Gothic, Mincho) still work automatically."
        )
        return
    media_dir = Path(mw.col.media.dir())
    copied = 0
    for gf in game_fonts:
        src = FONTS_DIR / gf["_active_file"]
        dst = media_dir / f"_kukkiri_font_{gf['id']}{gf['_ext']}"
        if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
            copied += 1
        # If compact .woff2 is synced, clean up any older huge .otf duplicate from collection.media
        if gf["_ext"] == ".woff2":
            old_otf = media_dir / f"_kukkiri_font_{gf['id']}.otf"
            if old_otf.is_file():
                try:
                    old_otf.unlink()
                except OSError:
                    pass
    showInfo(
        f"Synced {len(game_fonts)} real game/VN fonts ({copied} newly copied) to collection.media as `_kukkiri_font_*{game_fonts[0]['_ext']}`.\n\n"
        "Run an AnkiWeb sync to bring the same game/VN fonts onto AnkiMobile & AnkiDroid!\n"
        "(The leading underscore keeps Anki's Check Media from ever flagging them as unused.)"
    )


def run_personal_notes_sync() -> None:
    if not mw.col:
        return
    saved, restored = sync_personal_notes_backup(mw.col, NOTES_BACKUP_PATH, _get_cfg())
    if restored:
        mw.reset()
    showInfo(
        f"PersonalNotes backup complete.\n\n"
        f"Saved notes in backup: {saved}\n"
        f"Restored to collection now: {restored}\n\n"
        f"Backup file: {NOTES_BACKUP_PATH}"
    )


def _on_auto_hook(*_args, **_kwargs) -> None:
    _invalidate_caches()
    cfg = _get_cfg()
    if cfg.get("auto_sync_on_review_end", True):
        run_sync(silent=True, sync_pnotes=True)


def _on_reviewer_did_show_question(*_args, **_kwargs) -> None:
    if _ACTIVE_KUKKIRI_CARD:
        _ensure_shortcut_guard()


_PICKER_KEYS = "123456"  # the Twin Picker shows the kanji and up to 5 twins


def _on_twin_picker_question() -> bool:
    rev = getattr(mw, "reviewer", None)
    card = getattr(rev, "card", None)
    if not card or getattr(rev, "state", None) != "question":
        return False
    # Anki's RWKV build takes no input until the card is on screen: a key pressed before then is not a pick
    if not getattr(rev, "_question_rendered", True):
        return False
    try:
        return card.note_type()["name"] == "kukkiri_kanji" and card.template()["name"] == "Twin Picker"
    except Exception:
        return False


def _on_state_shortcuts_will_change(state: str, shortcuts: list) -> None:
    """On a Twin Picker front, number keys pick a kanji; anywhere else they do what Anki does."""
    if state != "review":
        return

    def picker_key(n: int, original):
        def run() -> None:
            if _on_twin_picker_question():
                mw.reviewer.web.eval(f"window.__kwkPickNumber && window.__kwkPickNumber({n})")
            elif original:
                original()

        return run

    taken = {}
    for i, (key, fn) in enumerate(shortcuts):
        if isinstance(key, str) and key in _PICKER_KEYS:
            taken[key] = i
            shortcuts[i] = (key, picker_key(int(key), fn))
    for key in _PICKER_KEYS:
        if key not in taken:
            shortcuts.append((key, picker_key(int(key), None)))


def _on_reviewer_will_end(*_args, **_kwargs) -> None:
    _clear_typing_state()
    _reset_hoist_cache()
    cfg = _get_cfg()
    if cfg.get("auto_sync_on_review_end", True):
        # PersonalNotes edits are already saved in real time via anki.hooks.note_will_flush / pycmd;
        # defer mw.reset() so we never trigger a reset mid-state-transition inside _reviewCleanup.
        run_sync(silent=True, sync_pnotes=False, defer_reset=True)


def _on_note_will_flush(note) -> None:
    """Keep personal_notes_backup.json fresh whenever the user edits OR intentionally clears PersonalNotes."""
    try:
        if not getattr(note, "guid", None) or "PersonalNotes" not in note:
            return
        val = note["PersonalNotes"]
        if not val.strip() and not NOTES_BACKUP_PATH.is_file():
            return
        update_personal_note_backup_entry(note.guid, val, NOTES_BACKUP_PATH)
    except Exception:
        pass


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
        f"Guru / Known kanji: {info['total_guru']} / {info['total_kanji']}",
        f"Levels cleared (all kanji started): {info['last_completed_level']} / 60",
    ]
    if info.get("half_guru_count"):
        lines.append(_half_guru_summary(info["waiting_on_reading"], info["waiting_on_meaning"], verbose=True))
    if info["first_review_ms"] and info["last_completed_level"] > 0:
        now_ms = int(time.time() * 1000)
        elapsed_days = max(0.1, (now_ms - info["first_review_ms"]) / 86_400_000)
        avg_days = elapsed_days / info["last_completed_level"]
        lines.append(f"Average pace: {avg_days:.1f} days / level")
    lines.append(_finish_line(compute_finish(mw.col, cfg)))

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


def _finish_line(finish: dict) -> str:
    """What is left of the deck and when it runs out, for the pace dialog."""
    left, days = finish["cards_left"], finish["days_left"]
    if left == 0:
        return "No new cards left"
    cards = f"{left:,} new {'card' if left == 1 else 'cards'} left"
    if days is None:
        return cards
    day = date.fromtimestamp(finish["finish_on"])
    return f"{cards} · finish on {day.day} {day:%B %Y}, {days:,} {'day' if days == 1 else 'days'} away"


# The deck's progress, as a row at the foot of the deck table, so it sits in the table's own
# panel in any theme. Colours are Anki's own variables.
_DECK_INFO_CSS = """
<style>
.kukkiri-info td { padding: 14px 6px 4px; text-align: start; }
/* Anki lights up the row under the pointer, as it does a deck. */
tr.kukkiri-info.kukkiri-info:hover td { background: none; }
.kukkiri-info .kk-top { display: flex; justify-content: space-between; align-items: baseline;
  padding-top: 14px; border-top: 1px solid var(--border); }
.kukkiri-info .kk-name { font-weight: bold; }
.kukkiri-info .kk-bar { height: 6px; margin: 8px 0 14px; border-radius: 3px; overflow: hidden;
  background: var(--border); }
.kukkiri-info .kk-bar div { height: 100%; min-width: 3px; border-radius: 3px; background: var(--state-review); }
.kukkiri-info .kk-stats { display: flex; gap: 20px; }
.kukkiri-info .kk-stats div { flex: 1 1 0; }
.kukkiri-info .kk-stats b { display: block; font-size: 1.35em; font-weight: 600; white-space: nowrap; }
.kukkiri-info .kk-small { font-size: .85em; }
@media (forced-colors: active) {
  .kukkiri-info .kk-bar { border: 1px solid CanvasText; background: Canvas; }
  .kukkiri-info .kk-bar div { background: Highlight; }
}
</style>
"""


def _deck_info(col, cfg: dict) -> str:
    """The deck's progress for the deck list: cards started, kanji known, the level being
    learned, new cards left and the finish date."""
    info = compute_level_pace(col, cfg)
    if not info["total_kanji"]:
        return ""
    finish = compute_finish(col, cfg)
    started, left, days = finish["cards_started"], finish["cards_left"], finish["days_left"]
    percent = f"{100 * started / (started + left):.1f}"  # the bar is as wide as the line above it says
    # The level being learned: the furthest one with a kanji started, or the first
    level = next((lv for lv in reversed(info["levels"]) if lv["started"]), info["levels"][0])
    stats = [
        (f"{info['total_guru']:,}", f"of {info['total_kanji']:,} kanji known"),
        (f"Level {level['level']}", f"{level['guru']} of {level['total']} kanji known"),
        (f"{left:,}", f"new {'card' if left == 1 else 'cards'} left"),
    ]
    if left and days is not None:
        day = date.fromtimestamp(finish["finish_on"])
        stats.append((f"{day.day} {day:%B %Y}", f"finish, {days:,} {'day' if days == 1 else 'days'} away"))
    cells = "".join(f'<div><b>{value}</b><span class="kk-small">{label}</span></div>' for value, label in stats)
    return (
        f'<tr class="kukkiri-info"><td colspan="{_DECK_TABLE_COLUMNS}">{_DECK_INFO_CSS}'
        f'<div class="kk-top"><span class="kk-name">{html.escape(cfg["deck_name"])}</span>'
        f'<span class="kk-small">{percent}% of cards started</span></div>'
        f'<div class="kk-bar" aria-hidden="true"><div style="width: {percent}%"></div></div>'
        f'<div class="kk-stats">{cells}</div></td></tr>'
    )


def _on_state_did_change(new_state: str, _old_state: str) -> None:
    """Work the deck's progress out in the background, since they read the whole review history."""
    if new_state != "deckBrowser" or not mw.col:
        return
    cfg = _get_cfg()

    def done(text: str) -> None:
        global _DECK_INFO
        if text != _DECK_INFO:
            _DECK_INFO = text
            if mw.state == "deckBrowser":
                mw.deckBrowser.refresh()

    QueryOp(parent=mw, op=lambda col: _deck_info(col, cfg), success=done).run_in_background()


def _on_deck_browser_will_render_content(deck_browser, content) -> None:
    content.tree += _DECK_INFO  # the last rows of the deck table


def _register_web_exports() -> None:
    if mw and getattr(mw, "addonManager", None):
        mw.addonManager.setWebExports(__name__, r"user_files/fonts/.*\.(otf|ttf|woff2)")


def _setup_menu() -> None:
    _register_web_exports()
    _ensure_shortcut_guard()
    menu = QMenu("Kukkiri Gate", mw)

    act_sync = QAction("Sync Kanji Unlocks Now", mw)
    qconnect(act_sync.triggered, lambda: run_sync(silent=False))
    menu.addAction(act_sync)

    act_pace = QAction("View Level Pace & ETA", mw)
    qconnect(act_pace.triggered, show_level_pace)
    menu.addAction(act_pace)

    act_toggle = QAction("Toggle Vocab Auto-Lock (On/Off)", mw)
    qconnect(act_toggle.triggered, toggle_gate_mode)
    menu.addAction(act_toggle)

    menu.addSeparator()

    act_fonts = QAction("Toggle Font Randomization (On/Off)", mw)
    qconnect(act_fonts.triggered, toggle_font_randomization)
    menu.addAction(act_fonts)

    act_mobile_fonts = QAction("Sync Game Fonts to Mobile (collection.media)", mw)
    qconnect(act_mobile_fonts.triggered, sync_fonts_to_mobile_media)
    menu.addAction(act_mobile_fonts)

    menu.addSeparator()

    act_skip = QAction("Mark Levels 1–N Known…", mw)
    qconnect(act_skip.triggered, prompt_mark_levels_known)
    menu.addAction(act_skip)

    act_pnotes = QAction("Backup / Restore Personal Notes Now", mw)
    qconnect(act_pnotes.triggered, run_personal_notes_sync)
    menu.addAction(act_pnotes)

    mw.form.menuTools.addMenu(menu)


_register_web_exports()
gui_hooks.main_window_did_init.append(_setup_menu)
gui_hooks.webview_will_set_content.append(_on_webview_will_set_content)
gui_hooks.card_will_show.append(_inject_kukkiri_fonts)
gui_hooks.webview_did_receive_js_message.append(_on_js_message)
gui_hooks.reviewer_did_show_question.append(_on_reviewer_did_show_question)
gui_hooks.profile_did_open.append(_on_auto_hook)
gui_hooks.sync_did_finish.append(_on_auto_hook)
gui_hooks.reviewer_will_end.append(_on_reviewer_will_end)
gui_hooks.state_shortcuts_will_change.append(_on_state_shortcuts_will_change)
gui_hooks.state_did_change.append(_on_state_did_change)
gui_hooks.deck_browser_will_render_content.append(_on_deck_browser_will_render_content)
anki_hooks.note_will_flush.append(_on_note_will_flush)
