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


def catch_yaml(i, *, q="Did it happen?", ok="Yes", no=("Only maybe | trap | That is a what-if.", "Not yet | trap | It already happened.")):
    lines = [f"      - ja: 寒いのに外で遊ぶ{i}。", "        hl: のに", "        en: It's cold, yet they play outside.",
             "        src: deck", f"        q: {q}", f"        ok: {ok}", "        no:"]
    lines += [f"          - {x}" for x in no]
    return "\n".join(lines) + "\n"


def point_yaml(*, catch=None, build=3, meet_ja=("高いのに買った。", "安いのに買わない。"), extra=""):
    catch = catch if catch is not None else [catch_yaml(i) for i in range(6)]
    out = """
points:
  - id: noni
    title: のに
    expression: のに
    jlpt: N4
    meet:
      idea: although
      shape: plain ＋ のに
      examples:
"""
    for ja in meet_ja:
        out += f"        - {{ja: {ja}, hl: のに, en: e, src: {'ninjal' if ja == '高いのに買った。' else 'deck'}}}\n"
    out += "    catch:\n" + "".join(catch)
    out += "    build:\n"
    for i in range(build):
        out += f"""      - cue: Although it's cold {i}...
        before: 寒い
        answers: [のに]
        also: [けど, が]
        close: ["ても | ても is even if."]
        after: 、外で遊ぶ{i}。
        note: けど is plain although.
"""
    return out + extra


def readings_for(content):
    return {s: [[s, ""]] for s in content.deck_sentences()}


tests_corpus_extra = {"安くても買わない。": [["安くても買わない。", ""]]}


def test_valid_point_passes(tmp_path, tiny_corpus):
    c = write(tmp_path, point_yaml())
    errors, warnings = validate(c, tiny_corpus, readings_for(c), public=True)
    assert errors == []
    assert any("only 6 catch" in w for w in warnings)
    b = c.points[0].build[0]
    assert b.sentence == "寒いのに、外で遊ぶ0。" and b.also == ["けど", "が"] and b.note
    assert b.close[0].text == "ても" and b.close[0].note == "ても is even if."
    assert [m.ja for m in c.points[0].meet_items] == ["高いのに買った。", "安いのに買わない。"]


def test_bare_no_key_is_read(tmp_path):
    # YAML 1.1 would turn the key `no:` and the option `Yes` into booleans.
    c = write(tmp_path, point_yaml(catch=[catch_yaml(0, no=("Yes | trap | x", "No | trap | y"))]))
    assert [o.text for o in c.points[0].catch[0].no] == ["Yes", "No"]


def test_missing_reading_and_commercial_source_are_errors(tmp_path, tiny_corpus):
    c = write(tmp_path, point_yaml(meet_ja=("高いのに買った。", "安くても買わない。")).replace(
        "{ja: 安くても買わない。, hl: のに, en: e, src: deck}", "{ja: 安くても買わない。, hl: ても, en: e, src: dojg}"))
    errors, _ = validate(c, tiny_corpus, {}, public=True)
    assert any("cannot ship in the public deck" in e for e in errors)
    assert any("no furigana" in e for e in errors)
    # A personal build may quote it, once it has the furigana its source doesn't give.
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=False)
    assert any("dojg gives no furigana" in e for e in errors)
    tagged = {"安くても買わない。": [["安", "やす"], ["くても", ""], ["買", "か"], ["わない。", ""]]}
    errors, _ = validate(c, tiny_corpus, {**readings_for(c), **tagged}, public=False)
    assert errors == []
    # Never a sentence the dictionary marks as AI-generated.
    tiny_corpus.ai_generated["dojg"] = {"安くても買わない。"}
    errors, _ = validate(c, tiny_corpus, {**readings_for(c), **tagged}, public=False)
    assert any("AI-generated" in e for e in errors)


def test_extend_adds_catch_sentences_to_a_point(tmp_path):
    from shikkuri.content import ContentError

    write(tmp_path, point_yaml())
    local = tmp_path / "local"
    local.mkdir()
    (local / "more.yaml").write_text(
        "extend:\n  - point: noni\n    catch:\n" + "\n".join("    " + line for line in catch_yaml(7).splitlines()) + "\n",
        encoding="utf-8")
    c = load_content(tmp_path / "points", local)
    assert len(c.points[0].catch) == 7
    (local / "more.yaml").write_text("extend:\n  - point: nope\n    catch: []\n", encoding="utf-8")
    with pytest.raises(ContentError):
        load_content(tmp_path / "points", local)


def test_answer_cannot_also_be_also_or_close(tmp_path, tiny_corpus):
    c = write(tmp_path, point_yaml().replace("also: [けど, が]", "also: [のに, ても]"))
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert any("`のに` grades the same as `のに`" in e for e in errors)
    assert any("`ても` grades the same as `ても`" in e for e in errors)


def test_unknown_headword_and_hl(tmp_path, tiny_corpus):
    c = write(tmp_path, point_yaml().replace("expression: のに", "expression: のにover").replace(
        "{ja: 高いのに買った。, hl: のに", "{ja: 高いのに買った。, hl: けど"))
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert any("not a headword" in e for e in errors)
    assert any("does not occur" in e for e in errors)


