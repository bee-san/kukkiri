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
    {"expression": "だが", "reading": "だが", "levels": ["N4"], "sources": ["bunpro", "dojg"], "summary": "But, however.", "alias": False, "path": "en/grammar/aec2d5b924ef0ba4bf28/"},
    {"expression": "そして", "reading": "そして", "levels": ["N4"], "sources": ["bunpro", "dojg"], "summary": "And then.", "alias": False, "path": "en/grammar/soshite/"},
    {"expression": "では", "reading": "では", "levels": ["N4"], "sources": ["bunpro", "dojg"], "summary": "Well then.", "alias": False, "path": "en/grammar/dewa/"},
    {"expression": "だから", "reading": "だから", "levels": ["N4"], "sources": ["bunpro", "dojg"], "summary": "So.", "alias": False, "path": "en/grammar/dakara/"},
    {"expression": "ただ", "reading": "ただ", "levels": ["N4"], "sources": ["bunpro", "dojg"], "summary": "But, only.", "alias": False, "path": "en/grammar/tada/"},
    {"expression": "でも", "reading": "でも", "levels": ["N4"], "sources": ["bunpro", "dojg"], "summary": "But.", "alias": False, "path": "en/grammar/demo/"},
    {"expression": "それに", "reading": "それに", "levels": ["N4"], "sources": ["bunpro", "dojg"], "summary": "Besides.", "alias": False, "path": "en/grammar/soreni/"},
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
    {"expression": "風", "reading": "ふう", "levels": ["N4"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "-style.", "alias": False, "path": "en/grammar/fuu/"},
    {"expression": "と比べて", "reading": "にくらべて", "levels": ["N4"], "sources": ["dojg", "hjgp", "bunpro"], "summary": "Compared with ~.", "alias": False, "path": "en/grammar/tokurabete/"},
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
    assert [p["expression"] for p in matcher.analyze_sentence("そして<b>最も</b>すばらしいのは…", target_expr="最も")] == ["そして"]
    assert matcher.analyze_sentence("さよなら 小さな<b>恋</b>の花", target_expr="恋") == []
    assert matcher.analyze_sentence("なるほど <b>大体</b>わかった", target_expr="大体") == []
    assert matcher.analyze_sentence("大したことなくて よかった") == []
    assert [p["expression"] for p in matcher.analyze_sentence("では 食事を始めようか")] == ["では"]
    pts = matcher.analyze_sentence("だから　<b>賢者</b>の石に求めてはいけない", target_expr="賢者")
    assert [p["expression"] for p in pts] == ["だから", "てはいけない"], pts  # だから opens the sentence: not 〜から
    # A word that opens a sentence links to its entry; the same kana inside a sentence does not
    pts = matcher.analyze_sentence("だが　アメストリスの<b>人々</b>には", target_expr="人々")
    assert [(p["surface"], p["expression"]) for p in pts] == [("だが", "だが")] and pts[0]["url"].endswith("/aec2d5b924ef0ba4bf28/"), pts
    for inside in ("ただの<b>人</b>だ", "ただ惰性で<b>生</b>きる", "ではない", "<b>誰</b>でも いい", "<b>雨</b>だが 行く", "それに<b>文字</b>が見える"):
        assert not [p for p in matcher.analyze_sentence(inside) if p["expression"] in ("ただ", "では", "でも", "だが", "それに")], inside

    # 5. Discontinuous pattern & kanji-adjacent 言わば
    pts = matcher.analyze_sentence("長老言わばあの樹は<b>麻薬</b>です", target_expr="麻薬")
    assert [p["expression"] for p in pts] == ["言わば"], pts

    pts = matcher.analyze_sentence("あいつはあまり丈夫じゃないんだよ")
    assert any(p["expression"] == "あまり〜ない" for p in pts), pts

    # 6. Vocab word grammar links (clear grammar words kept, basic nouns like 上 excluded)
    wg = matcher.match_vocab_grammar("に対して")
    assert wg is not None and wg["url"].endswith("en/grammar/nitaishite/")
    assert matcher.match_vocab_grammar("上") is None
    # A word in kanji alone needs the entry's reading, so 風 (かぜ) isn't 〜風 (ふう)
    assert matcher.match_vocab_grammar("風", "かぜ") is None
    assert matcher.match_vocab_grammar("風", "ふう") is not None
    assert matcher.match_vocab_grammar("と比べて", "とくらべて") is not None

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
            {"kind": "vocab", "expr": "人", "primary_reading": "ひと", "level": 1, "kanji": ["人"]},
            {"kind": "vocab", "expr": "見る", "primary_reading": "みる", "level": 1, "kanji": ["見"]},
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

# 9. Grammar points aren't matched inside unrelated words, with and without MeCab
WORD_INDEX = [
    {"expression": e, "levels": ["N3"], "sources": ["dojg", "hjgp", "bunpro"], "summary": f"Meaning of {e}.", "alias": False, "path": f"en/grammar/{i}/"}
    for i, e in enumerate(
        "しか たが最後 ともなく のに って だけ ので ないで なければ のか のだ んだ んだろう だろう てる ている てある ていく てくる "
        "てもらう ていただく ても てもいい とは とか として と思う なら たら みたいだ たい らしい そうだ けれど かな ほど まで がち とく "
        "から んじゃないか 次第で というか てみる たりする せいで の上で "
        "うと思う につれて ところに ことには ものがある にかけて ものなら ておく 得ない ときには というもの に行く".split()
    )
]
next(r for r in WORD_INDEX if r["expression"] == "なければ")["summary"] = "「する」 has the form 「せねば」 in addition to 「しなければ」."

NOT_MATCHED = [
    ("しか", "犬をけしかけるな"), ("しか", "明日もしかすると雨だ"), ("しか", "これもしかして本物？"),
    ("しか", "前から欲しかった本"), ("しか", "彼は走るしかし遅い"), ("しか", "友達に話しかける"),
    ("たが最後", "あんたが最後に来た"), ("ともなく", "責められることもなく帰った"),
    ("のに", "薬品のにおいがする"), ("のに", "そんなものに頼るな"),
    ("って", "船が遠ざかって 消えた"), ("って", "道具を使って 直す"), ("って", "部屋に入って、寝た"),
    ("って", "荷物を背負って歩く"), ("って", "夜になって 帰った"), ("って", "君だって 同じだ"),
    ("だけ", "昨日はどんだけ食べたの"), ("だけ", "寝てるんだけど何か？"),
    ("ので", "うれしいのでありんす"), ("ので", "行ってもいいのですか"), ("ので", "立派なもので驚いた"),
    ("ないで", "まだいただけないですね"), ("ないで", "そこは危ないでしょ"),
    ("んだ", "朝に牛乳を飲んだ。"), ("んだ", "この人は山田さんです"), ("んだ", "まだ行きませんでした"), ("んだ", "君の名前はなんだ？"),
    ("のだ", "この時計は高価なものだ"), ("のか", "ここで泣くものか！"), ("んだろう", "幸せってなんだろう"),
    ("んじゃないか", "大したもんじゃない"),
    ("てる", "庭で野菜を育てる。"), ("てる", "足が痛くて立てない"), ("ている", "来ていただけない？"), ("ている", "見る人なんていないよ"),
    ("てある", "駅前に店ってあるの？"), ("ていく", "花っていっても高い"), ("てくる", "先生にお会いできてよかった"),
    ("ても", "助けてもらおう"), ("ても", "今日はとっても楽しい"), ("てもいい", "これはとてもいい本だ"),
    ("とは", "そんなことは知らない"), ("とは", "さあ あとは任せた"), ("とか", "これで何とかなる"),
    ("として", "家でじっとしていた"), ("と思う", "変なこと思ってるね"),
    ("なら", "気にならない"), ("なら", "我慢ならない"), ("たら", "幸せをもたらす人"), ("たら", "これはあんたらの本だ"),
    ("みたいだ", "これを頼みたい"), ("らしい", "とても素晴らしい朝"), ("そうだ", "猫がかわいそうだ"),
    ("かな", "とても穏やかな 朝"), ("ほど", "私は先ほど着いた"), ("まで", "それはあくまで予想だ"), ("がち", "音がちょっと大きい"),
    ("とく", "矢のごとく"), ("次第で", "ご報告に来た次第です"), ("というか", "彼が来るというから待った"),
    ("として", "平然としている"), ("の上で", "畳の上で寝る"),
    ("うと思う", "明らかに違うと思うよ"), ("につれて", "どこに連れて行くの？"), ("につれて", "保健室につれていきます"),
    ("ところに", "先生のところに来る"), ("ことには", "私の言うことには従って"), ("ものがある", "触れてはいけないものがある"),
    ("にかけて", "砂利をふるいにかけて探す"), ("ものなら", "おいしいものなら何でも"), ("として", "嬉々として話す"),
    ("てみる", "わあ 見て見て"), ("てみる", "眼を使って見ていた"), ("みたいだ", "親の顔が見てみたいよ"),
    ("ておく", "道を空けておくんなさい"), ("得ない", "要領を得ない話"), ("ときには", "償い終えたときには"),
    ("というもの", "済むというものか"),
]
STILL_MATCHED = [
    ("しか", "水しか飲まない"), ("しか", "これしかしない"), ("たが最後", "言ったが最後、戻れない"),
    ("ともなく", "見るともなく外を見た"), ("のに", "知っているのに言わない"), ("のに", "静かなのに眠れない"),
    ("って", "彼女って 元気？"), ("って", "もう行くなって言った"), ("って", "今日は解散って言った"), ("って", "明日は雨だって聞いた"),
    ("って", "どっちかっていうと好きだ"), ("だけ", "水だけ飲む"), ("けれど", "寝てるんだけど何か？"),
    ("ので", "今日は雨なので 休む"), ("ないで", "何も見ないで描く"), ("ないで", "これで言わないですむ"),
    ("んだ", "水を飲むんだ"), ("んだ", "本が好きなんだ"), ("んだ", "そこで何を読んでんだ"), ("のだ", "水を飲むのだ"), ("のか", "本当に行くのか？"),
    ("んだろう", "すぐ分かんだろう"), ("んじゃないか", "勝手に触んじゃねえ"),
    ("てる", "窓から海を見てる。"), ("ている", "空を見ている"), ("ている", "手紙をいただいている"), ("てある", "紙に書いてある"),
    ("ていく", "鳥が飛んでいく"), ("てくる", "雨が降ってくる"), ("てもらう", "助けてもらおう"), ("ていただく", "来ていただけない？"),
    ("ても", "雨が降っても行く"), ("てもいい", "もう帰ってもいいよ"), ("とは", "幸せとは何か"), ("とか", "本とか読む"),
    ("として", "医者として働く"), ("と思う", "明日は雨だと思う"), ("なら", "君なら できる"), ("なら", "お金ならないよ"),
    ("たら", "雨が降ったら帰る"), ("みたいだ", "まるで先生みたい"), ("たい", "旅行を楽しみたい。"), ("らしい", "明日は雨らしい"),
    ("そうだ", "空が暗くなりそうだ"), ("かな", "明日は晴れるかな"), ("ほど", "これほど難しいとは"), ("まで", "今さら言うまでもなかろう"),
    ("がち", "彼は休みがちだ"), ("とく", "もう俺がやっとくから"), ("から", "彼が来るというから待った"), ("次第で", "あなた次第で決まる"),
    ("として", "我々としても困る"),
    ("うと思う", "明日は行こうと思う"), ("につれて", "時間がたつにつれて変わる"), ("にかけて", "夜から朝にかけて降る"),
    ("ものなら", "できるものならやってみろ"), ("ておく", "覚えておくんだ"), ("得ない", "そんなことはあり得ない"),
    ("ときには", "ときには休むのも大事だ"), ("というもの", "この三年というもの、働いた"),
]

with tempfile.TemporaryDirectory(prefix="kukkiri_grammar_test_") as tmp:
    idx_path = Path(tmp) / "grammar_search_en.json"
    idx_path.write_text(json.dumps(WORD_INDEX, ensure_ascii=False), encoding="utf-8")
    modes = [gb.GrammarMatcher(idx_path, use_mecab=False)]
    with_mecab = gb.GrammarMatcher(idx_path)
    if with_mecab.tagger is not None:
        modes.append(with_mecab)
        # MeCab also knows words the rules don't list
        assert with_mecab.analyze_sentence("先生の手ほどきを受けた") == []

    for m in modes:
        for expr, sentence in NOT_MATCHED:
            pts = m.analyze_sentence(sentence)
            assert expr not in [p["expression"] for p in pts], (m.tagger is not None, expr, sentence, pts)
        for expr, sentence in STILL_MATCHED:
            pts = m.analyze_sentence(sentence)
            assert expr in [p["expression"] for p in pts], (m.tagger is not None, expr, sentence, pts)

        # A usage note isn't what なければ means
        pts = m.analyze_sentence("雨が降らなければ行く")
        assert [p["expression"] for p in pts] == ["なければ"], pts
        assert "if not" in pts[0]["gloss"] and "せねば" not in pts[0]["gloss"], pts

        # A repeated point still takes up its place, so だろう doesn't match inside the second んだろう
        pts = m.analyze_sentence("食べるんだろう、飲むんだろう")
        assert [p["expression"] for p in pts] == ["んだろう"], pts

        # Nor in the part of the card's word that doesn't change, though after it is fine
        pts = m.analyze_sentence("いない <b>気のせい</b>かな？", target_expr="気のせい")
        assert "せいで" not in [p["expression"] for p in pts], pts
        pts = m.analyze_sentence("<b>食べて</b>みる", target_expr="食べる")
        assert "てみる" in [p["expression"] for p in pts], pts

    if with_mecab.tagger is not None:
        # MeCab tells where an adverb ends, and when と quotes
        for expr, sentence in [("てみる", "初めて見た"), ("たりする", "ゆったりした"), ("として", "きちんとしてない"), ("として", "必要としている")]:
            assert expr not in [p["expression"] for p in with_mecab.analyze_sentence(sentence)], (expr, sentence)
        # And what kind of word comes before
        for expr, sentence in [("に行く", "学校に行く"), ("に行く", "すぐに行く"), ("として", "逃げようとして転んだ"), ("として", "善意で届けたとしても")]:
            assert expr not in [p["expression"] for p in with_mecab.analyze_sentence(sentence)], (expr, sentence)
        for expr, sentence in [("てみる", "食べてみる"), ("たりする", "行ったりする"), ("に行く", "探しに行く"), ("に行く", "巡回に行く")]:
            assert expr in [p["expression"] for p in with_mecab.analyze_sentence(sentence)], (expr, sentence)
    print(f"Word checks run {'with and without' if len(modes) == 2 else 'only without'} MeCab")

# 10. Optional smoke test against real downloaded Bee's grammar index if present
if gb.DEFAULT_GRAMMAR_INDEX.is_file():
    real_matcher = gb.GrammarMatcher(gb.DEFAULT_GRAMMAR_INDEX, use_mecab=False)
    pts = real_matcher.analyze_sentence("<b>動作</b>にしながら気付き始めていた", target_expr="動作")
    assert [p["expression"] for p in pts] == ["ながら", "始める", "ている"], pts
    assert all(p["url"].startswith("https://bee-san.github.io/bees-ultimate-grammar-dictionary/en/grammar/") for p in pts)

print("ALL GRAMMAR BREAKDOWN TESTS PASSED!")
