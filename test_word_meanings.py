#!/usr/bin/env python3
"""Unit tests for build_curriculum.py: a word's reading and meaning when JMdict entries share its spelling, the common words it adds, the rare ones it drops, and how levels are cut."""

import gzip
import tempfile
from pathlib import Path

import build_curriculum

# Like JMdict's, so the parser turns the codes into their full text.
DOCTYPE = """<!DOCTYPE JMdict [
<!ENTITY sK "search-only kanji form">
<!ENTITY rK "rarely used kanji form">
<!ENTITY ateji "ateji (phonetic) reading">
]>"""


def entry(spellings: list[tuple[str, str]], reading: str, meaning: str) -> str:
    kanji = "".join(
        f"<k_ele><keb>{keb}</keb>{f'<ke_inf>&{code};</ke_inf>' if code else ''}</k_ele>" for keb, code in spellings
    )
    return f"<entry>{kanji}<r_ele><reb>{reading}</reb></r_ele><sense><gloss>{meaning}</gloss></sense></entry>"


JMDICT = DOCTYPE + "<JMdict>" + "".join([
    entry([("二次", ""), ("虹", "sK")], "にじ", "second"),
    entry([("虹", "")], "にじ", "rainbow"),
    entry([("許す", ""), ("赦す", "sK")], "ゆるす", "to permit"),
    entry([("響き", "")], "どよめき", "commotion"),
    entry([("響き", "")], "ひびき", "echo"),
    entry([("如く", "")], "ごとく", "like"),
    entry([("如く", "")], "しく", "to match"),
    entry([("翻す", "")], "ひるがえす", "to turn over"),
    entry([("翻す", "")], "こぼす", "to spill"),
    entry([("菌", "")], "きのこ", "mushroom"),
    entry([("菌", "")], "きん", "germ"),
    entry([("甲斐", "ateji")], "かい", "worth"),
    entry([("甲斐", "")], "かい", "Kai (former province)"),
    entry([("僕", "")], "しもべ", "servant"),
    entry([("僕", "")], "ぼく", "I, me"),
]) + "</JMdict>"
MANABI = {"僕": {
    "primary_reading": "ぼく", "readings": ["ぼく"], "meaning": "I (male)", "rank": 1, "furigana": "", "notes": "",
}}
RANKS = {"虹": 9327, "赦す": 13667, "甲斐": 8878, "僕": 144, "響き": 3752, "如く": 3647, "翻す": 10564, "菌": 20952}
JPDB = {("響き", "ひびき"): 3752, ("如く", "しく"): 3647, ("翻す", "ひるがえす"): 10564, ("菌", "きん"): 20952}
JITEN = {
    ("響き", "ひびき"): 3844, ("如く", "ごとく"): 5127, ("如く", "しく"): 99562,
    ("翻す", "こぼす"): 3742, ("翻す", "ひるがえす"): 12717, ("菌", "きのこ"): 11493, ("菌", "きん"): 22044,
}

with tempfile.TemporaryDirectory(prefix="kukkiri_meanings_") as tmp:
    build_curriculum.JMDICT_GZ_PATH = Path(tmp) / "JMdict_e.gz"
    with gzip.open(build_curriculum.JMDICT_GZ_PATH, "wt", encoding="utf-8") as f:
        f.write(JMDICT)
    words = build_curriculum.parse_jmdict(set("二次虹許赦甲斐僕響如翻菌"), MANABI, JPDB, RANKS, {}, JITEN)


def meaning(expr: str) -> tuple[str, str, str]:
    return words[expr]["primary_reading"], words[expr]["main_def"], words[expr]["glossary"]


# 1. An entry where the spelling is irregular doesn't give a word its meaning, though it comes first
assert meaning("虹") == ("にじ", "rainbow", "1. rainbow"), meaning("虹")

# 2. It does if no other entry has the word's reading
assert meaning("赦す") == ("ゆるす", "to permit", "1. to permit"), meaning("赦す")

# 3. An ateji spelling isn't irregular
assert meaning("甲斐") == ("かい", "worth", "1. worth"), meaning("甲斐")

# 4. A Manabi word keeps Manabi's meaning, and its glossary comes from the entry with Manabi's reading
assert meaning("僕") == ("ぼく", "I (male)", "1. I, me"), meaning("僕")

# 5. A reading JPDB and Jiten both rank higher takes the first one's place, along with its meaning
assert meaning("響き") == ("ひびき", "echo", "1. echo"), meaning("響き")

# 6. One that only JPDB or only Jiten ranks higher doesn't
assert meaning("如く") == ("ごとく", "like", "1. like"), meaning("如く")
assert meaning("翻す") == ("ひるがえす", "to turn over", "1. to turn over"), meaning("翻す")

