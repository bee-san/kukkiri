#!/usr/bin/env python3
"""
Sentence grammar breakdown & Bee's Ultimate Grammar Dictionary linker for Kukkiri.

Analyzes Kukkiri's i+1 example sentences (and grammar-point vocabulary words) against
Bee's Ultimate Grammar Dictionary (https://bee-san.github.io/bees-ultimate-grammar-dictionary/),
producing:
  1. Per-sentence grammar breakdowns (matched span, canonical form, JLPT badge,
     concise 1-line gloss, and direct deep link to the dictionary entry)
  2. Soft JLPT grammar-difficulty scores so `tools/apply_i1_sentences.py` can prefer
     simpler grammar in early levels without sacrificing kanji/vocab i+1 coverage
  3. Clean, inline-styled HTML ready for `kiku_typed`'s `Glossary` field (light/dark
     mode safe, zero notetype schema changes).

Works with Python stdlib alone; optionally uses `fugashi` + `ipadic` if installed.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

GRAMMAR_SITE_BASE = "https://bee-san.github.io/bees-ultimate-grammar-dictionary/"
DEFAULT_GRAMMAR_INDEX = Path(__file__).resolve().parent.parent / "data" / "grammar_search_en.json"

TAG_RE = re.compile(r"<[^>]+>")
BOLD_RE = re.compile(r"<b>(.*?)</b>", re.DOTALL)
KANJI_CHAR_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf々〆ヶヵ]")
KATA_CHAR_RE = re.compile(r"[\u30a1-\u30faー]")
HIRA_RE = re.compile(r"[\u3041-\u3096]+")
JP_WORD_CHAR_RE = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff\u3400-\u4dbf々〆ヶヵ]")
KANJI_WORD_RE = re.compile(r"[一-鿿㐀-䶿々]+")
SENT_END_LOOKAHEAD = r"(?=$|[。、！？!?…‥・\s」』）\)\"'])"

# These match `kana`, then look behind it. Looking behind first would stop `re` searching for the
# kana, and make the rules several times slower.
def _after_te_stem(kana: str) -> str:
    """て and た only follow these kana, a katakana verb (バレて) or a one-kanji verb (見て),
    so never the て of 育てる or なんて, nor the た of もたらす or あんた."""
    return rf"{kana}(?<=[いきぎしじちにびみりえけげせぜてでねへべめれっくうゃァ-ヶー見観視診看来寝着似煮出得経居射]{kana})"


def _after_voiced_stem(kana: str) -> str:
    """で and だ only follow ん (ぶ/む/ぬ verbs) or a ぐ verb's い, never a bare kanji noun,
    nor さん, なんで or お会いできて."""
    return (
        rf"{kana}(?:(?<=ん{kana})(?<![なさゃ]ん{kana})|(?<=[しち]なん{kana})|(?<=[はす]さん{kana})"
        rf"|(?<=[仰扇嗅泳稼急継研貢次削騒塞漕担注繋剥剝脱防凌接なさわそよせぬも]い{kana}))"
    )


def _plain_form_before(kana: str) -> str:
    return (
        rf"(?<=[いぃうえぇェくぐすたつだなぬねぶむる]{kana})(?<![なん]た{kana})(?<![いや]つ{kana})"
        rf"|(?<=[ねえ]ー{kana})"
    )


TE_OR_VOICED_DE = rf"(?:{_after_te_stem('て')}(?<!だって)|{_after_voiced_stem('で')})"
TA_OR_VOICED_DA = rf"(?:{_after_te_stem('た')}|{_after_voiced_stem('だ')})"

# The の or ん of のに, ので, のか, のだ and んだ follows a verb or adjective. After anything else it
# belongs to a noun (薬品のにおい, お客さんです), もの, or a verb (飲んだ, ません).
EXPLANATORY_NO = rf"の(?:{_plain_form_before('の')}|(?<=んの)(?<![さゃ]んの)|(?<=っての))"
# ん also follows shortened verbs (してんだ, すぎんだ, 分かんだ). なん after は, が, を or って is 何.
NOT_WHAT = r"(?<![はがを]なん)(?<!ってなん)"
VERB_N = rf"ん{NOT_WHAT}(?:{_plain_form_before('ん')}|(?<=[あぎけげてでねべめれ]ん)|(?<=[分わ]かん)|(?<=できん))"
EXPLANATORY_N = rf"(?:なん{NOT_WHAT}|{VERB_N}(?<!なん))"

# Kanji whose う, つ or る verb has a って form (使って, 待って, 取って).
TTE_VERB_KANJI = (
    "会合逢遭遇言云思想使遣追買洗歌唄謡笑嗤習倣払祓吸喫問違失喪扱願誓祝救従争奪養補負襲覆蔽拾縫狂酔迷惑戦闘占"
    "舞雇誘飼食喰這沿添伴漂償慕庇纏舐囲匂競賄繕商貰通担構伺窺呪弔損厭嫌潤患煩憂疑嘲整培装叶適狙伝"
    "持待立建起打撃討勝克放保育断絶裁発穿経"
    "取採撮捕獲執盗摂穫乗載入切斬伐帰還返送贈作造創守護走知座坐登上下昇降戻残遺減余割折織売移映写回廻"
    "怒祈祭握眠黙茂滑焦張貼掘彫刈測計量図謀諮触擦摩刷釣吊縛絞搾照渡亘至参詣蹴殴罵練煉塗寄拠頼語遡偏鈍"
    "彩繰操謙括侮司綴葬奉宿実灯湿曇凍散去腐太喋齧弄嬲煽遮限滴巡募探焙炒煎渋甦蘇翻飾祀奢驕訛罹怠掠迫"
    "狩漁潜猛罷振嵌捻捩耽群粘貪集鳴光陥偽詰駆唸行困弱浸治凝配削譲揃破劣誤叱盛殺濁誇騙被奮悟止"
)
# For ていく and てある: not a noun and って (花っていっても, 店ってある).
NOT_NOUN_TTE = rf"(?<![^{TTE_VERB_KANJI}ぁ-んァ-ヶー]って)"
# って after this is a verb's て-form (遠ざかって, 使って) or なくって, not the particle. A kanji noun
# can end in a verb's kanji (解散って), so compounds only count when they're verbs.
TTE_FORM_RE = re.compile(
    r"(?:"
    r"[おがぎごずどまやわ]|(?:の|さ|サ|し)ぼ|サボ|[混交]じ|(?<!な)あ|(?<![いうえくすただとのる])か|[りし]き|[えくめも]ぐ|[なしたぽま]く|[だな]さ"
    r"|[当あわひ]た|(?<![こあひ])と|(?:^|[^ぁ-ん]|[にともてし]|(?<![行書聞泣引置抜働歩動])く|[そこど]う)な|にの|[くかいしら]ば|[かゃや]ぶ"
    r"|[をく今籠こつ]も|[ちしじ]ゃ|によ|[もわくはね計]ら|そろ|[てで]い"
    rf"|(?<![\u4e00-\u9fff々])[{TTE_VERB_KANJI}]|入"
    r"|頑張|強張|見張|背負|出会|似合|間違|目立|旅立|近寄|羽織|名乗|手伝|裏切|流行|見守|見舞"
    r")$"
)
# む verbs, whose たい form ends in みたい (頼みたい, 楽しみたい). 番組 and 先生 are nouns.
MU_VERB_RE = re.compile(
    r"(?:(?<![\u4e00-\u9fff])[頼飲読住休進踏盗挑望産生組積包悩噛刻憎含囲掴拝沈悔励絡縮営歩育澄込摘編病]"
    r"|[楽悲苦親惜]し)$"
)
# After た or だ, って only quotes before one of these. Otherwise it's たって or だって ("even (if)").
QUOTE_NEXT = r"(?=[\s　]*(?:$|[。！？!?…」』)]|(?:そう)?[言思聞書呼教伝考信]|いう|人|感じ|話))"

# Common words with a grammar point's kana inside. A match can't start or end partway through one.
WORD_RE = re.compile(
    r"(?<![こそどと])こと|(?:(?<![ぁ-ん])|(?<=[てたの]))あと|ふるさと|つわもの|(?<![どつ])もの|もん(?=[だでじがをはよ])|ところ|とき(?=って)"
    r"|(?<![ぁ-ん])[こそあど]の|あんた|あなた|申し訳|言い訳|わがまま|気まま|かわいそう|可哀そう|さようなら"
    r"|もしか(?=し|する)|けしか[けら]|(?<![ぁ-ん])たしか|なしか(?=[よ？?])|どんだけ|[くは]だけ(?=[るたて])"
    r"|いただけ(?=[るたてれまず]|な[いか])|いただ[かきくこい]|(?<=[てで])もら[わいうえおっ]"
    r"|(?<![を年歳])とっても|(?:なん|何)と(?:か|しても)|(?:どこ|なん|何)となく|(?:程|ほど)なく(?!て)"
    r"|よりによって|落とし|押さえ|[おさ]さえ(?=[るたて])|さえずり|おのずから|みずから|あくまで"
    r"|先ほど|後ほど|さきほど|のちほど|(?<![ぁ-ん])[よさ]ほど|ようこそ|こそこそ|そこそこ|根こそぎ|さまで(?=す|し)|でたらめ|ぐうたら|ほったらか"
    r"|[はすくめてい]っきり|びっきり|ぽっきり|とか(?=どうかな)"
    r"|(?:や|(?<!か)ら|[静豊確僅微遥厳密愚])かな(?=[\s　])"
)

JLPT_RANK = {"N5": 1, "N4": 2, "N3": 3, "N2": 4, "N1": 5}
JLPT_BADGE_COLORS = {
    "N5": ("#1f7a5c", "rgba(31,122,92,.14)"),
    "N4": ("#2b6cb0", "rgba(43,108,176,.14)"),
    "N3": ("#9c6515", "rgba(180,115,20,.15)"),
    "N2": ("#b8442a", "rgba(184,68,42,.14)"),
    "N1": ("#9b2c63", "rgba(155,44,99,.15)"),
}


def strip_html(s: str) -> str:
    return TAG_RE.sub("", s or "")


def target_spans(sentence_html: str) -> list[tuple[int, int]]:
    """Character spans of <b>...</b> target words inside the plain (tag-stripped) sentence."""
    spans: list[tuple[int, int]] = []
    plain_pos = 0
    cursor = 0
    for m in BOLD_RE.finditer(sentence_html or ""):
        before = strip_html(sentence_html[cursor : m.start()])
        plain_pos += len(before)
        inner = strip_html(m.group(1))
        spans.append((plain_pos, plain_pos + len(inner)))
        plain_pos += len(inner)
        cursor = m.end()
    return spans


def primary_jlpt(levels: list[str] | None, fallback: str = "") -> str:
    """Return the lowest (most introductory) JLPT level for a grammar entry, or `fallback`."""
    if levels:
        valid = [lv for lv in levels if lv in JLPT_RANK]
        if valid:
            return min(valid, key=lambda lv: JLPT_RANK[lv])
    return fallback


def grammar_difficulty(points: list[dict]) -> int:
    """Hardest JLPT difficulty in a sentence's grammar points (1=N5 .. 5=N1, 0=none)."""
    ranks = [JLPT_RANK[p["level"]] for p in points if p.get("level") in JLPT_RANK]
    return max(ranks, default=0)


