"""End-to-end import, Kukkiri Gate, and i+1 sentence verification against a throwaway Anki collection."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

from anki.collection import Collection, ImportAnkiPackageRequest

from kukkiri.apkg.notetypes import DECK_NAME, KIKU_TYPED_ID, KUKKIRI_VOCAB_ID
from kukkiri.jp import KANJI_RE, media_names
from kukkiri.paths import ADDON_SRC_DIR, DEFAULT_CURRICULUM_PATH, LIVE_ANKI_COL, TOOLS_DIR


def verify_import_addon_and_i1(apkg_path: Path, legacy_kiku: bool = False) -> None:
    if str(ADDON_SRC_DIR) not in sys.path:
        sys.path.insert(0, str(ADDON_SRC_DIR))
    from gate_engine import sync_gate, unlock_all_vocab

    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    from apply_i1_sentences import apply_i1_sentences

    use_live = LIVE_ANKI_COL.exists()
    target_desc = "throwaway copy of Bee's collection" if use_live else "fresh throwaway Anki collection"
    print(f"\n5. Running end-to-end import verification on {target_desc}...")
    vocab_nt_id = KIKU_TYPED_ID if legacy_kiku else KUKKIRI_VOCAB_ID

    with tempfile.TemporaryDirectory(prefix="kukkiri_verify_") as tmp:
        copy_path = Path(tmp) / "verify.anki2"
        if use_live:
            shutil.copy2(LIVE_ANKI_COL, copy_path)
        col = Collection(str(copy_path))
        try:
            pre_vocab_notes = col.db.scalar(
                "SELECT COUNT(*) FROM notes WHERE mid=?", vocab_nt_id
            )
            pre_nt_names = {m["name"] for m in col.models.all()}

            col.import_anki_package(ImportAnkiPackageRequest(package_path=str(apkg_path)))
            post_nt_names = {m["name"] for m in col.models.all()}
            added_nts = sorted(post_nt_names - pre_nt_names)
            post_vocab_notes = col.db.scalar(
                "SELECT COUNT(*) FROM notes WHERE mid=?", vocab_nt_id
            )
            if legacy_kiku and use_live:
                assert added_nts == ["kukkiri_intro", "kukkiri_kanji"], f"Unexpected notetypes: {added_nts}"
            elif not legacy_kiku:
                assert added_nts == ["kukkiri_intro", "kukkiri_kanji", "kukkiri_vocab"], f"Unexpected notetypes: {added_nts}"
            print(f"   After import: added notetypes={added_nts}")
            print(f"   Vocab notes: {pre_vocab_notes} -> {post_vocab_notes} (+{post_vocab_notes - pre_vocab_notes})")

            did = col.decks.id_for_name(DECK_NAME)
            assert did is not None
            kanji_nt = col.models.by_name("kukkiri_kanji")
            intro_nt = col.models.by_name("kukkiri_intro")

            # Verify first 4 cards in Kukkiri are the 4 Intro cards, and the last card is the Level 60 Finale
            first_cards = col.db.all(
                "SELECT n.mid, n.flds, c.due FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? ORDER BY c.due ASC LIMIT 6",
                did,
            )
            for idx in range(4):
                assert first_cards[idx][0] == intro_nt["id"], f"Card #{idx+1} is not an intro card!"
            assert first_cards[4][0] == kanji_nt["id"], "Card #5 should be first Kanji!"
            print("   Verified first 4 cards are Intro 1/4..4/4, followed by Kanji #1:", first_cards[4][1].split("\x1f")[0])

            milestone_cids = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::milestone')
            expected_ms = 60
            assert len(milestone_cids) == expected_ms, f"Expected {expected_ms} level completion cards (L01–L60), got {len(milestone_cids)}"
            last_card_row = col.db.first(
                "SELECT c.id, n.mid, n.flds FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? ORDER BY c.due DESC LIMIT 1",
                did,
            )
            assert last_card_row is not None and last_card_row[1] == intro_nt["id"]
            assert "LEVEL 60 COMPLETE" in last_card_row[2], "Last card should be the Level 60 Completion card!"
            fin_card = col.get_card(last_card_row[0])
            fin_q, fin_a = fin_card.question(), fin_card.answer()
            assert "kwk-confetti-stage" in fin_a and "kwk-lvl-tracker" in fin_a and "Clannad" in fin_a
            assert "Invalid template" not in fin_q and "Invalid template" not in fin_a
            # Also verify Intro 1/4 Goal Calculator & Level 01 Complete card render cleanly
            intro1_cid = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::intro "Step:INTRO 1 / 4"')[0]
            assert "kwk-goal-calc" in col.get_card(intro1_cid).answer()
            lvl1_cid = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::milestone tag:kukkiri::level::01')[0]
            lvl1_a = col.get_card(lvl1_cid).answer()
            assert "kwk-lvl-tracker" in lvl1_a and "core words like 人, 見る" in lvl1_a
            print("   Verified Intro 1/4 Goal Calculator + all 60 Per-Level Completion cards (L01–L60)!")

            # Verify ZERO Kanji-before-Vocab due violations
            kanji_max_due: dict[str, int] = {}
            for k_flds, due in col.db.all(
                "SELECT n.flds, c.due FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? AND n.mid=? AND c.ord IN (0, 1)",
                did,
                kanji_nt["id"],
            ):
                k_ch = k_flds.split("\x1f")[0]
                kanji_max_due[k_ch] = max(kanji_max_due.get(k_ch, -1), due)

            due_violations = 0
            for v_flds, v_due in col.db.all(
                "SELECT n.flds, c.due FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? AND n.mid=?",
                did,
                vocab_nt_id,
            ):
                expr = v_flds.split("\x1f")[0]
                for k_ch in set(KANJI_RE.findall(expr)):
                    if k_ch not in kanji_max_due or kanji_max_due[k_ch] >= v_due:
                        due_violations += 1
            assert due_violations == 0, f"Found {due_violations} due violations!"
            print("   Strict Kanji-before-Vocab due violations: 0")

            # Verify every sound and picture a vocab note names came in with the deck
            imported_media = Path(col.media.dir())
            named = {
                name
                for flds in col.db.list(
                    "SELECT n.flds FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? AND n.mid=?",
                    did,
                    vocab_nt_id,
                )
                for name in media_names(flds)
            }
            dangling = sorted(name for name in named if not (imported_media / name).is_file())
            assert not dangling, f"{len(dangling)} media files are named but missing after import: {dangling[:10]}"
            print(f"   Media files named by vocab notes: {len(named)} (0 missing after import)")

            # Verify all 4 base templates render cleanly (Intro, Kanji Meaning, Kanji Reading, Vocab)
            sample_cids = col.db.list(
                "SELECT MIN(c.id) FROM cards c JOIN notes n ON c.nid=n.id WHERE c.did=? GROUP BY n.mid, c.ord",
                did,
            )
            for cid in sample_cids:
                card = col.get_card(cid)
                q, a = card.question(), card.answer()
                assert "Invalid template" not in q and "Invalid template" not in a
                assert "Back template has a problem" not in a
            if not legacy_kiku:
                matsu_cids = col.find_cards(f'deck:"{DECK_NAME}" tag:kukkiri::vocab "Expression:待つ"')
                assert len(matsu_cids) == 1
                mc = col.get_card(matsu_cids[0])
                mq, ma = mc.question(), mc.answer()
                assert "Level 4" in mq and "kv-front-word" in mq
                assert "kv-hero-row" in ma and "kv-j-kanji" in ma and "kv-j-confs" in ma
                assert "持つ" in ma  # Lookalike twin word wired into ConfusablesJson
                assert "Jiten #" in ma
            print(f"   Rendered {len(sample_cids)} base card templates cleanly (0 template errors)!")

            # Verify Kukkiri Gate add-on engine end-to-end
            print("\n6. Testing Kukkiri Gate add-on engine on imported deck...")
            rep1 = sync_gate(col)
            print(
                f"   Initial gate lock: guru={rep1.guru_kanji_count}/{rep1.total_kanji_count}, "
                f"locked_now={rep1.vocab_locked_now}"
            )
            intro_susp = col.find_cards(f'deck:"{DECK_NAME}" (tag:kukkiri::intro OR tag:kukkiri::milestone) is:suspended')
            assert len(intro_susp) == 0, "Intro/milestone cards should NEVER be suspended by Kukkiri Gate!"
            assert rep1.vision_rank == "ぼんやり (L01–10)" and not rep1.level60_complete
            # Every word card waits on its kanji, but a kana word's (する, それ) has none to wait on.
            vocab_nids = col.find_notes(f'deck:"{DECK_NAME}" tag:kukkiri::vocab')
            exprs = col.db.list(f"select sfld from notes where id in ({','.join(map(str, vocab_nids))})")
            assert rep1.vocab_locked_now == sum(1 for e in exprs if KANJI_RE.search(e))

            # Simulate Guru on 人, 一, 目, 見 + 2 lapses on 見
            for target_k in ("人", "一", "目", "見"):
                nids = col.find_notes(f'deck:"{DECK_NAME}" tag:kukkiri::kanji "Kanji:{target_k}"')
                assert len(nids) == 1
                note = col.get_note(nids[0])
                for c in note.cards():
                    if c.ord in (0, 1):
                        c.type = 2
                        c.queue = 2
                        c.ivl = 6
                        if target_k == "見" and c.ord == 0:
                            c.lapses = 2
                        col.update_card(c)

            rep2 = sync_gate(col)
            print(
                f"   After Guru(人,一,目,見) + 2 lapses on 見: guru={rep2.guru_kanji_count}, "
                f"unlocked_now={rep2.vocab_unlocked_now}, twin_pickers_activated={rep2.twin_pickers_activated}"
            )
            assert rep2.guru_kanji_count == 4
            assert rep2.vocab_unlocked_now >= 10
            assert rep2.twin_pickers_activated == 1

            tp_cids = col.find_cards(f'deck:"{DECK_NAME}" card:"Twin Picker"')
            assert len(tp_cids) == 1
            tp_q, tp_a = col.get_card(tp_cids[0]).question(), col.get_card(tp_cids[0]).answer()
            assert "TWIN PICKER" in tp_q and "Invalid template" not in tp_q and "Invalid template" not in tp_a
            print("   Activated Twin Picker card for 見 rendered cleanly!")

            released = unlock_all_vocab(col)
            assert released == rep2.vocab_still_locked
            print(f"   unlock_all_vocab released: {released} cards")
        finally:
            col.close()

    # 7. Smoke-test tools/apply_i1_sentences.py
    print("\n7. Testing tools/apply_i1_sentences.py i+1 sentence matcher & constrained reorderer...")
    curr = json.loads(DEFAULT_CURRICULUM_PATH.read_text(encoding="utf-8"))
    mock_cands = {
        "見る": [
            {"Expression": "見る", "Sentence": "宇宙船を<b>見る</b>", "Words": ["宇宙船", "見る"]},
            {"Expression": "見る", "Sentence": "あの<b>人</b>を<b>見る</b>", "Words": ["あの人", "見る"]},
        ],
        "人": [
            {"Expression": "人", "Sentence": "あの<b>人</b>だ", "Words": ["人"]},
        ],
    }
    out_curr, s_stats = apply_i1_sentences(curr, mock_cands, reorder_vocab=True)
    miru = next(x for x in out_curr["items"] if x["kind"] == "vocab" and x["expr"] == "見る")
    assert miru["sentence"] == "あの<b>人</b>を<b>見る</b>", f"Expected i+1 sentence, got {miru['sentence']}"
    assert s_stats["strict_i1_kanji"] == 2
    print("   i+1 sentence matcher chose `あの<b>人</b>を<b>見る</b>` over `宇宙船を<b>見る</b>`! (PASSED)")
    print("ALL END-TO-END VERIFICATION TESTS PASSED!")
