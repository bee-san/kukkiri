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