def test_leaky_catch_items_are_errors(tmp_path, tiny_corpus):
    catch = [catch_yaml(i) for i in range(6)]
    catch[0] = catch_yaml(0, q="What does のに mean here?")
    catch[1] = catch_yaml(1, no=("They bought nothing | | opposite", "Not yet | trap | x"))
    catch[2] = catch_yaml(2, ok="Yes, it really did happen, and the speaker is annoyed about it")
    errors, _ = validate(write(tmp_path, point_yaml(catch=catch, build=1)), tiny_corpus, {}, public=False)
    assert any("quotes Japanese" in e for e in errors)
    assert any("names no twin" in e for e in errors)
    assert any("much longer than the others" in e for e in errors)
    assert any("needs at least 3 build" in e for e in errors)


def test_right_option_may_not_usually_be_longest(tmp_path, tiny_corpus):
    catch = [catch_yaml(i, ok="Yes, really, it did") for i in range(6)]
    c = write(tmp_path, point_yaml(catch=catch))
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert any("is the longest in 6 of 6" in e for e in errors)


def test_meet_sentence_cannot_return_in_catch(tmp_path, tiny_corpus):
    c = write(tmp_path, point_yaml(meet_ja=("高いのに買った。", "寒いのに外で遊ぶ0。")))
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert any("Catch must not reuse them" in e for e in errors)


def test_meet_examples_must_be_sentences(tmp_path):
    from shikkuri.content import ContentError

    with pytest.raises(ContentError):
        write(tmp_path, point_yaml().replace("      examples:\n", "      examples: [0, 1]\n      old:\n"))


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


def test_contrast_sets_never_share_a_slot(tmp_path):
    text = _points(*[(x, 1, [], {}) for x in "abcdef"]) + "sets:\n"
    for sid, members in [("s1", "[e, f]"), ("s2", "[e, f]"), ("s3", "[a, f]")]:
        text += f"  - {{id: {sid}, title: t, members: {members}, rule: r}}\n"
    p = plan(write(tmp_path, text))
    slots = sorted(p.set_position.values())
    assert len(set(slots)) == 3
    assert slots[0] >= 6 + 6  # SET_DELAY after the last member
    assert all(b - a >= 1 for a, b in zip(slots, slots[1:]))


@pytest.mark.skipif(real_corpus_path() is None, reason="run `make fetch` first")
def test_committed_content_is_valid():
    from shikkuri import CONTENT_DIR
    from shikkuri.corpus import load_corpus
    from shikkuri.furigana import load_readings

    content = load_content(CONTENT_DIR / "points", CONTENT_DIR / "sets")
    errors, _ = validate(content, load_corpus(real_corpus_path()), load_readings(CONTENT_DIR / "readings.json"), public=True)
    assert errors == []
    plan(content)


def test_grade_key_matches_the_card_grader():
    from shikkuri.content import grade_key
    assert grade_key("知っていますか？") == grade_key("知っていますか")
    assert grade_key("「タベル」、") == "たべる"
    assert grade_key("コーヒー") == "こーひー"


def test_order_list_overrides_stage(tmp_path):
    text = _points(("a", 1, [], {}), ("b", 1, [], {}), ("c", 2, [], {}), ("d", 1, ["c"], {}))
    text += "order: [c, b, d]\n"
    p = plan(write(tmp_path, text))
    assert p.order == ["c", "b", "d", "a"]  # listed first, in order; the rest follow by stage


def read_yaml(i, *, extra=""):
    return f"      - {{ja: 寒いのに外で遊ぶ{i}。, hl: のに, en: e, src: deck{extra}}}\n"


def test_read_point_needs_no_options_or_build(tmp_path, tiny_corpus):
    text = point_yaml(catch=[read_yaml(i) for i in range(2)], build=0).replace("    jlpt: N4\n", "    jlpt: N4\n    kind: read\n")
    c = write(tmp_path, text)
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert errors == []
    assert c.points[0].kind == "read" and c.points[0].catch[0].ok == ""


def test_read_point_rejects_options_and_too_few_sentences(tmp_path, tiny_corpus):
    text = point_yaml(catch=[read_yaml(0, extra=", ok: Yes")], build=0).replace("    jlpt: N4\n", "    jlpt: N4\n    kind: read\n")
    c = write(tmp_path, text)
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert any("no options" in e for e in errors)
    assert any("at least 2 sentences to read" in e for e in errors)


def _source_set(source):
    items = "".join(f"      - {{before: 寒い, after: 、遊ぶ{i}。, ok: のに, no: ['ても |  | ても is even if.'], en: e}}\n" for i in range(2))
    return point_yaml() + f"sets:\n  - id: s\n    title: t\n    members: [noni]\n    rule: r\n    source: {source}\n    items:\n" + items


def test_dictionary_contrast_set_may_be_small(tmp_path, tiny_corpus):
    c = write(tmp_path, _source_set("ninjal"))
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert errors == []


def test_dictionary_contrast_set_from_a_commercial_source_stays_out_of_the_public_deck(tmp_path, tiny_corpus):
    c = write(tmp_path, _source_set("kurabete"))
    errors, _ = validate(c, tiny_corpus, readings_for(c), public=True)
    assert any("cannot ship in the public deck" in e for e in errors)