def clean_summary(summary: str, expression: str = "", max_len: int = 86) -> str:
    """Turn a raw dictionary summary into a crisp, readable 1-line English gloss."""
    s = (summary or "").strip()
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"[\U00010000-\U0010ffff]", "", s).strip()
    s = re.sub(r"^(?:[\*・\-\s]*)(?:(?:Meaning\s*)?\d+[\.\):：]|I+\.|[①-⑩])\s*", "", s)
    s = re.sub(r"^\[When to use it\]\s*", "", s, flags=re.IGNORECASE)
    if s.startswith("Note:"):
        rest = re.sub(r"^Note:[^.。]*[.。]\s*", "", s)
        if len(rest) >= 18:
            s = rest
    s = re.sub(
        r"^[「『\"“〜~]*[^」』\"”]{1,18}[」』\"”]*\s*(?:is|are)\s+"
        r"(?:a\s+)?(?:sentence\s+pattern|grammar\s+pattern|expression|conjunction|particle|auxiliary(?:\s+verb)?|colloquial\s+form)"
        r"\s+(?:used\s+to\s+|that\s+|expressing\s+|indicating\s+|which\s+)?",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"^This\s+(?:sentence\s+pattern|expression|grammar\s+point|form)\s+"
        r"(?:is\s+used\s+(?:when|to)\s+|expresses\s+|indicates\s+|has\s+the\s+meaning\s+of\s+)?",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.split(r"\s*(?:Examples?[:：\s]|［Examples?］|Note:|See also:|Contrast with )", s, maxsplit=1)[0].strip()
    first_sent = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9「\"“(])", s, maxsplit=1)[0].strip()
    if 15 <= len(first_sent) <= max_len:
        s = first_sent
    elif 15 <= len(first_sent) <= max_len + 54 and max_len >= 100:
        s = first_sent
    s = s.rstrip(" ,;:-—–…")
    if len(s) > max_len:
        # Prefer a clean clause break before hard-truncating mid-sentence.
        cut = s[: max_len - 1].rsplit(" ", 1)[0]
        if len(cut) < max_len // 2:
            cut = s[: max_len - 1]
        s = cut.rstrip(" ,;:-—–") + "…"
    return s