# 7. READING_FIXES settles what they can't
assert meaning("菌") == ("きん", "germ", "1. germ"), meaning("菌")

# 8. What words are chosen by stays as it was
assert [(w, words[w]["tier"], words[w]["eff_freq"], words[w]["choice_reading"]) for w in ("虹", "響き", "菌", "僕")] == [
    ("虹", 1, 9327, "にじ"),
    ("響き", 1, 3752, "どよめき"),
    ("菌", 1, 20952, "きのこ"),
    ("僕", 0, 144, "ぼく"),
]


def word(
    expr: str, reading: str, kanji: str, rank: int | None, manabi_rank: int | None = None, pos: str = "noun", marked: bool = False
) -> dict:
    return {
        "expr": expr, "primary_reading": reading, "kanji": list(kanji), "jpdb_rank": rank, "tier": 1,
        "in_manabi": manabi_rank is not None, "manabi_rank": manabi_rank, "pos": [pos], "is_marked_common": marked,
    }


# 9. Every Manabi word and every one in JPDB's top 3,000 gets a card once its kanji are known, but another
#    spelling of a word that has one doesn't, nor does a phrase. 再開 isn't another spelling of 再会.
known = [word("何か", "なにか", "何", None, 9), word("気付く", "きづく", "気付", 450), word("再会", "さいかい", "再会", 4000)]
common = [
    word("何", "なに", "何", None, 5), word("気", "き", "気", 3000), word("術", "じゅつ", "術", 3001),
    word("気づく", "きづく", "気", 450), word("気になる", "きになる", "気", 300, pos="expressions (phrases, clauses, etc.)"),
    word("再開", "さいかい", "再開", 2500),
]
added = build_curriculum.add_common_words(
    {0: known}, {k: i for i, k in enumerate("何気付再会術開")}, {w["expr"]: w for w in known + common}
)
assert {pos: [w["expr"] for w in ws] for pos, ws in added.items()} == {0: ["何"], 1: ["気"], 6: ["再開"]}, added
assert added[0][0]["furigana"] == "何[なに]", added[0][0]

# 10. A word rare in both JPDB and Jiten goes, the rarest first, but never so that a kanji has fewer than two
def left(*words: dict, readings: list[dict] = [], jiten: dict = {}) -> list[str]:
    by_pos = {0: list(words)}
    info = {k: {"display_readings": readings} for w in words for k in w["kanji"]}
    build_curriculum.drop_rare_words([by_pos, {}], info, jiten, {})
    return [w["expr"] for w in by_pos[0]]


a, b = word("人", "ひと", "人", 10), word("人々", "ひとびと", "人", 20)
assert left(a, b, word("人夫", "にんぷ", "人", 60000), word("人語", "じんご", "人", 70000)) == ["人", "人々"]
assert left(a, word("人夫", "にんぷ", "人", 60000), word("人語", "じんご", "人", 70000)) == ["人", "人夫"]
assert left(a, b, word("人夫", "にんぷ", "人", 50000)) == ["人", "人々", "人夫"]

# 11. It stays if Jiten ranks it, it's one of Manabi's, JMdict marks it as common, or it's in KEPT_WORDS
assert left(a, b, word("人夫", "にんぷ", "人", None), jiten={("人夫", "にんぷ"): 40000}) == ["人", "人々", "人夫"]
assert left(a, b, word("人夫", "にんぷ", "人", None, manabi_rank=9)) == ["人", "人々", "人夫"]
assert left(a, b, word("人夫", "にんぷ", "人", None, marked=True)) == ["人", "人々", "人夫"]
assert left(a, b, word("愛媛", "えひめ", "人", None)) == ["人", "人々", "愛媛"]

# 12. So does a kanji's most common word, and the only word with one of its main readings
rare = [word("媼", "おうな", "媼", 60000), word("老媼", "ろうおう", "媼", 70000), word("媼心", "おうなごころ", "媼", 80000)]
assert left(*rare) == ["媼", "老媼"]
assert left(a, b, word("人夫", "にんぷ", "人", None), readings=[{"reading": "にん", "pct": 34}]) == ["人", "人々", "人夫"]
assert left(a, b, word("人夫", "にんぷ", "人", None), readings=[{"reading": "にん", "pct": 9}]) == ["人", "人々"]

# 13. Levels have about the same number of cards, however many each wave has, and every level has some
waves = [30 + 20 * (i < 50) for i in range(600)]
levels = build_curriculum.balance_levels(waves)
cards = [sum(size for size, level in zip(waves, levels) if level == n) for n in range(1, 61)]
assert levels == sorted(levels) and set(levels) == set(range(1, 61)), levels
assert max(cards) - min(cards) <= 2 * max(waves), cards

print("ALL WORD MEANING, READING, CHOICE AND LEVEL TESTS PASSED!")
