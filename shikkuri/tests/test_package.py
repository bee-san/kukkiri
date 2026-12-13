import pytest

from conftest import real_corpus_path

anki = pytest.importorskip("anki")


@pytest.mark.skipif(real_corpus_path() is None, reason="run `make fetch` first")
def test_build_and_reimport(tmp_path):
    from shikkuri import CONTENT_DIR
    from shikkuri.content import load_content
    from shikkuri.corpus import load_corpus
    from shikkuri.curriculum import plan
    from shikkuri.furigana import load_readings
    from shikkuri.package import build_apkg, note_guid, verify_apkg
    from shikkuri.render import Sentences

    content = load_content(CONTENT_DIR / "points", CONTENT_DIR / "sets")
    sents = Sentences(load_corpus(real_corpus_path()), load_readings(CONTENT_DIR / "readings.json"))
    out = tmp_path / "s.apkg"
    stats = build_apkg(content, plan(content), sents, out, public=True)
    assert stats.points == len(content.points)
    assert stats.cards == 2 * stats.points + stats.build_cards + stats.sets
    assert verify_apkg(out, stats) == []
    # GUIDs are part of the contract with people's collections: never let them drift.
    assert note_guid("point", "noni") == "0cedc15d6e4afb8c"


@pytest.mark.skipif(real_corpus_path() is None, reason="run `make fetch` first")
def test_recordings_reach_the_collection(tmp_path):
    from anki.collection import Collection, ImportAnkiPackageRequest

    from shikkuri import CONTENT_DIR
    from shikkuri.audio import audio_name, available, spoken_sentences
    from shikkuri.content import load_content
    from shikkuri.corpus import load_corpus
    from shikkuri.curriculum import plan
    from shikkuri.furigana import load_readings
    from shikkuri.package import build_apkg
    from shikkuri.render import Sentences

    content = load_content(CONTENT_DIR / "points", CONTENT_DIR / "sets")
    sents = Sentences(load_corpus(real_corpus_path()), load_readings(CONTENT_DIR / "readings.json"))
    media = tmp_path / "audio"
    media.mkdir()
    ja, spoken = next(iter(spoken_sentences(content, sents, public=True).items()))
    (media / audio_name(spoken)).write_bytes(b"ID3")
    found = available(content, sents, media, public=True)
    assert list(found) == [ja]
    sents.audio = {k: v.name for k, v in found.items()}
    out = tmp_path / "a.apkg"
    stats = build_apkg(content, plan(content), sents, out, public=True, media=list(found.values()))
    assert stats.audio == 1
    col = Collection(str(tmp_path / "c.anki2"))
    try:
        col.import_anki_package(ImportAnkiPackageRequest(package_path=str(out)))
        assert (tmp_path / "c.media" / audio_name(spoken)).exists()
    finally:
        col.close()


def _gate_engine():
    import importlib.util
    import sys
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "addon" / "kukkiri_gate" / "gate_engine.py"
    spec = importlib.util.spec_from_file_location("gate_engine", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["gate_engine"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.skipif(real_corpus_path() is None, reason="run `make fetch` first")
def test_one_deck_and_build_gate(tmp_path):
    from anki.collection import Collection, ImportAnkiPackageRequest

    from shikkuri import CONTENT_DIR
    from shikkuri.content import load_content
    from shikkuri.corpus import load_corpus
    from shikkuri.curriculum import BUILD_DELAY, plan
    from shikkuri.furigana import load_readings
    from shikkuri.package import build_apkg
    from shikkuri.render import Sentences

    gate = _gate_engine()
    content = load_content(CONTENT_DIR / "points", CONTENT_DIR / "sets")
    sents = Sentences(load_corpus(real_corpus_path()), load_readings(CONTENT_DIR / "readings.json"))
    pl = plan(content)
    out = tmp_path / "s.apkg"
    build_apkg(content, pl, sents, out, public=True)
    col = Collection(str(tmp_path / "c.anki2"))
    try:
        col.import_anki_package(ImportAnkiPackageRequest(package_path=str(out)))
        build = col.find_cards("deck:Shikkuri card:Build")
        assert build

        # Without the add-on, a point's Build card comes BUILD_DELAY points after its Catch.
        for cid in build:
            c = col.get_card(cid)
            catch = next(x for x in c.note().cards() if x.template()["name"] == "Catch")
            assert c.due == catch.due + BUILD_DELAY * 10 + 1

        # With it, every new Build card waits, and one the learner suspended stays theirs.
        mine = build[0]
        col.sched.suspend_cards([mine])
        rep = gate.sync_gate(col, {})
        assert rep.build_locked_now == len(build) - 1
        assert all(col.get_card(cid).queue == -1 for cid in build)

        # A Catch at 21 days unlocks its point's Build card, and only that one.
        first = col.get_card(build[1])
        catch = next(x for x in first.note().cards() if x.template()["name"] == "Catch")
        catch.type, catch.queue, catch.ivl, catch.due = 2, 2, 21, 0
        col.update_card(catch)
        rep = gate.sync_gate(col, {})
        assert rep.build_unlocked_now == 1
        assert col.get_card(build[1]).queue == 0
        assert col.get_card(build[1]).custom_data == ""

        # Switching Build cards off suspends them all, studied or not; on again restores each.
        studied = col.get_card(build[1])
        studied.type, studied.queue, studied.ivl, studied.due = 2, 2, 3, 0
        col.update_card(studied)
        off = gate.sync_gate(col, {"build_cards_enabled": False})
        assert off.build_disabled == len(build) - 1
        assert all(col.get_card(cid).queue == -1 for cid in build)
        catch.ivl = 1
        col.update_card(catch)
        on = gate.sync_gate(col, {})
        assert on.build_unlocked_now == 1
        assert col.get_card(build[1]).queue == 2  # studied: never locked again
        assert on.build_still_locked == len(build) - 2

        # Importing a newer deck keeps the lock, and switching it off frees all but the manual one.
        col.import_anki_package(ImportAnkiPackageRequest(package_path=str(out)))
        assert gate.unlock_all_build(col, {}) == len(build) - 2
        assert col.get_card(mine).queue == -1
    finally:
        col.close()