# ---- Tier 1: High-precision conjugation-aware core grammar rules ----
# Each entry: (canonical_expression_in_dict, regex_pattern, concise_gloss, flags_dict)
CORE_GRAMMAR_RULES: list[tuple[str, str, str, dict]] = [
    # Obligation / necessity / prohibition / permission
    ("なければならない", r"(?:なければ|なきゃ|なくちゃ)(?:ならない|なりません|ならなかった|いけない|いけません|いけなかった|だめ)", "must / have to", {}),
    ("なくてはいけない", r"なくては(?:いけない|いけません|ならない|なりません)", "must / have to", {}),
    ("なくてもいい", r"なくても(?:いい|よい|かまわない|大丈夫)", "don't have to ~", {}),
    ("てはいけない", TE_OR_VOICED_DE + r"(?:は|も)?(?:いけない|いけません|いけなかった|だめだ|だめよ)", "must not ~", {"after_pred": True}),
    ("ちゃいけない", r"(?:ちゃ|(?<=[んい])じゃ)(?:いけない|いけません|だめ)", "must not ~ (casual)", {"after_pred": True, "fallback_level": "N4"}),
    ("てもいい", TE_OR_VOICED_DE + r"も(?:いい|よい|かまわない|いいですか|いいよ|いいの|いいかな)", "may / it's okay to ~", {"after_pred": True}),
    ("なきゃ", r"なきゃ(?![ぁ-ん])", "have to / gotta ~ (casual なければ)", {"after_pred": True, "fallback_level": "N4"}),
    ("なくちゃ", r"なくちゃ", "have to / gotta ~ (casual なくては)", {"after_pred": True}),
    # Complex predicate constructions (longest first)
    ("わけにはいかない", r"(?:わけ|訳)には(?:いかない|いきません|いかなかった|いかぬ)", "cannot afford to / must not ~", {}),
    ("わけではない", r"(?:わけ|訳)では(?:ない|ありません|なかった)|(?:わけ|訳)じゃ(?:ない|なかった|ねえ)", "it doesn't mean that ~", {}),
    ("わけがない", r"(?:わけ|訳)が(?:ない|ありません|なかった)", "there's no way that ~", {}),
    ("かもしれない", r"かもしれ(?:ない|ません|なかった|ぬ)", "might / maybe ~", {}),
    ("ことができる", r"ことが(?:でき(?:る|た|ない|ます|ました|ません|なかった)|出来(?:る|た|ない))", "can / be able to ~", {}),
    ("ことがある", r"ことが(?:ある|あった|ない|あります|ありません)", "sometimes ~ / have experienced ~", {}),
    ("ことになる", r"ことに(?:なる|なった|なって|なります|なりました|なっている|なってる)", "it turns out / it's decided that ~", {}),
    ("ことにする", r"ことに(?:する|した|して|します|しました|している|してる)", "decide to ~", {}),
    ("ようになる", r"ように(?:なる|なった|なって|なります|なりました|なっている|なってる)", "come to / become able to ~", {}),
    ("ようにする", r"ように(?:する|した|して|します|しました|している|してる)", "make sure to / try to ~", {}),
    ("に違いない", r"に(?:違いない|ちがいない|違いありません)", "must be / no doubt that ~", {}),
    ("に決まっている", r"に(?:決まって(?:いる|いた|る|た)|きまって(?:いる|る))", "bound to / surely ~", {}),
    ("ざるを得ない", r"ざるを(?:得ない|えない|得なかった)", "cannot help but / have no choice but to ~", {}),
    ("にもかかわらず", r"にもかかわらず|にも関わらず", "despite / in spite of ~", {}),
    ("どころではない", r"どころでは(?:ない|なかった|ありません)|どころじゃ(?:ない|なかった|ねえ)", "far from / no time for ~", {}),
    ("どころか", r"どころか", "far from ~; not only ~ but even", {}),
    ("ばかりか", r"ばかりか", "not only ~ but also", {}),
    ("ほうがいい", r"(?:た|ない)ほう(?:がいい|がよい)|(?:た|ない)方(?:がいい|がよい)", "it's better to ~ / should ~", {"after_pred": True}),
    ("と思う", r"と(?<!っと)(?:思う|思った|思って|思います|思いました|思っている|思ってる)", "I think that ~", {"after_pred": True, "fallback_level": "N5"}),
    ("てたまらない", TE_OR_VOICED_DE + r"(?:たまらない|たまらなかった|たまりません|たまらん)", "unbearably / terribly ~", {"after_pred": True}),
    ("てしょうがない", TE_OR_VOICED_DE + r"(?:しょうがない|しかたがない|仕方がない|しようがない)", "can't help / terribly ~", {"after_pred": True}),
    ("てばかりいる", TE_OR_VOICED_DE + r"ばかり(?:いる|いた|いて|る|た)", "do nothing but ~", {"after_pred": True}),
    ("てからでないと", TE_OR_VOICED_DE + r"からで(?:ないと|なければ)", "not until after ~", {"after_pred": True}),
    # Te-form auxiliary verbs (voiced で restricted to verb stems ending in ん/い!)
    ("てしまう", TE_OR_VOICED_DE + r"しま(?:う|った|って|えば|おう|わない|えない|います|いました|いません)", "do completely / regrettably", {"after_pred": True}),
    ("ちゃう", rf"(?:ちゃ|{_after_voiced_stem('じゃ')})(?:う|った|って|えば|おう|わない|えない|います|いました)", "do completely / accidentally (casual てしまう)", {"after_pred": True, "fallback_level": "N4"}),
    ("ている", TE_OR_VOICED_DE + r"(?:い(?:る|た|て|ない|なかった|ます|ました|ません|れば|よう))", "ongoing action or resulting state", {"after_pred": True}),
    ("てる", rf"(?:{_after_te_stem('て')}|{_after_voiced_stem('で')})" + r"(?:る|た|ない|なかった)(?=$|[。、！？!?…\s」』のんだよねかなとが])", "ongoing / resulting state (casual ている)", {"after_pred": True, "fallback_level": "N5"}),
    # Not おくんなさい, “please”
    ("ておく", TE_OR_VOICED_DE + r"お(?:く(?!んな[させ])|いた|いて|けば|こう|かない|ける|きます|きました|きません)", "do ~ in advance / leave as is", {"after_pred": True}),
    ("とく", rf"(?:{_after_te_stem('と')}|{_after_voiced_stem('ど')})(?:く|いた|いて|け|こう|かない)(?=$|[。、！？!?…\sよなのねか])", "do ~ in advance (casual ておく)", {"after_pred": True, "fallback_level": "N4"}),
    # Written in kana. 見 after て is “see”: 見て見て, 使って見ていた
    ("てみる", TE_OR_VOICED_DE + r"み(?:る|た|て|ない|ます|ました|ません|よう|れば|ろ)", "try doing ~ (to see what happens)", {"after_pred": True}),
    ("てくる", TE_OR_VOICED_DE + r"(?:くる|きた|きて|こない|きます|きました|きません|来(?:る|た|て|ない))", "come to ~ / start to ~ / do and come back", {"after_pred": True}),
    ("ていく", TE_OR_VOICED_DE + NOT_NOUN_TTE + r"(?:いく|いった|いって|いかない|いきます|いきました|行(?:く|った|って|かない))", "go on ~ing / continue into the future", {"after_pred": True}),
    ("てある", TE_OR_VOICED_DE + NOT_NOUN_TTE + r"あ(?:る|った|って|ります|りました)", "has been done (and remains in that state)", {"after_pred": True}),
    ("てほしい", TE_OR_VOICED_DE + r"(?:ほしい|ほしかった|ほしくない|欲しい|欲しかった)", "want someone to ~", {"after_pred": True}),
    ("てもらう", TE_OR_VOICED_DE + r"(?:もら(?:う|った|って|える|えた|えない|います|いました|わ|い|え|おう)|貰(?:う|った|って))", "have someone do ~ / receive the favor of ~", {"after_pred": True}),
    ("てくれる", TE_OR_VOICED_DE + r"くれ(?:る|た|て|ない|ます|ました|ませんか|よ|るな)", "someone does ~ (for me / us)", {"after_pred": True}),
    ("てあげる", TE_OR_VOICED_DE + r"あげ(?:る|た|て|ない|ます|ました|よう)", "do ~ for someone", {"after_pred": True}),
    ("ていただく", TE_OR_VOICED_DE + r"(?:いただ(?:く|いた|いて|けます|きます|きました|け(?:ない|る|れば|たら|ません|ました)|き(?=た[いく])|こう)|頂(?:く|いた|いて))", "humbly receive the favor of ~", {"after_pred": True}),
    ("てくださる", TE_OR_VOICED_DE + r"(?:くださ(?:る|った|い|います)|下さ(?:る|った|い))", "please do ~ / kindly do ~ (respectful)", {"after_pred": True}),
    # Explanatory / sentence-ending / rhetorical patterns
    ("んじゃないか", rf"(?:{VERB_N}|ん(?<=[\u4e00-\u9fff]ん)|{EXPLANATORY_NO})じゃ(?:ない|ねえ|ねぇ)(?:か(?!しら|ら|も)|のか)?", "isn't it that ~? / I bet ~", {"after_pred": True, "fallback_level": "N4"}),
    ("じゃないか", r"(?:では|じゃ)(?:ない|ねえ|ねぇ)(?:か(?!しら|ら|も)|の(?![にでだ]))", "isn't it ~? / let's ~", {"after_pred": True}),
    ("んだろう", rf"(?:{EXPLANATORY_N}|{EXPLANATORY_NO})(?:だろう|だろ|でしょう|でしょ)(?:か|ね|な|よ)?", "probably / I suppose ~ (explanatory)", {"after_pred": True}),
    ("のか", EXPLANATORY_NO + r"か(?:な|ね|よ|い)?" + SENT_END_LOOKAHEAD, "is it that ~? (explanatory question)", {"after_pred": True, "fallback_level": "N4"}),
    ("んだ", EXPLANATORY_N + r"(?:だ|です|だった|でした)(?:よ|ね|な|けど|から|が|って)?(?=$|[。、！？!?…\s」』])", "it's that ~ (explanatory のだ)", {"after_pred": True, "fallback_level": "N5"}),
    ("のだ", EXPLANATORY_NO + r"(?:だ|です|だった|でした)(?:よ|ね|な|けど|から|が)?(?=$|[。、！？!?…\s」』])", "it's that ~ (explanatory / emphasis)", {"after_pred": True}),
    ("だろう", r"(?:だろう|でしょう)(?:か|ね|な)?", "probably / I guess ~", {"after_pred": True}),
    ("だろ", r"だろ(?:う|な|っ)?" + SENT_END_LOOKAHEAD, "right? / probably (casual だろう)", {"after_pred": True, "fallback_level": "N5"}),
    ("かな", r"かな[ぁー]?" + SENT_END_LOOKAHEAD, "I wonder ~", {"after_pred": True}),
    ("っけ", r"っけ" + SENT_END_LOOKAHEAD, "was it ~ again? (trying to recall)", {"after_pred": True}),
    # Compound particles & formal connectors
    ("について", r"について(?:は|も|の)?", "about / regarding ~", {"after_pred": True}),
    ("にとって", r"にとって(?:は|も|の)?", "for / to (from someone's perspective)", {"after_pred": True}),
    ("に対して", r"に(?:対して|たいして)(?:は|も|の)?", "toward / against / in contrast to ~", {"after_pred": True}),
    ("によって", r"によって(?:は|も)?|による", "by / depending on / due to ~", {"after_pred": True}),
    # After a noun: 王として, not 逃げようとして or 届けたとしても
    ("として", r"と(?<!っと)して(?:は|も|の)?", "as / in the capacity of ~", {"after_pred": True, "not_quote": True, "after": ("名詞",)}),
    ("にしては", r"にしては", "for ~ / considering that it's ~", {"after_pred": True}),
    ("にしても", r"に(?<!死に)しても", "even if / even considering ~", {"after_pred": True}),
    ("において", r"において(?:は|も)?|における", "in / at / regarding ~ (formal)", {"after_pred": True}),
    ("にわたって", r"にわたって|に渡って|にわたる", "spanning / over (a period or range)", {"after_pred": True}),
    # Not someone taken somewhere: どこに連れて行くの
    ("につれて", r"に(?:つれて|連れて)(?![行来帰戻]|い[かきくけこっ]|き[たてま]|こ[ないよ])", "as ~ progresses, ...", {"after_pred": True}),
    ("にしたがって", r"に(?:したがって|従って)", "in accordance with / as ~", {"after_pred": True}),
    ("を通じて", r"を(?:通じて|通して|つうじて|とおして)", "through / throughout ~", {"after_pred": True}),
    ("をめぐって", r"をめぐって|を巡って", "concerning / over (a dispute or topic)", {"after_pred": True}),
    ("をもとに", r"をもとに|を元に|を基に", "based on ~", {"after_pred": True}),
    ("ために", r"(?:ため|為)に(?:は|も)?", "for the sake of / in order to / because of ~", {"after_pred": True}),
    ("せいで", r"せい(?:で|だ|か|に)", "because of ~ (negative result)", {"after_pred": True}),
    ("おかげで", r"(?:おかげ|お陰)(?:で|だ|さま)", "thanks to ~", {"after_pred": True}),
    ("かわりに", r"(?:かわり|代わり)に", "instead of / in exchange for ~", {"after_pred": True}),
    ("たびに", r"(?:たび|度)に", "every time ~", {"after_pred": True}),
    ("ついでに", r"ついでに", "while at it / on the occasion of ~", {}),
    ("くせに", r"くせに|癖に", "even though ~ (critical / annoyed)", {"after_pred": True}),
    ("わりに", r"(?:(?<![お代変替換終関まか])わり|割)に(?:は)?", "considering ~ / relatively ~", {"after_pred": True}),
    ("とおりに", r"(?:とおり|通り|どおり)に?", "just as / in the way ~", {"after_pred": True}),
    # Modal / evidential / nominalizer patterns
    ("べき", r"(?:す)?べき(?:だ|です|では|じゃ|かな|か|な|の)?", "should / ought to ~", {"after_pred": True}),
    ("はず", r"(?:はず(?![かしすむみれるっい])|筈)(?:だ|です|だった|がない|はない|なのに|よ|さ|ね|の)?", "should be / expected to ~", {"after_pred": True}),
    ("わけ", r"(?:わけ|訳)(?:だ|です|だった|か|ね|よ|さ|じゃ|では|が|も|には)", "reason / that's why / it means that ~", {"after_pred": True}),
    ("つもり", r"つもり(?:だ|です|だった|で|は|の|か)?", "intend to / plan to ~", {"after_pred": True}),
    ("まま", r"まま(?:で|に|だ|の|じゃ)?", "as it is / leaving ~ unchanged", {"after_pred": True}),
    ("みたいだ", r"みたい(?:だ|です|だった|な|に|ね|よ)?", "looks like / seems like ~ (casual ようだ)", {"after_pred": True, "not_mu_verb": True}),
    ("ようだ", r"よう(?:だ|です|だった|でした|な|に)", "seems like / as if / in order to ~", {"after_pred": True}),
    ("らしい", r"らし(?:い|かった|く|くて|さ)", "seems like / I heard / typical of ~", {"after_pred": True, "not_adj_rashii": True}),
    ("そうだ", r"(?<=[ぁ-ん\u4e00-\u9fff])そう(?:だ|です|だった|な|に|ね|よ)", "looks like ~ / I heard that ~", {"after_pred": True}),
    # Clauses, conditionals, simultaneous actions, lists
    ("たりする", TA_OR_VOICED_DA + r"り(?:する|した|して|します|しました|しない|できる)", "do things like ~ (non-exhaustive actions)", {"after_pred": True}),
    ("ながら", r"ながら(?:も|に)?", "while ~ing; although ~", {"after_pred": True}),
    ("つつある", r"つつあ(?:る|った|ります)", "in the process of ~ing", {"after_pred": True}),
    ("つつ", r"つつ(?:も)?", "while ~ing / although ~ (formal)", {"after_pred": True}),
    ("ものの", r"ものの", "although / even though ~", {"after_pred": True}),
    # After a potential or volitional verb: できるものなら, しようものなら. Not おいしいものなら.
    ("ものなら", r"(?<=[るう])ものなら", "if ~ (hypothetical / challenging)", {"after_pred": True}),
    ("ものを", r"ものを", "even though ~ (regret / dissatisfaction)", {"after_pred": True}),
    ("からには", r"からには", "now that / since ~", {"after_pred": True}),
    ("きり", r"っきり|きり(?:だ|で|な)", "only ~ / ever since ~", {"after_pred": True}),
    ("ばかり", r"(?:ばっかり|ばかり)(?:だ|で|に|の|いる|してる)?", "only / nothing but / just did ~", {"after_pred": True}),
    ("くらい", r"(?:くらい|ぐらい)(?:だ|で|の|は|なら|しか)?", "about / approximately / to the extent of ~", {"after_pred": True}),
    ("ほど", r"ほど(?:の|では|じゃ|ない|でも)?", "to the extent of / as much as ~", {"after_pred": True}),
    ("だけ", r"だけ(?!ど|れど)(?:で|に|の|は|も|だ|じゃ|しか)?", "only / just / as much as ~", {"after_pred": True}),
    ("しか", r"しか(?!った|ろう|け|か[かりるっ]|た[がなの]|し(?!な[いか]|て|た|ませ))", "only / nothing but ~ (with negative verb)", {"after_pred": True}),
    ("さえ", r"さえ(?:も)?", "even ~ (emphatic)", {"after_pred": True}),
    ("こそ", r"こそ", "precisely / indeed (strong emphasis)", {"after_pred": True}),
    ("まで", r"までに?", "until / up to / even ~", {"after_pred": True, "in_set_phrases": True}),
    ("など", r"など(?:と|の|は|も|に)?|なんか|なんて", "such as / things like ~", {"after_pred": True}),
    ("とか", r"と(?<!っと)か(?:いう|で)?", "things like ~ and ~", {"after_pred": True}),
    ("とは", r"と(?<!っと)は", "what is called ~ / (defining or reacting to ~)", {"after_pred": True}),
    ("って", r"って(?:こと|いう|の|やつ|(?<![ただ]って)(?![ぁ-ん])|" + QUOTE_NEXT + ")", "quoting / topic marker (casual という / と / は)", {"after_pred": True, "not_te_form": True}),
    ("のに", EXPLANATORY_NO + r"に", "even though / despite / in order to ~", {"after_pred": True}),
    ("ので", EXPLANATORY_NO + r"で(?!す|し[たてょ]|は|あ[るりっろれ]|ござ)", "because / so ~ (softer than から)", {"after_pred": True}),
    ("から", r"から(?:な|ね|よ|さ|こそ|って|だ)?(?=$|[。、！？!?…\s」』]|[^\u3041-\u3096])", "because / from / after ~", {"after_pred": True, "not_dakara_start": True}),
    ("けれど", r"けれど(?:も)?|けど(?:も)?", "but / although ~", {"after_pred": True}),
    ("ても", TE_OR_VOICED_DE + r"も(?![うっ])", "even if / even though ~", {"after_pred": True}),
    ("なら", r"(?<=[ぁ-ん\u4e00-\u9fff])(?:(?<![ぁ-ん他慢断])|(?=なら(?!な(?:い|か[っろ]|く|けれ|きゃ))))なら(?!ね[えぇェば]|ぬ|ん|ず(?!っ|いぶ)|ざ[るら]|れ[るたてばまな])(?:ば)?", "if (it's the case that) ~", {"after_pred": True, "not_sayonara": True}),
    ("たら", TA_OR_VOICED_DA + r"ら(?=$|[。、！？!?…\s」』]|[^しれり])", "if / when ~", {"after_pred": True}),
    ("ずに", r"ずに(?:は)?", "without doing ~", {"after_pred": True}),
    ("なければ", r"なければ", "if not ~ / unless ~; ending a sentence, must ~", {}),
    ("ないで", r"ないで(?!す(?![むまみん])|し[たょ])(?:ください|くれ|ね|よ)?", "without doing ~ / please don't ~", {"after_pred": True}),
    # Verb-stem suffixes (stop before て when followed by an auxiliary verb like ている so both can show!)
    ("始める", r"(?<=[いきぎしじちびみにりえけげせぜてでねへべめれ])(?:始|はじ)め(?:る|た|ない|ます|ました|(?=[てで](?:い|しま|く|い|お|み))|て)", "begin / start to ~", {"after_pred": True}),
    ("すぎる", r"(?<=[ぁ-ん\u4e00-\u9fff])(?:すぎ|過ぎ)(?:る|た|て|ない|ます|ました)", "too much / excessively ~", {"after_pred": True}),
    ("やすい", r"(?<=[いきぎしじちびみにりえけげせぜてでねへべめれ])やす(?:い|かった|く|くて)", "easy to ~ / tend to ~", {"after_pred": True}),
    ("にくい", r"(?<=[いきぎしじちびみにりえけげせぜてでねへべめれ])にく(?:い|かった|く|くて)", "hard / difficult to ~", {"after_pred": True}),
    ("かねない", r"(?<=[いきぎしじちびみにりえけげせぜてでねへべめれ])かねない", "might / could possibly ~ (undesirable)", {"after_pred": True}),
    ("かねる", r"(?<=[いきぎしじちびみにりえけげせぜてでねへべめれ])かね(?:る|ます|ました|て)", "unable to / find it hard to ~", {"after_pred": True}),
    ("がち", r"(?<=[ぁ-ん\u4e00-\u9fff])がち(?:だ|な|に|の)?", "tend to / prone to ~", {"after_pred": True}),
    ("だらけ", r"(?<=[ぁ-ん\u4e00-\u9fff])だらけ", "full of / covered in ~ (negative)", {"after_pred": True}),
    ("っぱなし", r"(?<=[ぁ-ん\u4e00-\u9fff])っぱなし", "left ~ing / left in a state of ~", {"after_pred": True}),
    ("っぽい", r"(?<=[ぁ-ん\u4e00-\u9fff])っぽ(?:い|かった|く|くて)", "-ish / seeming like ~", {"after_pred": True}),
    ("たい", r"(?<=[いきぎしじちびみにり])た(?:い|かった|くない|くなかった|くて)(?=$|[。、！？!?…\s」』のんだよねかなと])", "want to ~", {"after_pred": True, "not_mitai": True}),
    ("あげく", r"(?:あげく|挙げ句|挙句)(?:に|の果て)?", "in the end / after all that ~ (bad result)", {"allow_kanji_left": True}),
    ("言わば", r"(?:言わば|いわば)", "so to speak / as it were", {"allow_kanji_left": True, "fallback_level": "N2"}),
]

