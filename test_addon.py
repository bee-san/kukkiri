"""End-to-end integration tests for the Kukkiri Gate Anki Desktop add-on.

Runs against the REAL installed Anki runtime (`aqt`, `aqt.addons.AddonManager`,
`aqt.gui_hooks`, `aqt.mediasrv`, `anki.hooks`, `anki.collection.Collection`, and PyQt6)
so hook names, import order, Qt6 signals, web exports, pycmd bridges, and every menu
action are verified exactly as Anki Desktop executes them.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from aqt.qt import QAction, QApplication, QMainWindow, QMenu, QMenuBar

import aqt
import aqt.addons as aqt_addons
import aqt.mediasrv as mediasrv
from aqt import gui_hooks
from aqt.addons import AddonManager
from anki import hooks as anki_hooks
from anki.collection import Collection

from build_apkg import create_kanji_notetype, create_vocab_notetype, create_intro_notetype, package_addon

REPO_ROOT = Path(__file__).resolve().parent
ADDON_SRC = REPO_ROOT / "addon" / "kukkiri_gate"

_QAPP: QApplication | None = None


def _ensure_qapp() -> QApplication:
    global _QAPP
    app = QApplication.instance()
    if app is None:
        _QAPP = QApplication([])
        app = _QAPP
    return app


class _DummyProfileManager:
    def __init__(self, base: Path) -> None:
        self._base = base
        self._addons = base / "addons21"
        self._addons.mkdir(parents=True, exist_ok=True)
        self.meta: dict = {}

    def addonFolder(self) -> str:
        return str(self._addons)


class _DummyWebView:
    def __init__(self) -> None:
        self.evals: list[str] = []

    def eval(self, js: str) -> None:
        self.evals.append(js)


class _DummyReviewer:
    def __init__(self) -> None:
        self.card = None
        self.web = _DummyWebView()


class _DummyMainWindow(QMainWindow):
    def __init__(self, base: Path, col: Collection) -> None:
        super().__init__()
        self.pm = _DummyProfileManager(base)
        self.col = col
        self.state = "deckBrowser"
        self.reset_calls = 0
        self.reviewer = _DummyReviewer()
        mb = QMenuBar(self)
        self.setMenuBar(mb)
        tools_menu = QMenu("&Tools", self)
        mb.addMenu(tools_menu)
        act_addons = QAction("Add-ons", self)
        self.form = SimpleNamespace(menuTools=tools_menu, actionAdd_ons=act_addons)
        self.addonManager = AddonManager(self)

    def reset(self, unused_arg: bool = False) -> None:
        self.reset_calls += 1


def _seed_kukkiri_collection(db_path: Path) -> Collection:
    col = Collection(str(db_path))
    did = col.decks.id("Kukkiri")

    m_kanji = create_kanji_notetype(col)
    m_vocab = create_vocab_notetype(col)
    m_intro = create_intro_notetype(col)

    # 2 Level 1 kanji: 日 (no twins), 晴 (has twins)
    n_k1 = col.new_note(m_kanji)
    n_k1["Kanji"] = "日"
    n_k1["Keyword"] = "day"
    n_k1["PrimaryReading"] = "にち"
    n_k1["AcceptedMeanings"] = "day/sun"
    n_k1["AcceptedReadings"] = "にち/ひ/か"
    n_k1["Level"] = "1"
    n_k1.tags = ["kukkiri::kanji", "kukkiri::level::01"]
    col.add_note(n_k1, did)

    n_k2 = col.new_note(m_kanji)
    n_k2["Kanji"] = "晴"
    n_k2["Keyword"] = "clear up"
    n_k2["PrimaryReading"] = "は"
    n_k2["AcceptedMeanings"] = "clear up"
    n_k2["AcceptedReadings"] = "は/せい/ばれ"
    n_k2["HasTwins"] = "1"
    n_k2["Level"] = "2"
    n_k2.tags = ["kukkiri::kanji", "kukkiri::level::02"]
    col.add_note(n_k2, did)

    # 2 vocab notes: 日々 (depends on 日), 晴れ (depends on 晴)
    n_v1 = col.new_note(m_vocab)
    n_v1["Expression"] = "日々"
    n_v1["ExpressionReading"] = "ひび"
    n_v1["MainDefinition"] = "every day"
    n_v1["Level"] = "1"
    n_v1.tags = ["kukkiri::vocab", "kukkiri::level::01"]
    col.add_note(n_v1, did)

    n_v2 = col.new_note(m_vocab)
    n_v2["Expression"] = "晴れ"
    n_v2["ExpressionReading"] = "はれ"
    n_v2["MainDefinition"] = "clear weather"
    n_v2["Level"] = "2"
    n_v2.tags = ["kukkiri::vocab", "kukkiri::level::02"]
    col.add_note(n_v2, did)

    # 1 intro note
    n_i = col.new_note(m_intro)
    n_i["Step"] = "1 / 4"
    n_i["Title"] = "Welcome"
    n_i["FrontHtml"] = "Hello"
    n_i["BackHtml"] = "World"
    n_i.tags = ["kukkiri::intro"]
    col.add_note(n_i, did)

    # 1 non-Kukkiri Basic card in Default deck
    basic = col.models.by_name("Basic")
    n_b = col.new_note(basic)
    n_b["Front"] = "hello"
    n_b["Back"] = "world"
    col.add_note(n_b, col.decks.id("Default"))

    return col


class TestKukkiriGateAddonRealAnki(unittest.TestCase):
    def setUp(self) -> None:
        self.app = _ensure_qapp()
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.col = _seed_kukkiri_collection(self.base / "collection.anki2")
        self.addCleanup(self._cleanup_resources)
        self.mw = _DummyMainWindow(self.base, self.col)
        self._orig_sys_path = list(sys.path)

        # Copy the real add-on source into addons21/kukkiri_gate/ + stub all 5 .woff2 fonts
        self.installed_dir = Path(self.mw.pm.addonFolder()) / "kukkiri_gate"
        shutil.copytree(ADDON_SRC, self.installed_dir, ignore=shutil.ignore_patterns("__pycache__", "user_files"))
        fonts_dir = self.installed_dir / "user_files" / "fonts"
        fonts_dir.mkdir(parents=True, exist_ok=True)
        for fname in (
            "kukkiri_tsukumin.woff2",
            "kukkiri_matisse.woff2",
            "kukkiri_rodin.woff2",
            "kukkiri_tsukurd.woff2",
            "kukkiri_anito.woff2",
        ):
            (fonts_dir / fname).write_bytes(b"wOF2" + fname.encode("ascii"))

        # Snapshot hooks before loading add-on so tearDown restores clean state
        self._hook_objs = [
            gui_hooks.main_window_did_init,
            gui_hooks.webview_will_set_content,
            gui_hooks.card_will_show,
            gui_hooks.webview_did_receive_js_message,
            gui_hooks.profile_did_open,
            gui_hooks.sync_did_finish,
            gui_hooks.reviewer_will_end,
            gui_hooks.state_shortcuts_will_change,
            gui_hooks.reviewer_did_show_question,
            gui_hooks.state_did_change,
            gui_hooks.deck_browser_will_render_content,
            anki_hooks.note_will_flush,
        ]
        self._saved_hooks = [list(h._hooks) for h in self._hook_objs]
        self._orig_mw = aqt.mw
        self._orig_web_exports = dict(AddonManager._webExports)
        aqt.mw = self.mw

        # Make sure fresh import happens through AddonManager.loadAddons()
        for mod_name in list(sys.modules):
            if mod_name == "kukkiri_gate" or mod_name.startswith("kukkiri_gate."):
                del sys.modules[mod_name]

    def _cleanup_resources(self) -> None:
        if hasattr(self, "_hook_objs") and hasattr(self, "_saved_hooks"):
            for h, prev in zip(self._hook_objs, self._saved_hooks):
                h._hooks[:] = prev
        if hasattr(self, "_orig_web_exports"):
            AddonManager._webExports.clear()
            AddonManager._webExports.update(self._orig_web_exports)
        if hasattr(self, "_orig_mw"):
            aqt.mw = self._orig_mw
        if hasattr(self, "_orig_sys_path"):
            sys.path[:] = self._orig_sys_path
        for mod_name in list(sys.modules):
            if mod_name == "kukkiri_gate" or mod_name.startswith("kukkiri_gate."):
                del sys.modules[mod_name]
        try:
            self.col.close()
        finally:
            self._tmp.cleanup()

    def test_full_addon_load_hooks_web_exports_pycmd_and_all_menu_actions(self) -> None:
        # 1. Load via Anki's REAL AddonManager.loadAddons()!
        load_failures: list[str] = []
        with patch.object(
            aqt_addons,
            "showText",
            side_effect=lambda txt, **kw: load_failures.append(str(txt)),
        ):
            self.mw.addonManager.loadAddons()
        self.assertEqual(load_failures, [], f"AddonManager.loadAddons() failed:\n{load_failures}")
        self.assertIn("kukkiri_gate", sys.modules)
        mod = sys.modules["kukkiri_gate"]

        # 2. Verify web exports work through Anki's REAL mediasrv._extract_addon_request!
        req = mediasrv._extract_addon_request(
            "_addons/kukkiri_gate/user_files/fonts/kukkiri_tsukumin.woff2"
        )
        self.assertIsInstance(req, mediasrv.LocalFileRequest)
        self.assertEqual(req.path, "kukkiri_gate/user_files/fonts/kukkiri_tsukumin.woff2")
        bad_req = mediasrv._extract_addon_request("_addons/kukkiri_gate/config.json")
        self.assertIsInstance(bad_req, mediasrv.NotFound)

        # 3. Fire main_window_did_init -> verify Tools -> Kukkiri Gate menu & all 7 actions
        gui_hooks.main_window_did_init()
        submenus = [
            act.menu()
            for act in self.mw.form.menuTools.actions()
            if act.menu() and act.menu().title() == "Kukkiri Gate"
        ]
        self.assertEqual(len(submenus), 1)
        menu = submenus[0]
        actions = {a.text(): a for a in menu.actions() if not a.isSeparator()}
        self.assertEqual(
            set(actions.keys()),
            {
                "Sync Kanji Unlocks Now",
                "View Level Pace & ETA",
                "Toggle Vocab Auto-Lock (On/Off)",
                "Toggle Font Randomization (On/Off)",
                "Sync Game Fonts to Mobile (collection.media)",
                "Mark Levels 1–N Known…",
                "Backup / Restore Personal Notes Now",
            },
        )

        # 4. Fire profile_did_open -> locks both new vocab cards waiting on kanji
        tooltips: list[str] = []
        infos: list[str] = []
        with (
            patch.object(mod, "tooltip", side_effect=lambda msg, **kw: tooltips.append(msg)),
            patch.object(mod, "showInfo", side_effect=lambda msg, **kw: infos.append(msg)),
        ):
            gui_hooks.profile_did_open()
            v1_card = self.col.get_card(self.col.find_cards('tag:kukkiri::vocab "Expression:日々"')[0])
            self.assertEqual(v1_card.queue, -1)
            self.assertIn("kukkiri::locked", v1_card.note().tags)

            # 5. card_will_show hook across reviewQuestion, reviewAnswer, previewAnswer, intro, Basic
            k1_card = self.col.get_card(self.col.find_cards('tag:kukkiri::kanji "Kanji:日"')[0])
            q_html = gui_hooks.card_will_show("<div>Q</div>", k1_card, "reviewQuestion")
            a_html = gui_hooks.card_will_show("<div>A</div>", k1_card, "reviewAnswer")
            p_html = gui_hooks.card_will_show("<div>P</div>", k1_card, "previewAnswer")
            self.assertIn("window.__kukkiriGateActive=false;", q_html)
            self.assertIn("window.__kukkiriGateActive=true;", a_html)
            self.assertIn("window.__kukkiriGateActive=false;", p_html)
            self.assertIn("KukkiriTsukuMin", a_html)
            self.assertIn("/_addons/kukkiri_gate/user_files/fonts/kukkiri_tsukumin.woff2", a_html)
            m_pool = re.search(r"window\.__kukkiriAddonFonts=(\[.*?\]);", a_html)
            self.assertIsNotNone(m_pool)
            pool = json.loads(m_pool.group(1))
            self.assertEqual(len(pool), 7)  # 5 game fonts + 2 system fonts

            # Intro & non-Kukkiri Basic cards remain untouched when no Kukkiri CSS was hoisted yet
            intro_card = self.col.get_card(self.col.find_cards("tag:kukkiri::intro")[0])
            self.assertEqual(gui_hooks.card_will_show("<div>I</div>", intro_card, "reviewAnswer"), "<div>I</div>")
            basic_card = self.col.get_card(self.col.find_cards('deck:"Default"')[0])
            self.assertEqual(gui_hooks.card_will_show("<div>B</div>", basic_card, "reviewAnswer"), "<div>B</div>")

            # 5b. Desktop CSS & shared JS hoisting on real rendered Kukkiri cards + session reset + style isolation
            gui_hooks.webview_will_set_content(SimpleNamespace(), self.mw.reviewer)
            real_q1 = gui_hooks.card_will_show(k1_card.question(), k1_card, "reviewQuestion")
            real_a1 = gui_hooks.card_will_show(k1_card.answer(), k1_card, "reviewAnswer")
            real_q2 = gui_hooks.card_will_show(k1_card.question(), k1_card, "reviewQuestion")
            real_a2 = gui_hooks.card_will_show(k1_card.answer(), k1_card, "reviewAnswer")
            # First Q hoists <style> into <head> and keeps shared libs once; subsequent flips strip <style> & shared libs!
            self.assertNotIn("<style>", real_q1)
            self.assertIn("kukkiri-css-kukkiri_kanji", real_q1)
            self.assertNotIn("kukkiri-gate-fonts", real_q1)  # modern template uses lazy ensureFontFace()
            self.assertNotIn("<style>", real_a2)
            self.assertLess(len(real_q2), 5000, f"Hoisted Kanji Q2 still bloated: {len(real_q2)} bytes")
            self.assertLess(len(real_a2), 10000, f"Hoisted Kanji A2 still bloated: {len(real_a2)} bytes")
            # Previewer / Card Layout stay 100% standalone (never stripped)
            prev_a = gui_hooks.card_will_show(k1_card.answer(), k1_card, "previewAnswer")
            self.assertIn("<style>", prev_a)
            self.assertIn("window.__kwk =", prev_a)
            # Switching to a non-Kukkiri card after hoisting disables hoisted Kukkiri CSS cleanly
            basic_after = gui_hooks.card_will_show("<div>B</div>", basic_card, "reviewQuestion")
            self.assertIn("s.disabled=true", basic_after)
            # Reloading reviewer webview resets hoist caches cleanly
            gui_hooks.webview_will_set_content(SimpleNamespace(), self.mw.reviewer)
            self.assertEqual(gui_hooks.card_will_show("<div>B</div>", basic_card, "reviewQuestion"), "<div>B</div>")

            # 6. Inline PersonalNotes save via webview_did_receive_js_message (live reviewer vs Previewer)
            self.mw.reviewer.card = k1_card
            # Previewer context must be ignored
            handled = gui_hooks.webview_did_receive_js_message(
                (False, None),
                'kukkiri_save_pnote:{"text":"hijack"}',
                object(),
            )
            self.assertEqual(handled, (True, None))
            self.assertEqual(self.col.get_note(k1_card.nid)["PersonalNotes"], "")

            # Live reviewer context saves to DB + backup + shows tooltip
            handled = gui_hooks.webview_did_receive_js_message(
                (False, None),
                'kukkiri_save_pnote:{"text":"sun & day\\nline 2"}',
                self.mw.reviewer,
            )
            self.assertEqual(handled, (True, None))
            self.assertEqual(self.col.get_note(k1_card.nid)["PersonalNotes"], "sun &amp; day<br>line 2")
            self.assertTrue(mod.NOTES_BACKUP_PATH.is_file())
            self.assertTrue(any("Personal note saved" in t for t in tooltips))

            # 7. Real anki.hooks.note_will_flush fires on col.update_note() (Edit dialog)
            n_edit = self.col.get_note(k1_card.nid)
            n_edit["PersonalNotes"] = "edited via E dialog"
            self.col.update_note(n_edit)
            backup = json.loads(mod.NOTES_BACKUP_PATH.read_text(encoding="utf-8"))
            self.assertEqual(backup[n_edit.guid], "edited via E dialog")

            # Deliberate clear via col.update_note() removes entry from backup
            n_edit["PersonalNotes"] = ""
            self.col.update_note(n_edit)
            backup = json.loads(mod.NOTES_BACKUP_PATH.read_text(encoding="utf-8"))
            self.assertNotIn(n_edit.guid, backup)

            # Re-add note, wipe DB directly in SQLite (simulating .apkg re-import), fire sync_did_finish -> restores!
            n_edit["PersonalNotes"] = "survives reimport"
            self.col.update_note(n_edit)
            raw_flds = self.col.db.scalar("SELECT flds FROM notes WHERE id = ?", n_edit.id).split("\x1f")
            raw_flds[-1] = ""
            self.col.db.execute("UPDATE notes SET flds = ? WHERE id = ?", "\x1f".join(raw_flds), n_edit.id)
            gui_hooks.sync_did_finish()
            self.assertEqual(self.col.get_note(n_edit.id)["PersonalNotes"], "survives reimport")

            # 8a. Half-Guru diagnostic: Meaning Guru while Reading is sibling-buried/new -> waiting_on_reading == 1
            k1_cards = sorted(self.col.get_note(k1_card.nid).cards(), key=lambda x: x.ord)
            k1_cards[0].type = 2
            k1_cards[0].queue = 2
            k1_cards[0].ivl = 7
            self.col.update_card(k1_cards[0])
            k1_cards[1].type = 0
            k1_cards[1].queue = -2
            self.col.update_card(k1_cards[1])
            tooltips.clear()
            infos.clear()
            actions["Sync Kanji Unlocks Now"].trigger()
            self.assertTrue(any("1 kanji waiting on Reading" in t for t in tooltips), tooltips)
            actions["View Level Pace & ETA"].trigger()
            self.assertTrue(any("1 kanji waiting on Reading" in m for m in infos), infos)

            # 8b. Guru Reading too -> reviewer_will_end unlocks newly-Guru'd vocab WITHOUT synchronous mw.reset()!
            k1_cards[1].type = 2
            k1_cards[1].queue = 2
            k1_cards[1].ivl = 7
            self.col.update_card(k1_cards[1])
            self.mw.state = "review"
            resets_before = self.mw.reset_calls
            gui_hooks.reviewer_will_end()
            self.assertEqual(self.mw.reset_calls, resets_before, "Must NOT call mw.reset() synchronously inside reviewer_will_end!")
            # Verify 日々 unlocked!
            v1_after = self.col.get_card(v1_card.id)
            self.assertEqual(v1_after.queue, 0)
            # Transition state to deckBrowser and flush Qt event loop -> deferred reset runs cleanly
            self.mw.state = "deckBrowser"
            self.app.processEvents()
            self.assertEqual(self.mw.reset_calls, resets_before + 1)

            # 9. Exercise EVERY SINGLE real QAction menu trigger!
            infos.clear()
            tooltips.clear()

            actions["Sync Kanji Unlocks Now"].trigger()
            self.assertTrue(any("Guru: 1/2" in t for t in tooltips), tooltips)

            actions["View Level Pace & ETA"].trigger()
            self.assertTrue(any("Guru / Known kanji: 1 / 2" in m for m in infos), infos)

            actions["Toggle Vocab Auto-Lock (On/Off)"].trigger()
            self.assertTrue(any("Auto-Lock is now OFF" in m for m in infos), infos)
            self.assertEqual(self.col.get_card(self.col.find_cards('tag:kukkiri::vocab "Expression:晴れ"')[0]).queue, 0)

            actions["Toggle Vocab Auto-Lock (On/Off)"].trigger()
            self.assertTrue(any("Auto-Lock is now ON" in m for m in infos), infos)
            self.assertEqual(self.col.get_card(self.col.find_cards('tag:kukkiri::vocab "Expression:晴れ"')[0]).queue, -1)

            actions["Toggle Font Randomization (On/Off)"].trigger()
            self.assertTrue(any("Font Randomization is now OFF" in m for m in infos), infos)
            self.assertTrue(any('"0"' in js for js in self.mw.reviewer.web.evals))

            actions["Toggle Font Randomization (On/Off)"].trigger()
            self.assertTrue(any("Font Randomization is now ON" in m for m in infos), infos)

            actions["Sync Game Fonts to Mobile (collection.media)"].trigger()
            media_dir = Path(self.col.media.dir())
            self.assertTrue((media_dir / "_kukkiri_font_tsukumin.woff2").is_file())
            self.assertTrue(any("Synced 5 real game/VN fonts" in m for m in infos), infos)

            with patch.object(mod.QInputDialog, "getInt", return_value=(2, True)):
                actions["Mark Levels 1–N Known…"].trigger()
            self.assertTrue(any("Marked Levels 1–2 as known" in m for m in infos), infos)

            actions["Backup / Restore Personal Notes Now"].trigger()
            self.assertTrue(any("PersonalNotes backup complete" in m for m in infos), infos)

            # 10. Twin Picker activation on repeated Learning `Again` presses (lapses == 0!) & mature auto-retirement
            k2_nid = self.col.find_notes('tag:kukkiri::kanji "Kanji:晴"')[0]
            k2_card = self.col.get_note(k2_nid).cards()[0]
            k2_card.type = 1  # Learning state where Anki keeps lapses == 0!
            k2_card.queue = 1
            k2_card.lapses = 0
            self.col.update_card(k2_card)
            # Insert 3 Again (ease=1) revlog rows
            for idx in range(3):
                self.col.db.execute(
                    "INSERT INTO revlog VALUES (?, ?, 0, 1, 0, 0, 2500, 3000, 0)",
                    1700000000000 + idx,
                    k2_card.id,
                )
            mod.run_sync(silent=False)
            self.assertEqual(self.col.get_note(k2_nid)["EnableTwinPicker"], "1")
            twin_cards = [c for c in self.col.get_note(k2_nid).cards() if c.ord == 2]
            self.assertEqual(len(twin_cards), 1)

            tc = twin_cards[0]
            tc.type = 2
            tc.queue = 2
            tc.ivl = 25
            self.col.update_card(tc)
            mod.run_sync(silent=False)
            self.assertEqual(self.col.get_card(tc.id).queue, -1)
            self.assertIn("kukkiri::twin_retired", self.col.get_note(k2_nid).tags)

            # 11. Verify mw.col = None guards never crash when no profile is open
            self.mw.col = None
            mod.run_sync(silent=False)
            mod.toggle_gate_mode()
            mod.show_level_pace()
            mod.sync_fonts_to_mobile_media()
            mod.run_personal_notes_sync()
            mod.prompt_mark_levels_known()
            self.assertEqual(
                gui_hooks.webview_did_receive_js_message(
                    (False, None), 'kukkiri_save_pnote:{"text":"noop"}', self.mw.reviewer
                ),
                (True, None),
            )
            self.mw.col = self.col

    def test_typing_shortcut_guard_blocks_anki_single_key_shortcuts(self) -> None:
        """Qt6 WA_InputMethodEnabled lag must never let typed letters (e.g. 'o') trigger Anki QShortcuts."""
        from aqt.qt import QEvent, QKeyEvent, QKeySequence, QShortcut, Qt, QWidget

        load_failures: list[str] = []
        with patch.object(aqt_addons, "showText", side_effect=lambda txt, **kw: load_failures.append(str(txt))):
            self.mw.addonManager.loadAddons()
        self.assertEqual(load_failures, [])
        mod = sys.modules["kukkiri_gate"]

        web = QWidget(self.mw)
        self.mw.web = web
        self.mw.app = SimpleNamespace(focusWidget=lambda: web)
        self.mw.reviewer.state = "question"
        self.mw.reviewer.typeCorrect = "day"
        self.mw.state = "review"

        def override(key, text, mods=Qt.KeyboardModifier.NoModifier) -> bool:
            ev = QKeyEvent(QEvent.Type.ShortcutOverride, key, mods, text)
            ev.ignore()
            QApplication.sendEvent(web, ev)
            return ev.isAccepted()

        k1_card = self.col.get_card(self.col.find_cards('tag:kukkiri::kanji "Kanji:日"')[0])
        basic_card = self.col.get_card(self.col.find_cards('deck:"Default"')[0])

        # Kukkiri typed Question: plain letters/space/digits are swallowed for the input box
        gui_hooks.card_will_show('<input type=text id=typeans>', k1_card, "reviewQuestion")
        self.assertTrue(override(Qt.Key.Key_O, "o"))
        self.assertTrue(override(Qt.Key.Key_O, "O", Qt.KeyboardModifier.ShiftModifier))
        self.assertTrue(override(Qt.Key.Key_E, "e"))
        self.assertTrue(override(Qt.Key.Key_Space, " "))
        self.assertTrue(override(Qt.Key.Key_1, "1"))
        # Enter (submit), Esc, Ctrl+ combos and F-keys still reach Anki
        self.assertFalse(override(Qt.Key.Key_Return, "\r"))
        self.assertFalse(override(Qt.Key.Key_Escape, "\x1b"))
        self.assertFalse(override(Qt.Key.Key_D, "\x04", Qt.KeyboardModifier.ControlModifier))
        self.assertFalse(override(Qt.Key.Key_F5, ""))

        # Answer side: shortcuts work normally unless PersonalNotes editor is focused
        self.mw.reviewer.state = "answer"
        gui_hooks.card_will_show("<div>A</div>", k1_card, "reviewAnswer")
        self.assertFalse(override(Qt.Key.Key_O, "o"))
        gui_hooks.webview_did_receive_js_message((False, None), "kukkiri_pnote_focus:1", self.mw.reviewer)
        self.assertTrue(override(Qt.Key.Key_O, "o"))
        gui_hooks.webview_did_receive_js_message((False, None), "kukkiri_pnote_focus:0", self.mw.reviewer)
        self.assertFalse(override(Qt.Key.Key_O, "o"))

        # Focus moved off the webview (e.g. Esc) -> shortcuts work
        self.mw.reviewer.state = "question"
        gui_hooks.card_will_show('<input type=text id=typeans>', k1_card, "reviewQuestion")
        self.mw.app = SimpleNamespace(focusWidget=lambda: self.mw)
        self.assertFalse(override(Qt.Key.Key_O, "o"))
        self.mw.app = SimpleNamespace(focusWidget=lambda: web)

        # Non-Kukkiri notetype (e.g. other decks) is never touched
        gui_hooks.card_will_show("<div>B</div>", basic_card, "reviewQuestion")
        self.mw.reviewer.typeCorrect = None
        self.assertFalse(override(Qt.Key.Key_O, "o"))

        # Leaving the reviewer clears state
        gui_hooks.card_will_show('<input type=text id=typeans>', k1_card, "reviewQuestion")
        self.mw.state = "deckBrowser"
        self.assertFalse(override(Qt.Key.Key_O, "o"))
        self.assertIsNotNone(mod._SHORTCUT_GUARD)

    def test_number_keys_pick_on_twin_picker_front(self) -> None:
        """On a Twin Picker front, 1–6 pick a kanji; elsewhere they keep Anki's own action."""
        self.mw.addonManager.loadAddons()
        answered, sent = [], []
        shortcuts = [("1", lambda: answered.append(1)), ("5", lambda: answered.append("pause")), ("e", lambda: None)]
        gui_hooks.state_shortcuts_will_change("review", shortcuts)
        keys = dict(shortcuts)
        self.assertEqual(sorted(k for k in keys if k.isdigit()), list("123456"))

        def card(template):
            return SimpleNamespace(note_type=lambda: {"name": "kukkiri_kanji"}, template=lambda: {"name": template})

        self.mw.reviewer.web = SimpleNamespace(eval=sent.append)
        self.mw.reviewer.state = "question"
        self.mw.reviewer.card = card("Twin Picker")
        keys["1"]()
        keys["5"]()
        keys["6"]()
        self.assertEqual(answered, [])
        self.assertEqual([js[-2] for js in sent], ["1", "5", "6"])

        sent.clear()
        self.mw.reviewer.card = card("Kanji Meaning")
        keys["5"]()
        self.mw.reviewer.state = "answer"
        self.mw.reviewer.card = card("Twin Picker")
        keys["1"]()
        keys["6"]()
        self.assertEqual(answered, ["pause", 1])
        self.assertEqual(sent, [])

        # Anki's RWKV build ignores input until the card is on screen: a key before then must not be a pick, or the
        # choice turns red and the card never turns
        self.mw.reviewer.state = "question"
        self.mw.reviewer._question_rendered = False
        keys["6"]()
        self.assertEqual(sent, [])
        self.mw.reviewer._question_rendered = True
        keys["6"]()
        self.assertEqual([js[-2] for js in sent], ["6"])

    def test_packaged_ankiaddon_zip_and_no_fonts_fallback(self) -> None:
        # Remove stubbed fonts and install directly from freshly built dist/kukkiri_gate.ankiaddon!
        shutil.rmtree(self.installed_dir)
        out_zip = package_addon()
        self.assertIsNotNone(out_zip)
        with zipfile.ZipFile(out_zip) as z:
            self.assertEqual(
                sorted(z.namelist()),
                ["__init__.py", "config.json", "config.md", "gate_engine.py", "manifest.json"],
            )
            z.extractall(self.installed_dir)

        load_failures: list[str] = []
        with patch.object(
            aqt_addons,
            "showText",
            side_effect=lambda txt, **kw: load_failures.append(str(txt)),
        ):
            self.mw.addonManager.loadAddons()
        self.assertEqual(load_failures, [], f".ankiaddon failed to load:\n{load_failures}")
        mod = sys.modules["kukkiri_gate"]

        # Verify config.json keys stay 100% in sync with DEFAULT_CONFIG
        cfg_json = json.loads((self.installed_dir / "config.json").read_text(encoding="utf-8"))
        from kukkiri_gate.gate_engine import DEFAULT_CONFIG
        self.assertEqual(set(cfg_json.keys()), set(DEFAULT_CONFIG.keys()))

        # With 0 local game fonts, card_will_show still injects system fonts cleanly and mobile sync informs gracefully
        k1_card = self.col.get_card(self.col.find_cards('tag:kukkiri::kanji "Kanji:日"')[0])
        html = gui_hooks.card_will_show("<div>A</div>", k1_card, "reviewAnswer")
        self.assertNotIn("kukkiri-gate-fonts", html)
        self.assertIn("UD Digi Kyokasho", html)

        infos: list[str] = []
        with patch.object(mod, "showInfo", side_effect=lambda msg, **kw: infos.append(msg)):
            mod.sync_fonts_to_mobile_media()
        self.assertTrue(any("No local game/VN font files found" in m for m in infos), infos)

    def test_deck_list_shows_kanji_known_and_finish_date(self) -> None:
        self.mw.addonManager.loadAddons()
        mod = sys.modules["kukkiri_gate"]
        from kukkiri_gate.gate_engine import compute_finish

        # Nothing answered yet: the cards left, and no date to give
        total = len(self.col.find_cards('deck:"Kukkiri"'))
        finish = compute_finish(self.col)
        self.assertEqual((finish["cards_left"], finish["days_left"]), (total, None))
        shown = mod._deck_info(self.col, mod._get_cfg())
        self.assertIn(f'<b>{total}</b><span class="kk-small">new cards left</span>', shown)
        self.assertIn("0.0% of cards started", shown)
        self.assertIn('<b>Level 1</b><span class="kk-small">0 of 1 kanji known</span>', shown)
        self.assertNotIn("finish", shown)

        # Both of 日's cards were first answered three days ago and 日々 the day before yesterday
        today_start = self.col.sched.day_cutoff - 86400
        k1_cards = self.col.get_note(self.col.find_notes('tag:kukkiri::kanji "Kanji:日"')[0]).cards()[:2]
        v1_card = self.col.get_card(self.col.find_cards('tag:kukkiri::vocab "Expression:日々"')[0])
        for card, days_ago in ((k1_cards[0], 3), (k1_cards[1], 3), (v1_card, 2)):
            card.type = card.queue = 2
            card.ivl = 7
            self.col.update_card(card)
            self.col.db.execute(
                "INSERT INTO revlog VALUES (?, ?, 0, 3, 7, 0, 2500, 3000, 0)",
                (today_start - days_ago * 86400 + 60) * 1000 + card.ord,
                card.id,
            )
        # A card answered today is no longer left, but today isn't over, so the pace leaves it out
        k2_cards = self.col.get_note(self.col.find_notes('tag:kukkiri::kanji "Kanji:晴"')[0]).cards()[:2]
        k2_cards[0].type = k2_cards[0].queue = 1
        self.col.update_card(k2_cards[0])
        self.col.db.execute(
            "INSERT INTO revlog VALUES (?, ?, 0, 3, 0, 0, 2500, 3000, 0)", (today_start + 60) * 1000, k2_cards[0].id
        )
        # A card suspended by hand is never coming; one the gate locked is
        self.col.sched.suspend_cards([k2_cards[1].id])
        v2_card = self.col.get_card(self.col.find_cards('tag:kukkiri::vocab "Expression:晴れ"')[0])
        self.col.sched.suspend_cards([v2_card.id])
        self.col.tags.bulk_add([v2_card.nid], "kukkiri::locked")

        left = total - 5
        finish = compute_finish(self.col)
        self.assertEqual(finish["cards_left"], left)
        self.assertEqual(finish["per_day"], 1)  # three cards over the three whole days
        self.assertEqual(finish["days_left"], left)
        self.assertEqual(finish["finish_on"], today_start + left * 86400)

        day = date.fromtimestamp(finish["finish_on"])
        self.assertEqual(finish["cards_started"], 4)

        # The deck list shows it as the last row of the deck table, which has nine columns
        day = date.fromtimestamp(finish["finish_on"])
        mod._DECK_INFO = mod._deck_info(self.col, mod._get_cfg())
        content = SimpleNamespace(tree="<tr><td>decks</td></tr>", stats="")
        gui_hooks.deck_browser_will_render_content(None, content)
        self.assertTrue(content.tree.startswith('<tr><td>decks</td></tr><tr class="kukkiri-info"><td colspan="9">'))
        self.assertEqual(content.stats, "")
        for value, label in (
            ("1", "of 2 kanji known"),
            ("Level 2", "0 of 1 kanji known"),  # the furthest level with a kanji started
            (str(left), "new cards left"),
            (f"{day.day} {day:%B %Y}", f"finish, {left} days away"),
        ):
            self.assertIn(f'<b>{value}</b><span class="kk-small">{label}</span>', content.tree)
        percent = f"{100 * 4 / (4 + left):.1f}"
        self.assertIn(f"{percent}% of cards started", content.tree)
        self.assertIn(f'style="width: {percent}%"', content.tree)


if __name__ == "__main__":
    unittest.main()
