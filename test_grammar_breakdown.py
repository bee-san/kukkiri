#!/usr/bin/env python3
"""Unit tests for tools/grammar_breakdown.py and its integration with apply_i1_sentences.py."""

import json
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "tools"))

import apply_i1_sentences as i1
import grammar_breakdown as gb

# Minimal self-contained fixture mirroring Bee's Ultimate Grammar Dictionary search.json
MOCK_INDEX = [
    {"expression": "ている", "reading": "ている", "levels": ["N5", "N4"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Ongoing action or state.", "alias": False, "path": "en/grammar/teiru/"},
    {"expression": "てしまう", "reading": "てしまう", "levels": ["N4", "N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Do completely or regrettably.", "alias": False, "path": "en/grammar/teshimau/"},
    {"expression": "ちゃう", "reading": "ちゃう", "levels": [], "sources": ["bunpro", "edewakaru", "dojg"], "summary": "Colloquial form of てしまう.", "alias": False, "path": "en/grammar/chau/"},
    {"expression": "てくる", "reading": "てくる", "levels": ["N4"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Come to do / do and come back.", "alias": False, "path": "en/grammar/tekuru/"},
    {"expression": "てはいけない", "reading": "てはいけない", "levels": ["N5"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Must not do.", "alias": False, "path": "en/grammar/tehaikenai/"},
    {"expression": "ながら", "reading": "ながら", "levels": ["N5", "N4", "N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "While doing something.", "alias": False, "path": "en/grammar/nagara/"},
    {"expression": "始める", "reading": "はじめる", "levels": ["N4", "N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Begin to do.", "alias": False, "path": "en/grammar/hajimeru/"},
    {"expression": "たりする", "reading": "たりする", "levels": ["N5"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Do things like ~.", "alias": False, "path": "en/grammar/tarisuru/"},
    {"expression": "んだろう", "reading": "んだろう", "levels": ["N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Probably (explanatory).", "alias": False, "path": "en/grammar/ndarou/"},
    {"expression": "だろう", "reading": "だろう", "levels": ["N5", "N4"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Probably.", "alias": False, "path": "en/grammar/darou/"},
    {"expression": "んだ", "reading": "んだ", "levels": [], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Explanatory のだ.", "alias": False, "path": "en/grammar/nda/"},
    {"expression": "のか", "reading": "のか", "levels": [], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Explanatory question.", "alias": False, "path": "en/grammar/noka/"},
    {"expression": "ても", "reading": "ても", "levels": ["N5", "N4"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Even if ~.", "alias": False, "path": "en/grammar/temo/"},
    {"expression": "なら", "reading": "なら", "levels": ["N4", "N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "If it's the case that ~.", "alias": False, "path": "en/grammar/nara/"},
    {"expression": "から", "reading": "から", "levels": ["N5", "N4"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Because / from.", "alias": False, "path": "en/grammar/kara/"},
    {"expression": "ほど", "reading": "ほど", "levels": ["N4", "N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "To the extent of ~.", "alias": False, "path": "en/grammar/hodo/"},
    {"expression": "らしい", "reading": "らしい", "levels": ["N4", "N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Seems like ~.", "alias": False, "path": "en/grammar/rashii/"},
    {"expression": "に対して", "reading": "にたいして", "levels": ["N3", "N2"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Toward; against; in contrast to.", "alias": False, "path": "en/grammar/nitaishite/"},
    {"expression": "ざるを得ない", "reading": "ざるをえない", "levels": ["N2", "N1"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Cannot help but ~.", "alias": False, "path": "en/grammar/zaruwoenai/"},
    {"expression": "言わば", "reading": "いわば", "levels": [], "sources": ["dojg", "hjgp", "bunpro"], "summary": "So to speak.", "alias": False, "path": "en/grammar/iwaba/"},
    {"expression": "ずにはいられない", "reading": "ずにはいられない", "levels": ["N2"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "This sentence pattern expresses that one cannot help doing something.", "alias": False, "path": "en/grammar/zunihairarenai/"},
    {"expression": "ことなく", "reading": "ことなく", "levels": ["N2"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Without doing ~.", "alias": False, "path": "en/grammar/kotonaku/"},
    {"expression": "を始め", "reading": "をはじめ", "levels": ["N2"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Starting with ~; including ~.", "alias": False, "path": "en/grammar/wohajime/"},
    {"expression": "あまり〜ない", "reading": "あまりない", "levels": ["N5"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Not very ~.", "alias": False, "path": "en/grammar/amarinai/"},
    {"expression": "上", "reading": "うえ", "levels": ["N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Upon doing ~.", "alias": False, "path": "en/grammar/ue/"},
]

with tempfile.TemporaryDirectory(prefix="kukkiri_grammar_test_") as tmp:
    idx_path = Path(tmp) / "grammar_search_en.json"
    idx_path.write_text(json.dumps(MOCK_INDEX, ensure_ascii=False), encoding="utf-8")
    matcher = gb.GrammarMatcher(idx_path, use_mecab=False)

    # 1. Reading-order multi-point sentence breakdown (with inflected endings!)
    pts = matcher.analyze_sentence("<b>動作</b>にしながら気付き始めていた", target_expr="動作")
    assert [p["expression"] for p in pts] == ["ながら", "始める", "ている"], pts
    assert [p["surface"] for p in pts] == ["ながら", "始め", "ていた"], pts
    assert all(p["url"].startswith(gb.GRAMMAR_SITE_BASE + "en/grammar/") for p in pts)

    # 2. Longest / most specific wins: んだろう beats だろう, ずにはいられない matches Tier 2
    pts = matcher.analyze_sentence("<b>恋人</b>ができたりするんだろうな", target_expr="恋人")
    assert [p["expression"] for p in pts] == ["たりする", "んだろう"], pts

    pts = matcher.analyze_sentence("変わらずにはいられないです")
    assert [p["expression"] for p in pts] == ["ずにはいられない"], pts
    assert "cannot help" in pts[0]["gloss"]

    # 3. Voiced て-form works after ん/い verbs, NOT after kanji nouns like 心配で来た
    pts = matcher.analyze_sentence("かわいい<b>孫</b>が死んでも平気なのか!?", target_expr="孫")
    assert [p["expression"] for p in pts] == ["ても", "のか"], pts
    assert pts[1]["level"] == "N4"

    pts = matcher.analyze_sentence("お前が<b>心配</b>で来たんだよ", target_expr="心配")
    assert [p["expression"] for p in pts] == ["んだ"], pts  # NOT てくる!

    # 4. Lexical false-positive guards (すばらしい, さよなら, なるほど, だから start, とんでもない, ことなくて, 食事を始めよう)
    assert matcher.analyze_sentence("そして<b>最も</b>すばらしいのは…", target_expr="最も") == []
    assert matcher.analyze_sentence("さよなら 小さな<b>恋</b>の花", target_expr="恋") == []
    assert matcher.analyze_sentence("なるほど <b>大体</b>わかった", target_expr="大体") == []
    assert matcher.analyze_sentence("大したことなくて よかった") == []
    assert matcher.analyze_sentence("では 食事を始めようか") == []
    pts = matcher.analyze_sentence("だから　<b>賢者</b>の石に求めてはいけない", target_expr="賢者")
    assert [p["expression"] for p in pts] == ["てはいけない"], pts  # sentence-initial だから skipped

    # 5. Discontinuous pattern & kanji-adjacent 言わば
    pts = matcher.analyze_sentence("長老言わばあの樹は<b>麻薬</b>です", target_expr="麻薬")
    assert [p["expression"] for p in pts] == ["言わば"], pts

    pts = matcher.analyze_sentence("あいつはあまり丈夫じゃないんだよ")
    assert any(p["expression"] == "あまり〜ない" for p in pts), pts

    # 6. Vocab word grammar links (clear grammar words kept, basic nouns like 上 excluded)
    wg = matcher.match_vocab_grammar("に対して")
    assert wg is not None and wg["url"].endswith("en/grammar/nitaishite/")
    assert matcher.match_vocab_grammar("上") is None

    # 7. HTML rendering includes highlighted sentence, deep links, JLPT badges, and glosses
    sent_html = "<b>動作</b>にしながら気付き始めていた"
    pts = matcher.analyze_sentence(sent_html, target_expr="動作")
    rendered = gb.format_grammar_breakdown_html(sent_html, pts, wg)
    assert "SENTENCE GRAMMAR" in rendered
    assert "GRAMMAR POINT" in rendered
    assert "en/grammar/nagara/" in rendered
    assert "en/grammar/teiru/" in rendered
    assert "ていた (ている) ↗" in rendered
    assert "Bee’s Ultimate Grammar Dictionary ↗" in rendered

    # 8. Soft JLPT tie-breaker in apply_i1_sentences: early levels prefer N5/N4 over N2/N1 when kanji/vocab i+1 ties
    curr = {
        "items": [
            {"kind": "kanji", "kanji": "人", "level": 1},
            {"kind": "kanji", "kanji": "見", "level": 1},
            {"kind": "vocab", "expr": "人", "level": 1, "kanji": ["人"]},
            {"kind": "vocab", "expr": "見る", "level": 1, "kanji": ["見"]},
        ]
    }
    cands = {
        "見る": [
            {"Expression": "見る", "Sentence": "人を<b>見</b>ざるを得ない", "Words": ["人", "見る"]},
            {"Expression": "見る", "Sentence": "人を<b>見</b>ているんだよ", "Words": ["人", "見る"]},
        ]
    }
    out_curr, stats = i1.apply_i1_sentences(curr, cands, grammar_matcher=matcher)
    miru = next(x for x in out_curr["items"] if x["kind"] == "vocab" and x["expr"] == "見る")
    assert miru["sentence"] == "人を<b>見</b>ているんだよ", miru["sentence"]
    assert [p["expression"] for p in miru["sentence_grammar"]] == ["ている", "んだ"]
    assert stats["with_sentence_grammar"] == 1

    # ...while strict kanji/vocab i+1 ALWAYS beats grammar difficulty!
    cands2 = {
        "見る": [
            {"Expression": "見る", "Sentence": "宇宙船を<b>見</b>ているんだよ", "Words": ["宇宙船", "見る"]},
            {"Expression": "見る", "Sentence": "人を<b>見</b>ざるを得ない", "Words": ["人", "見る"]},
        ]
    }
    out_curr2, _ = i1.apply_i1_sentences(curr, cands2, grammar_matcher=matcher)
    miru2 = next(x for x in out_curr2["items"] if x["kind"] == "vocab" and x["expr"] == "見る")
    assert miru2["sentence"] == "人を<b>見</b>ざるを得ない", miru2["sentence"]

# 9. Optional smoke test against real downloaded Bee's grammar index if present
if gb.DEFAULT_GRAMMAR_INDEX.is_file():
    real_matcher = gb.GrammarMatcher(gb.DEFAULT_GRAMMAR_INDEX, use_mecab=False)
    pts = real_matcher.analyze_sentence("<b>動作</b>にしながら気付き始めていた", target_expr="動作")
    assert [p["expression"] for p in pts] == ["ながら", "始める", "ている"], pts
    assert all(p["url"].startswith("https://bee-san.github.io/bees-ultimate-grammar-dictionary/en/grammar/") for p in pts)

print("ALL GRAMMAR BREAKDOWN TESTS PASSED!")