# Everyday adverbs / common verbs / overly generic frames excluded from Tier 2 auto-matching
TIER2_BLOCKLIST = {
    "こと", "もの", "ひと", "とき", "ところ", "よう", "ほう", "ため", "あいだ", "うち",
    "うえ", "まえ", "あと", "なか", "すき", "できる", "ある", "いる", "する", "なる",
    "くる", "いく", "みる", "おく", "しまう", "ほしい", "もらう", "くれる", "あげる",
    "すぎる", "やすい", "にくい", "おわる", "だす", "あう", "きる", "ぬく", "こむ",
    "なおす", "つづける", "はじめる", "終わる", "出す", "合う", "切る", "抜く", "込む",
    "直す", "続ける", "始める", "上げる", "上がる", "回る", "願う", "好き", "一番", "以前",
    "結果", "場合", "普通", "特に", "本当", "多分", "結構", "全然", "少し", "もっと",
    "もう", "まだ", "また", "すぐ", "ずっと", "とても", "かなり", "やはり", "やっぱり",
    "なぜ", "どう", "なに", "なん", "だれ", "いつ", "どこ", "これ", "それ", "あれ",
    "どれ", "この", "その", "あの", "どの", "ここ", "そこ", "あそこ", "こう", "そう",
    "ああ", "でも", "ただ", "もし", "たとえ", "あるいは", "しかし", "それで", "そして",
    "だから", "けれど", "けれども", "けど", "のに", "ので", "から", "まで", "だけ",
    "しか", "ばかり", "くらい", "ぐらい", "ほど", "など", "とか", "とは", "って",
    "なら", "たら", "ても", "ながら", "つつ", "きり", "さえ", "こそ", "まま", "わけ",
    "はず", "べき", "つもり", "らしい", "そうだ", "ようだ", "みたい", "だろう", "だろ",
    "でしょう", "でしょ", "かな", "のか", "んだ", "のだ", "ない", "たい", "られる",
    "させる", "です", "ます", "だ", "た", "て", "ば", "か", "が", "は", "を", "に",
    "で", "へ", "と", "も", "の", "や", "よ", "ね", "な", "わ", "さ", "ぞ", "ぜ",
    "っけ", "け", "ぬ", "ず", "お", "ご", "つ", "上", "下", "中", "前", "後", "間",
    "方", "目", "際", "点", "並み", "通り", "以上", "以下", "以外", "得る", "別に",
    "一旦", "なり", "やら", "あまり", "あまりにも", "ように", "ている", "てしまう",
    "ちゃう", "じゃう", "てる", "とく", "なきゃ", "なくちゃ", "てみる", "ておく",
    "てくる", "ていく", "てある", "てほしい", "てもらう", "てくれる", "てあげる",
    "てもいい", "てはいけない", "ちゃいけない", "なくてもいい", "なければならない",
    "なくてはいけない", "かもしれない", "ことができる", "ことがある", "ことになる",
    "ことにする", "ようになる", "ようにする", "に違いない", "に決まっている",
    "ざるを得ない", "にもかかわらず", "どころではない", "どころか", "ばかりか",
    "てたまらない", "てしょうがない", "てばかりいる", "てからでないと", "んじゃないか",
    "じゃないか", "んだろう", "について", "にとって", "に対して", "によって", "として",
    "にしては", "にしても", "において", "にわたって", "につれて", "にしたがって",
    "を通じて", "をめぐって", "をもとに", "ために", "せいで", "おかげで", "かわりに",
    "たびに", "ついでに", "くせに", "わりに", "とおりに", "たりする", "ものの",
    "ものなら", "ものを", "からには", "ずに", "ないで", "かねない", "かねる", "がち",
    "だらけ", "っぱなし", "っぽい", "あげく", "言わば", "わけにはいかない",
    "わけではない", "わけがない", "みたいだ", "つつある", "ていただく", "てくださる",
    "ていた", "ほうがいい", "と思う",
    # Common everyday adverbs, polite endings, and basic verbs (too noisy as Tier 2 literals)
    "ちょっと", "ちゃんと", "もちろん", "まったく", "全く", "なかなか", "あんまり",
    "なるほど", "見える", "聞こえる", "じゃない", "ではない", "ではありません",
    "ください", "ございます", "ましょう", "ましょうか", "ませんか", "ようなら",
    "だったら", "なくなる", "ないかな", "いじょう", "もっとも", "いったん",
    "なんとか", "どうにか", "なんだか", "いう", "言う", "思う", "知る", "見る", "聞く",
    "話す", "行く", "来る", "取る", "作る", "使う", "持つ", "待つ", "立つ", "入る",
    "出る", "書く", "読む", "食べる", "飲む", "死ぬ", "生きる", "強い", "弱い",
    "大きい", "小さい", "多い", "少ない", "良い", "いい", "悪い", "高い", "安い",
    "新しい", "古い", "長い", "短い", "早い", "遅い", "近い", "遠い", "同じ", "違う",
    "必要", "大切", "大事", "大丈夫", "無理", "当然", "絶対", "確か", "実際", "実は",
    "結局", "つまり", "要するに", "例えば", "たとえば", "むしろ", "かえって",
    "せっかく", "わざわざ", "ますます", "いよいよ", "とうとう", "ついに", "やっと",
    "ようやく", "たちまち", "いきなり", "突然", "偶然", "必ず", "きっと", "たぶん",
    "おそらく", "まさか", "まるで", "あたかも", "ほとんど", "だいたい", "およそ",
    "ちょうど", "ぴったり", "たった", "ほんの", "せいぜい", "少なくとも", "少なくても",
    "何しろ", "とにかく", "ともかく", "いずれ", "そもそも", "ちなみに", "ところで",
    "さて", "では", "じゃあ", "それでは", "ところが", "しかしながら", "それなのに",
    "それでも", "したがって", "ゆえに", "すなわち", "なお", "さらに", "しかも",
    "おまけに", "その上", "それに", "または", "もしくは", "それとも",
    # Overly broad discontinuous or sub-string frames
    "のは〜だ", "なら〜で", "ものだ", "ことだ", "という", "といった", "てから",
    "ながらにして", "についての", "としたら", "とすれば", "としても", "にとっての",
    "としての", "における", "による", "にわたる", "を通して",
    # Mostly “on top of”, not “in terms of”: 畳の上で
    "の上で",
    # Mostly a plain word and a particle, not the grammar point: 先生のところに来る, 言うことには従う,
    # 太ももに当たって, 関東には当たらない, タクシーにしたらどう, なんでもない, 爆発によるものではない,
    # 触れてはいけないものがある, 探すことから始める, 仕事ってことだろう
    "ところに", "ことには", "に当たって", "には当たらない", "にしたら", "なんでも", "ものではない", "ものがある",
    "ことから", "ことだろう",
}

