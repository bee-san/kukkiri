import textwrap

import pytest

from shikkuri.content import load_content, validate
from shikkuri.curriculum import CurriculumError, plan

from conftest import real_corpus_path


def write(tmp_path, text):
    d = tmp_path / "points"
    d.mkdir(exist_ok=True)
    (d / "x.yaml").write_text(textwrap.dedent(text), encoding="utf-8")
    return load_content(d)


POINT = """
points:
  - id: noni
    title: のに
    expression: のに
    jlpt: N4
    meet: {idea: although, shape: plain ＋ のに}
    catch:
      - ja: 高いのに買った。
        hl: のに
        en: It was expensive, but I bought it.
        src: ninjal
        q: Was it cheap?
        ok: No
        no:
          - Yes | | It says 高い.
      - ja: 寒いのに外で遊ぶ。
        hl: のに
        en: It's cold, yet they play outside.
        src: deck
        q: Is it warm?
        ok: No
        no: [Yes]
    build:
      - cue: Although it's cold...
        before: 寒い
        answers: [のに]
        also: [けど, が]
        after: 、外で遊ぶ。
        note: けど is plain although.
"""


def test_valid_point_passes(tmp_path, tiny_corpus):
    c = write(tmp_path, POINT)
    readings = {"寒いのに外で遊ぶ。": [["寒いのに外で遊ぶ。", ""]], "寒いのに、外で遊ぶ。": []}
    errors, warnings = validate(c, tiny_corpus, readings, public=True)
    assert errors == []
    assert any("only 2 catch" in w for w in warnings)
    b = c.points[0].build[0]
    assert b.sentence == "寒いのに、外で遊ぶ。" and b.also == ["けど", "が"] and b.note


def test_bare_no_key_is_read(tmp_path):
    # YAML 1.1 would turn the key `no:` and the option `Yes` into booleans.
    c = write(tmp_path, POINT)
    assert [o.text for o in c.points[0].catch[1].no] == ["Yes"]


def test_missing_reading_and_commercial_source_are_errors(tmp_path, tiny_corpus):
    text = POINT.replace("src: deck", "src: dojg").replace("寒いのに外で遊ぶ。", "安くても買わない。").replace("hl: のに\n        en: It's cold", "hl: ても\n        en: It's cold")
    c = write(tmp_path, text)
    errors, _ = validate(c, tiny_corpus, {}, public=True)
    assert any("cannot ship in the public deck" in e for e in errors)
    assert any("no furigana" in e for e in errors)  # the build sentence
    errors, _ = validate(c, tiny_corpus, {"寒いのに、外で遊ぶ。": []}, public=False)
    assert errors == []


def test_answer_cannot_also_be_also(tmp_path, tiny_corpus):
    c = write(tmp_path, POINT.replace("also: [けど, が]", "also: [のに, が]"))
    errors, _ = validate(c, tiny_corpus, {"寒いのに外で遊ぶ。": [], "寒いのに、外で遊ぶ。": []}, public=True)
    assert any("both an answer and `also`" in e for e in errors)


def test_unknown_headword_and_hl(tmp_path, tiny_corpus):
    c = write(tmp_path, POINT.replace("expression: のに", "expression: のにover").replace("hl: のに\n        en: It was", "hl: けど\n        en: It was"))
    errors, _ = validate(c, tiny_corpus, {"寒いのに外で遊ぶ。": [], "寒いのに、外で遊ぶ。": []}, public=True)
    assert any("not a headword" in e for e in errors)
    assert any("does not occur" in e for e in errors)


def _points(*specs):
    out = "points:\n"
    for pid, stage, req, twins in specs:
        out += f"""  - id: {pid}
    title: {pid}
    expression: x
    stage: {stage}
    requires: {req}
    twins: {twins}
    meet: {{idea: i, shape: s}}
"""
    return out


def test_curriculum_respects_prerequisites_and_spaces_twins(tmp_path):
    c = write(tmp_path, _points(
        ("a", 1, [], {}), ("b", 1, [], {"a": "twin"}), ("c", 1, [], {}), ("d", 1, [], {}),
        ("e", 1, [], {}), ("f", 1, ["e"], {}), ("g", 2, [], {}),
    ))
    p = plan(c)
    assert p.position["e"] < p.position["f"]
    assert abs(p.position["a"] - p.position["b"]) > 1  # twins not back to back
    assert p.order[-1] == "g"  # stage 2 after stage 1
    assert p.level["a"] == 1


def test_curriculum_cycle_is_an_error(tmp_path):
    c = write(tmp_path, _points(("a", 1, ["b"], {}), ("b", 1, ["a"], {})))
    with pytest.raises(CurriculumError):
        plan(c)


@pytest.mark.skipif(real_corpus_path() is None, reason="run `make fetch` first")
def test_committed_content_is_valid():
    from shikkuri import CONTENT_DIR
    from shikkuri.corpus import load_corpus
    from shikkuri.furigana import load_readings

    content = load_content(CONTENT_DIR / "points", CONTENT_DIR / "sets")
    errors, _ = validate(content, load_corpus(real_corpus_path()), load_readings(CONTENT_DIR / "readings.json"), public=True)
    assert errors == []
    plan(content)
