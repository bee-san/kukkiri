#!/usr/bin/env python3
"""Unit tests for tools/personal_dicts.py (gloss tightening, EN/JP split, pitch validation, verb pairing)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))

import build_apkg
import personal_dicts as pd

# 1. MainDefinition tightening preserves Manabi & short glosses, trims verbose JMdict walls
assert pd.shorten_main_def("time, hour", in_manabi=True) == "time, hour"
assert pd.shorten_main_def("to fit, match, agree", in_manabi=False) == "to fit, match, agree"
assert pd.shorten_main_def(
    "to taste, to eat, to drink; to speak (of), to put into words, to refer (to)",
    in_manabi=False,
) == "to taste, to eat, to drink"
short_omoi = pd.shorten_main_def(
    "to one's heart's content, as much as one wants, as hard as one can; resolution, decisiveness, determination",
    in_manabi=False,
)
assert len(short_omoi) <= 55 and "heart's content" in short_omoi, short_omoi
short_imaya = pd.shorten_main_def(
    "now (esp. in contrast to the past), now at last, at present; any moment now, on the point of",
    in_manabi=False,
)
assert len(short_imaya) <= 55 and "now" in short_imaya, short_imaya
# Never split on `;` inside parentheses (regression test for 達, 兼, 取り憑く, 串刺し)
short_tachi = pd.shorten_main_def(
    "pluralizing suffix (esp. for people and animals; formerly honorific)",
    in_manabi=False,
)
assert short_tachi.count("(") == short_tachi.count(")"), short_tachi

# 1b. Safe variant matcher & 自他 transitivity fix
assert pd._is_safe_variant("見つかる", "見付かる")
assert pd._is_safe_variant("大げさ", "大袈裟")
assert pd._is_safe_variant("お前", "御前")
assert pd._is_safe_variant("気合い", "気合")
assert not pd._is_safe_variant("見る", "診る")
assert not pd._is_safe_variant("早い", "速い")
jita_row = [None, None, None, None, None, [{"data": {"name": "品詞"}, "content": "自他五"}]]
assert pd._extract_transitivity([jita_row], []) == "both"

# 2. EN/JP split in Sankoku 8 / Daijirin 4 structured content
en, jp = pd._split_en_jp_gloss(
    ["A length of time; the interval from one point to another.", " ", "時の長さ。ある一点からある一点まで。"]
)
assert en == "A length of time; the interval from one point to another.", en
assert jp == "時の長さ。ある一点からある一点まで。", jp

en2, jp2 = pd._split_en_jp_gloss(
    [
        "A somewhat formal way of saying “",
        {"tag": "span", "content": ["大事", "(だいじ)", {"tag": "img", "title": "二"}]},
        ".”",
        " ",
        "「大事」の、やや改まった言い方。",
    ]
)
assert en2 == "A somewhat formal way of saying “大事(だいじ) [2].”", en2
assert jp2 == "「大事」の、やや改まった言い方。", jp2

# 2b. Duplicated JP-only abbreviation dedup + ASCII-acronym JP start (宇宙人: SFなどで, 森: (お)い茂る)
en3, jp3 = pd._split_en_jp_gloss(["←大学.", " ", "←大学。"])
assert en3 == "" and jp3 == "←大学。", (en3, jp3)
en4, jp4 = pd._split_en_jp_gloss(["SF fiction: intelligent alien.", " ", "SFなどで、地球以外の天体に存在すると考えられている生命体。"])
assert en4 == "SF fiction: intelligent alien." and jp4.startswith("SFなどで"), (en4, jp4)
en5, jp5 = pd._split_en_jp_gloss("A place where many trees grow. (お)い茂っている所。")
assert en5 == "A place where many trees grow." and jp5 == "(お)い茂っている所。", (en5, jp5)

# 3. Mora counting for pitch validation
assert pd.mora_count("しょうらい") == 4
assert pd.mora_count("じかん") == 3
assert pd.mora_count("きゅう") == 2

# 4. Morphological transitive / intransitive verb pairing
sample_vocab = [
    {"expr": "分ける", "primary_reading": "わける", "main_def": "to divide", "jiten_rank": 500},
    {"expr": "分かれる", "primary_reading": "わかれる", "main_def": "to branch off", "jiten_rank": 600},
    {"expr": "分かる", "primary_reading": "わかる", "main_def": "to understand", "jiten_rank": 50},
    {"expr": "合う", "primary_reading": "あう", "main_def": "to fit", "jiten_rank": 200},
    {"expr": "合わせる", "primary_reading": "あわせる", "main_def": "to match", "jiten_rank": 400},
]
sample_pd = {
    "分ける|わける": {"trans": "vt"},
    "分かれる|わかれる": {"trans": "vi"},
    "分かる|わかる": {"trans": "vi"},
    "合う|あう": {"trans": "vi"},
    "合わせる|あわせる": {"trans": "vt"},
}
vidx = build_apkg.build_verb_pair_index(sample_vocab, sample_pd)
assert vidx["合う"][0][0]["expr"] == "合わせる"
assert vidx["合わせる"][0][0]["expr"] == "合う"
assert vidx["分かれる"][0][0]["expr"] == "分ける"

print("ALL PERSONAL DICTS & VERB PAIR TESTS PASSED!")