# Tier 2 points that follow one kind of word: 探しに行く and 巡回に行く, not 学校に行く
TIER2_FLAGS = {"に行く": {"after": ("動詞", "名詞,サ変接続")}}

# I-adjectives ending in らしい that are ordinary adjectives, not grammar suffix らしい
ADJ_RASHII_STEMS = ("すば", "めず", "あた", "いや", "かわい", "みすぼ", "ばか", "くだ", "いや", "素晴", "誇", "愛", "憎た")

# Vocab words in Kukkiri that are NOT primarily standalone grammar points (basic nouns/verbs)
VOCAB_GRAMMAR_EXCLUDE = {
    "上", "下", "中", "前", "後", "間", "方", "目", "際", "点",
    "抜く", "続ける", "出す", "込む", "合う", "始める", "直す", "終わる",
    "上げる", "切る", "回る", "願う", "好き", "得る", "尽くす",
    "場合", "結果", "一番", "以前", "一旦", "並み", "通り", "別に",
}


@dataclass(frozen=True)
class _CompiledRule:
    expression: str
    regex: re.Pattern[str]
    gloss: str
    level: str
    url: str
    sources: int
    tier: int
    flags: dict
    literal: str = ""


def _tier2_pattern(expr: str) -> str:
    """The literal `expr`, with the same left side as the rules above when it continues a verb or
    adjective. It can't end partway through です or から."""
    first = re.escape(expr[0])
    if re.match(r"て(?!っ)|た(?:が|とこ|もの|こと|とた|ばか|ら|拍子|ため|つも|はず|まで|分)", expr):
        first = _after_te_stem(first)
    elif re.match(r"の(?:だ|では)", expr):
        first = rf"の(?:{_plain_form_before('の')}|(?<=んの))"
    elif re.match(r"ん(?:だ|じゃ)", expr):
        first = VERB_N
    elif expr.startswith("うと"):
        # A volitional う: 行こうと思う, not 違うと思う or だろうと
        first = r"う(?<=[おこごそぞとどのほぼぽもよろょ]う)(?<!だろう)(?<!でしょう)"
    return first + re.escape(expr[1:]) + {"で": r"(?!す|しょ|した)", "か": r"(?!ら)"}.get(expr[-1], "")


