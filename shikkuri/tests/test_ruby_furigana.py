from shikkuri.furigana import align, kata_to_hira
from shikkuri.ruby import ruby_html_to_segments, segments_text, slice_segments, to_ruby_html


def test_kata_to_hira():
    assert kata_to_hira("タベル") == "たべる"


def test_align_keeps_okurigana_plain():
    assert align("食べる", "タベル") == [["食", "た"], ["べる", ""]]
    assert align("取り扱い", "トリアツカイ") == [["取", "と"], ["り", ""], ["扱", "あつか"], ["い", ""]]


def test_align_kana_only_word_has_no_reading():
    assert align("ケーキ", "ケーキ") == [["ケーキ", ""]]


def test_ruby_html_round_trip():
    html = '<ruby>正確<rt>せいかく</rt></ruby>な<span class="hl">のに</span>'
    segs = ruby_html_to_segments(html)
    assert segments_text(segs) == "正確なのに"
    assert segs[0] == ["正確", "せいかく"]
    assert "<rt>せいかく</rt>" in to_ruby_html(segs)


def test_slice_segments_drops_a_straddled_reading():
    segs = [["新", "あたら"], ["しい", ""], ["車", "くるま"]]
    assert segments_text(slice_segments(segs, 1, 4)) == "しい車"
    # 新 is cut in half by a slice starting inside it: its reading would be wrong, so it goes.
    assert slice_segments([["日本", "にほん"]], 1, 2) == [["本", ""]]