def _try_load_fugashi():
    """Optionally load fugashi + ipadic for morpheme boundary verification."""
    try:
        import fugashi  # type: ignore
        import ipadic  # type: ignore

        return fugashi.GenericTagger(ipadic.MECAB_ARGS)
    except Exception:
        return None


def _morpheme_spans(tagger, text: str) -> list[tuple[int, int, str]] | None:
    """Where each word MeCab knows starts and ends, and its part of speech, such as 助詞,格助詞,引用."""
    if tagger is None:
        return None
    spans: list[tuple[int, int, str]] = []
    pos = 0
    for tok in tagger(text):
        surf = tok.surface
        idx = text.find(surf, pos)
        if idx < 0:
            continue
        pos = idx + len(surf)
        # An unknown word is often a whole run of casual speech, so its edges mean nothing
        if not tok.is_unk:
            spans.append((idx, pos, ",".join(tok.feature[:3])))
    return spans


class GrammarMatcher:
    """Matches Japanese sentences against Bee's Ultimate Grammar Dictionary."""

    def __init__(
        self,
        index_path: Path = DEFAULT_GRAMMAR_INDEX,
        site_base: str = GRAMMAR_SITE_BASE,
        use_mecab: bool = True,
    ) -> None:
        self.site_base = site_base.rstrip("/") + "/"
        raw = json.loads(Path(index_path).read_text(encoding="utf-8"))
        self.by_expr: dict[str, dict] = {}
        self.canonical: list[dict] = []
        for rec in raw:
            expr = rec.get("expression", "").strip()
            if not expr:
                continue
            prev = self.by_expr.get(expr)
            if prev is None or (prev.get("alias") and not rec.get("alias")) or (
                bool(prev.get("alias")) == bool(rec.get("alias"))
                and len(rec.get("sources", [])) > len(prev.get("sources", []))
            ):
                self.by_expr[expr] = rec
            if not rec.get("alias"):
                self.canonical.append(rec)

        self.tagger = _try_load_fugashi() if use_mecab else None
        self.rules: list[_CompiledRule] = []
        self._regex_rules: list[_CompiledRule] = []
        self._tier2_literal_by_first: dict[str, list[_CompiledRule]] = defaultdict(list)
        self._build_rules()

    def _entry_url(self, rec: dict) -> str:
        return self.site_base + rec["path"].lstrip("/")

    def _build_rules(self) -> None:
        covered_paths: set[str] = set()

        # Tier 1: curated conjugation-aware rules bound to real dictionary entries
        for expr, pat, gloss, flags in CORE_GRAMMAR_RULES:
            rec = self.by_expr.get(expr)
            if rec is None:
                continue
            covered_paths.add(rec["path"])
            rule = _CompiledRule(
                expression=rec["expression"],
                regex=re.compile(pat),
                gloss=gloss,
                level=primary_jlpt(rec.get("levels"), fallback=flags.get("fallback_level", "")),
                url=self._entry_url(rec),
                sources=len(rec.get("sources", [])),
                tier=1,
                flags=flags,
            )
            self.rules.append(rule)
            self._regex_rules.append(rule)

        # Tier 2: broad multi-source patterns directly from Bee's Ultimate Grammar Dictionary
        seen_exprs: set[str] = {r.expression for r in self.rules}
        for rec in self.canonical:
            expr = rec["expression"].strip()
            srcs = len(rec.get("sources", []))
            if srcs < 3 or expr in seen_exprs or expr in TIER2_BLOCKLIST:
                continue
            if rec["path"] in covered_paths:
                continue
            if re.search(r"[A-Za-z（）()・/]", expr):
                continue

            # Discontinuous patterns like "さえ 〜ば", "ば〜ほど", "あまり〜ない"
            if "〜" in expr or "~" in expr or "・・・" in expr:
                parts = [p.strip() for p in re.split(r"[〜~]|・・・", expr) if p.strip()]
                if len(parts) != 2 or min(len(p) for p in parts) < 2 or sum(len(p) for p in parts) < 4:
                    continue
                pat = re.escape(parts[0]) + r"[^。、！？!?]{2,12}" + re.escape(parts[1])
                gloss = clean_summary(rec.get("summary", ""), expr, max_len=140)
                if not gloss:
                    continue
                seen_exprs.add(expr)
                rule = _CompiledRule(
                    expression=expr,
                    regex=re.compile(pat),
                    gloss=gloss,
                    level=primary_jlpt(rec.get("levels")),
                    url=self._entry_url(rec),
                    sources=srcs,
                    tier=2,
                    flags={"discontinuous": True},
                )
                self.rules.append(rule)
                self._regex_rules.append(rule)
                continue

            # Contiguous literal pattern: >= 3 chars with kanji, or >= 4 kana chars
            clean_expr = re.sub(r"\s+", "", expr)
            has_kanji = bool(KANJI_CHAR_RE.search(clean_expr))
            if len(clean_expr) < 3 or (not has_kanji and len(clean_expr) < 4):
                continue
            if clean_expr in TIER2_BLOCKLIST:
                continue
            gloss = clean_summary(rec.get("summary", ""), clean_expr)
            if not gloss:
                continue
            seen_exprs.add(clean_expr)
            rule = _CompiledRule(
                expression=clean_expr,
                regex=re.compile(_tier2_pattern(clean_expr)),
                gloss=gloss,
                level=primary_jlpt(rec.get("levels")),
                url=self._entry_url(rec),
                sources=srcs,
                tier=2,
                flags=TIER2_FLAGS.get(clean_expr, {}),
                literal=clean_expr,
            )
            self.rules.append(rule)
            self._tier2_literal_by_first[clean_expr[0]].append(rule)

    def _valid_boundaries(
        self,
        text: str,
        start: int,
        end: int,
        rule: _CompiledRule,
        t_spans: list[tuple[int, int]],
        word_spans: list[tuple[int, int]],
        mecab_spans: list[tuple[int, int, str]] | None,
        stems: list[tuple[int, int]] = (),
    ) -> bool:
        surf = text[start:end]
        prev_ch = text[start - 1] if start > 0 else ""
        next_ch = text[end] if end < len(text) else ""

        # Never start or end partway through a kana syllable (にゃ) or a common word (もしかして)
        if next_ch and next_ch in "ゃゅょャュョ":
            return False
        if any(ws < start < we or ws < end < we for ws, we in word_spans):
            return False

        # Never start or end strictly inside a katakana word
        if prev_ch and KATA_CHAR_RE.match(prev_ch) and KATA_CHAR_RE.match(surf[0]):
            return False
        if next_ch and KATA_CHAR_RE.match(next_ch) and KATA_CHAR_RE.match(surf[-1]):
            return False

        # Never split a contiguous kanji compound (unless rule explicitly allows kanji on left)
        if not rule.flags.get("allow_kanji_left"):
            if prev_ch and KANJI_CHAR_RE.match(prev_ch) and KANJI_CHAR_RE.match(surf[0]):
                return False
        if next_ch and KANJI_CHAR_RE.match(next_ch) and KANJI_CHAR_RE.match(surf[-1]):
            return False

        # Don't match strictly inside a target <b>...</b> word's stem
        for ts, te in t_spans:
            if start >= ts and end <= te:
                if start == ts or end < te:
                    return False
        # Nor start partway through the part of the card's word that doesn't change: せい in 気のせいかな
        if any(ss < start < se for ss, se in stems):
            return False

        if rule.flags.get("after_pred"):
            if not prev_ch or not JP_WORD_CHAR_RE.match(prev_ch):
                return False

        # Guard: みたい ("looks like") vs verb + たい
        if rule.flags.get("not_mitai") and start >= 1 and text[start - 1] == "み":
            if start < 2 or not (KANJI_CHAR_RE.match(text[start - 2]) or MU_VERB_RE.search(text[: start - 1])):
                return False
        if rule.flags.get("not_mu_verb") and MU_VERB_RE.search(text[:start]):
            return False

        # Guard: って after a verb stem is its て-form
        if rule.flags.get("not_te_form") and surf == "って" and TTE_FORM_RE.search(text[:start]):
            return False

        # Guard: i-adjectives ending in らしい (すばらしい, めずらしい, あたらしい, etc.)
        if rule.flags.get("not_adj_rashii"):
            prefix = text[max(0, start - 3) : start]
            if any(prefix.endswith(stem) for stem in ADJ_RASHII_STEMS):
                return False

        # Guard: sentence-initial だから ("so / therefore") isn't clause-final 〜から
        if rule.flags.get("not_dakara_start"):
            if start == 1 and text[0] == "だ":
                return False
            if start >= 2 and text[start - 1] == "だ" and text[start - 2] in "。、！？!?… \t\n　「『":
                return False

        # Guard: さよなら / さようなら vs conditional なら
        if rule.flags.get("not_sayonara"):
            prefix = text[max(0, start - 3) : start]
            if prefix.endswith("さよ") or prefix.endswith("さよう"):
                return False

        # Common lexical false-positive guards
        if rule.expression == "ほど" and text[max(0, start - 2) : start] == "なる":
            return False
        if rule.expression == "を始め" and next_ch in ("る", "た", "て", "な", "よ", "ま"):
            return False
        if rule.expression == "なら" and prev_ch in ("か", "す", "い") and next_ch in ("ず", "べ", "ぶ"):
            return False
        if rule.expression == "から" and text[max(0, start - 2) : end + 1].startswith("わから"):
            return False
        if rule.expression == "ても" and (prev_ch == "と" or text[max(0, start - 2) : start] == "とん"):
            return False
        if rule.expression == "だけ" and text[max(0, start - 2) : end].endswith("いただけ"):
            return False
        if rule.expression == "として" and (prev_ch == "然" or prev_ch == "々" and not text[:start].endswith(("我々", "人々"))):
            # 平然として and 嬉々として are how 平然 and 嬉々 are said as adverbs, not “as 平然”. 我々として is “as us”.
            return False
        if rule.expression == "にかけて" and "から" not in text[:start]:
            # Over a time or place runs from one to another (夜から朝にかけて), not ふるいにかけて
            return False
        if rule.expression == "得ない" and prev_ch not in "いきぎしじちにびみりえけげせぜてでねへべめれ":
            # It follows a verb's stem (あり得ない). 要領を得ない is the verb 得る.
            return False
        if rule.expression == "ときには" and prev_ch and JP_WORD_CHAR_RE.match(prev_ch):
            # “At times” starts a clause. After a word it's “when”: 終えたときには
            return False
        if rule.expression == "というもの" and next_ch in "だでかじ":
            # That's というものだ, “that's what ~ is”: 済むというものか
            return False
        if rule.expression == "みたいだ" and prev_ch in "てで":
            # 見てみたい is てみる and たい
            return False
        if rule.expression == "ことなく" and next_ch == "て":
            # 大したことなくて -> ない te-form, not N2 ことなく ("without ~ing")
            return False

        # Optional MeCab check for short (<=2 char) kana patterns inside one word. Matches that cross
        # words are left alone, because MeCab splits casual speech wrongly (やっと|くから for やっとくから)
        if mecab_spans is not None and len(surf) <= 2 and HIRA_RE.fullmatch(surf):
            if not rule.flags.get("in_set_phrases") and any(ms < start and end < me for ms, me, _ in mecab_spans):
                return False
        if mecab_spans is not None:
            # A て-, で- or た- form never starts partway through an adverb (初めて見た, ゆったりした), nor does
            # として (きちんとして). とく can: MeCab reads やっとくから as やっと and くから.
            if (surf[0] in "てでた" or rule.expression == "として") and any(ms < start < me and part.startswith("副詞") for ms, me, part in mecab_spans):
                return False
            # A quoting と isn't として: 必要としている, 行おうとしてる
            if rule.flags.get("not_quote") and any(ms == start and part.endswith("引用") for ms, _, part in mecab_spans):
                return False
            # The word before is the kind the point follows, if MeCab knows it
            if rule.flags.get("after"):
                before = [part for _, me, part in mecab_spans if me == start]
                if any(ms < start < me for ms, me, _ in mecab_spans) or (before and not before[-1].startswith(rule.flags["after"])):
                    return False

        return True

    def analyze_sentence(
        self,
        sentence_html: str,
        target_expr: str = "",
        max_points: int = 5,
    ) -> list[dict]:
        """Return ordered, non-overlapping grammar points found in `sentence_html`."""
        plain = strip_html(sentence_html)
        if not plain.strip():
            return []
        t_spans = target_spans(sentence_html)
        stems = [(ts, ts + len(os.path.commonprefix([plain[ts:te], target_expr]))) for ts, te in t_spans] if target_expr else []
        word_spans = [m.span() for m in WORD_RE.finditer(plain)]
        mecab_spans = _morpheme_spans(self.tagger, plain)

        raw_hits: list[tuple[int, int, _CompiledRule]] = []

        # 1. Regex rules (Tier 1 + discontinuous Tier 2)
        for rule in self._regex_rules:
            for m in rule.regex.finditer(plain):
                s, e = m.start(), m.end()
                if e > s and self._valid_boundaries(plain, s, e, rule, t_spans, word_spans, mecab_spans, stems):
                    raw_hits.append((s, e, rule))

        # 2. Fast first-char-indexed literal Tier 2 scan
        checked_chars: set[str] = set()
        for ch in plain:
            if ch in checked_chars:
                continue
            checked_chars.add(ch)
            bucket = self._tier2_literal_by_first.get(ch)
            if not bucket:
                continue
            for rule in bucket:
                lit = rule.literal
                start = plain.find(lit)
                while start >= 0:
                    end = start + len(lit)
                    if rule.regex.match(plain, start) and self._valid_boundaries(
                        plain, start, end, rule, t_spans, word_spans, mecab_spans, stems
                    ):
                        raw_hits.append((start, end, rule))
                    start = plain.find(lit, start + 1)

        if not raw_hits:
            return []

        def hit_priority(item: tuple[int, int, _CompiledRule]) -> tuple:
            s, e, r = item
            eff_len = len(r.expression) if r.flags.get("discontinuous") else (e - s)
            return (-eff_len, r.tier, -r.sources, s)

        raw_hits.sort(key=hit_priority)

        chosen: list[tuple[int, int, _CompiledRule]] = []
        occupied: list[tuple[int, int]] = []
        seen_urls: set[str] = set()

        for s, e, r in raw_hits:
            if any(s < oe and os < e for os, oe in occupied):
                continue
            # A point that's already listed still takes up its place, so nothing shorter matches inside it
            occupied.append((s, e))
            if r.url in seen_urls:
                continue
            chosen.append((s, e, r))
            seen_urls.add(r.url)

        if len(chosen) > max_points:
            chosen.sort(key=lambda x: (-(x[1] - x[0]), -JLPT_RANK.get(x[2].level, 0), -x[2].sources))
            chosen = chosen[:max_points]

        # Reading order (left -> right across the sentence)
        chosen.sort(key=lambda x: x[0])

        return [
            {
                "surface": plain[s:e],
                "expression": r.expression,
                "level": r.level,
                "gloss": r.gloss,
                "url": r.url,
                "start": s,
                "end": e,
            }
            for s, e, r in chosen
        ]

    def match_vocab_grammar(self, expr: str, reading: str = "") -> dict | None:
        """If a vocab word itself is a clear grammar expression in Bee's dictionary, return its metadata."""
        if not expr or expr in VOCAB_GRAMMAR_EXCLUDE:
            return None
        rec = self.by_expr.get(expr)
        if rec is None or rec.get("alias"):
            return None
        # A word in kanji alone needs the entry's reading: 風 (かぜ) isn't 〜風 (ふう)
        readings = {r.strip("～〜~ ") for r in re.split(r"[·・]", rec.get("reading") or "")}
        if reading and rec.get("reading") and KANJI_WORD_RE.fullmatch(expr) and reading not in readings:
            return None
        if len(rec.get("sources", [])) < 3:
            return None
        gloss = clean_summary(rec.get("summary", ""), expr, max_len=140)
        if not gloss:
            return None
        return {
            "expression": rec["expression"],
            "level": primary_jlpt(rec.get("levels")),
            "gloss": gloss,
            "url": self._entry_url(rec),
        }


def _highlight_sentence_html(sentence_html: str, points: list[dict]) -> str:
    """Render the plain sentence with matched grammar spans subtly underlined as clickable links."""
    plain = strip_html(sentence_html)
    if not plain or not points:
        return html.escape(plain)
    parts: list[str] = []
    pos = 0
    for p in sorted(points, key=lambda x: x["start"]):
        s, e = p["start"], p["end"]
        if s < pos or e > len(plain):
            continue
        if s > pos:
            parts.append(html.escape(plain[pos:s]))
        color, bg = JLPT_BADGE_COLORS.get(p.get("level", ""), ("#c2185b", "rgba(194,24,91,.12)"))
        tip = f"{p['expression']}: {p['gloss']}"
        parts.append(
            f'<a href="{html.escape(p["url"], quote=True)}" '
            f'title="{html.escape(tip, quote=True)}" '
            f'style="color:inherit;text-decoration:none;'
            f'background:{bg};border-bottom:2px solid {color};'
            f'border-radius:3px;padding:0 2px;">'
            f"{html.escape(plain[s:e])}</a>"
        )
        pos = e
    if pos < len(plain):
        parts.append(html.escape(plain[pos:]))
    return "".join(parts)


def _jlpt_badge_html(level: str) -> str:
    if not level:
        return ""
    color, bg = JLPT_BADGE_COLORS.get(level, ("#666", "rgba(127,127,127,.14)"))
    return (
        f'<span style="display:inline-block;font-size:0.72em;font-weight:700;'
        f'padding:1px 5px;border-radius:4px;margin-left:5px;vertical-align:middle;'
        f'color:{color};background:{bg};">{html.escape(level)}</span>'
    )


def format_grammar_breakdown_html(
    sentence_html: str,
    points: list[dict] | None,
    word_grammar: dict | None = None,
) -> str:
    """
    Build a compact, inline-styled Grammar Breakdown HTML block for `kiku_typed`'s `Glossary`.
    Uses relative sizing and translucent fills so it looks native in both light and dark modes.
    """
    blocks: list[str] = []

    if word_grammar:
        badge = _jlpt_badge_html(word_grammar.get("level", ""))
        blocks.append(
            '<div style="margin-top:6px;padding:6px 9px;border-radius:7px;'
            'background:rgba(194,24,91,.07);border:1px solid rgba(194,24,91,.2);">'
            '<span style="font-weight:700;font-size:0.82em;letter-spacing:.02em;opacity:.8;">GRAMMAR POINT</span> '
            f'<a href="{html.escape(word_grammar["url"], quote=True)}" '
            'style="font-weight:700;text-decoration:none;border-bottom:1px dotted currentColor;color:inherit;">'
            f'{html.escape(word_grammar["expression"])} ↗</a>'
            f"{badge}"
            f'<span style="opacity:.82;"> — {html.escape(word_grammar["gloss"])}</span>'
            "</div>"
        )

    if points:
        highlighted = _highlight_sentence_html(sentence_html, points)
        rows: list[str] = []
        for p in points:
            surf = p["surface"]
            expr = p["expression"]
            label = f"{surf} ({expr})" if surf != expr else expr
            badge = _jlpt_badge_html(p.get("level", ""))
            rows.append(
                '<li style="margin:3px 0;line-height:1.45;">'
                f'<a href="{html.escape(p["url"], quote=True)}" '
                'style="font-weight:700;text-decoration:none;border-bottom:1px dotted currentColor;color:inherit;">'
                f"{html.escape(label)} ↗</a>"
                f"{badge}"
                f'<span style="opacity:.82;"> — {html.escape(p["gloss"])}</span>'
                "</li>"
            )
        blocks.append(
            '<div style="margin-top:8px;padding:8px 10px;border-radius:8px;'
            'background:rgba(127,127,127,.07);border:1px solid rgba(127,127,127,.22);">'
            '<div style="font-weight:700;font-size:0.8em;letter-spacing:.03em;opacity:.75;margin-bottom:4px;">'
            "SENTENCE GRAMMAR</div>"
            f'<div style="font-size:1.05em;line-height:1.6;margin-bottom:5px;">{highlighted}</div>'
            f'<ul style="margin:0;padding-left:16px;font-size:0.9em;">{"".join(rows)}</ul>'
            '<div style="margin-top:5px;font-size:0.75em;opacity:.65;">'
            f'<a href="{GRAMMAR_SITE_BASE}en/" style="color:inherit;text-decoration:none;border-bottom:1px dotted currentColor;">'
            "Bee’s Ultimate Grammar Dictionary ↗</a></div>"
            "</div>"
        )

    return "".join(blocks)


def annotate_curriculum(curriculum: dict, matcher: GrammarMatcher, max_points: int = 5) -> tuple[dict, dict]:
    """Attach `sentence_grammar` and `word_grammar` to every vocab item in `curriculum`."""
    out = dict(curriculum)
    new_items: list[dict] = []
    stats = {
        "total_vocab": 0,
        "with_sentence": 0,
        "with_sentence_grammar": 0,
        "total_grammar_points": 0,
        "with_word_grammar": 0,
    }
    for item in curriculum["items"]:
        if item["kind"] != "vocab":
            new_items.append(item)
            continue
        stats["total_vocab"] += 1
        v = dict(item)
        wg = matcher.match_vocab_grammar(v["expr"], v["primary_reading"])
        if wg:
            v["word_grammar"] = wg
            stats["with_word_grammar"] += 1
        sent = v.get("sentence") or ""
        if sent:
            stats["with_sentence"] += 1
            pts = matcher.analyze_sentence(sent, target_expr=v["expr"], max_points=max_points)
            if pts:
                v["sentence_grammar"] = pts
                stats["with_sentence_grammar"] += 1
                stats["total_grammar_points"] += len(pts)
            else:
                v.pop("sentence_grammar", None)
        new_items.append(v)

    out["items"] = new_items
    out["grammar_stats"] = stats
    return out, stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Japanese sentence grammar using Bee's Ultimate Grammar Dictionary.")
    parser.add_argument("--grammar-dict", type=Path, default=DEFAULT_GRAMMAR_INDEX, help="Path to grammar_search_en.json")
    parser.add_argument("--sentence", type=str, default=None, help="Inspect grammar points for a single sentence")
    parser.add_argument("--curriculum", type=Path, default=None, help="Curriculum JSON to annotate with grammar breakdowns")
    parser.add_argument("--out", type=Path, default=None, help="Output path for annotated curriculum JSON (defaults to --curriculum)")
    parser.add_argument("--max-points", type=int, default=5, help="Maximum grammar points per sentence")
    args = parser.parse_args()

    matcher = GrammarMatcher(args.grammar_dict)
    if args.sentence is not None:
        pts = matcher.analyze_sentence(args.sentence, max_points=args.max_points)
        print(f"Sentence: {strip_html(args.sentence)}")
        if not pts:
            print("  (no grammar points matched)")
        for p in pts:
            print(f"  [{p['level'] or '--'}] {p['surface']} ({p['expression']}) — {p['gloss']} -> {p['url']}")
        return

    if args.curriculum is not None:
        curr = json.loads(args.curriculum.read_text(encoding="utf-8"))
        out_curr, stats = annotate_curriculum(curr, matcher, max_points=args.max_points)
        out_path = args.out or args.curriculum
        out_path.write_text(json.dumps(out_curr, ensure_ascii=False), encoding="utf-8")
        ws = max(1, stats["with_sentence"])
        avg = stats["total_grammar_points"] / max(1, stats["with_sentence_grammar"])
        print(f"Wrote {out_path}")
        print(f"  Sentences with grammar breakdown: {stats['with_sentence_grammar']} / {stats['with_sentence']} ({100 * stats['with_sentence_grammar'] / ws:.1f}%)")
        print(f"  Total grammar points linked:      {stats['total_grammar_points']} (avg {avg:.2f} / annotated sentence)")
        print(f"  Vocab words with grammar links:   {stats['with_word_grammar']} / {stats['total_vocab']}")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
