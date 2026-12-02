#!/usr/bin/env python3
"""Unit tests for build_curriculum.py: a word's reading and meaning, the words it leaves out, the common ones it adds, the rare ones it drops, and how levels are cut."""

import gzip
import tempfile
from pathlib import Path

import build_curriculum
from jiten import load_jiten

# Like JMdict's, so the parser turns the codes into their full text.
DOCTYPE = """<!DOCTYPE JMdict [
<!ENTITY sK "search-only kanji form">
<!ENTITY sk "search-only kana form">
<!ENTITY rK "rarely used kanji form">
<!ENTITY ateji "ateji (phonetic) reading">
<!ENTITY arch "archaic">
<!ENTITY company "company name">
]>"""


def entry(spellings: list[tuple[str, str]], readings: str, *senses: str) -> str:
    """A JMdict entry. A reading can have a code after an @. Each sense is its meaning, after any limits on it."""
    kanji = "".join(
        f"<k_ele><keb>{keb}</keb>{f'<ke_inf>&{code};</ke_inf>' if code else ''}</k_ele>" for keb, code in spellings
    )
    kana = "".join(
        f"<r_ele><reb>{reb}</reb>{f'<re_inf>&{code};</re_inf>' if code else ''}</r_ele>"
        for reb, _, code in (reading.partition("@") for reading in readings.split())
    )
    meanings = ""
    for sense in senses:
        limits, _, gloss = sense.rpartition(">")
        meanings += f"<sense>{limits and limits + '>'}<gloss>{gloss}</gloss></sense>"
    return f"<entry>{kanji}{kana}{meanings}</entry>"


JMDICT = DOCTYPE + "<JMdict>" + "".join([
    entry([("二次", ""), ("虹", "sK")], "にじ", "second"),
    entry([("虹", "")], "にじ", "rainbow"),
    entry([("許す", ""), ("赦す", "sK")], "ゆるす", "to permit"),
    entry([("響き", "")], "どよめき", "commotion"),
    entry([("響き", "")], "ひびき", "echo"),
    entry([("翻す", "")], "こぼす", "to spill"),
    entry([("翻す", "")], "ひるがえす", "to turn over"),
    entry([("甲斐", "ateji")], "かい", "worth"),
    entry([("甲斐", "")], "かい", "Kai (former province)"),
    entry([("僕", "")], "しもべ", "servant"),
    entry([("僕", "")], "ぼく", "I, me"),
    entry([("厚い", ""), ("篤い", "")], "あつい", "<stagk>厚い</stagk>thick", "kind", "<misc>&arch;</misc>hot", "serious"),
    entry([("俊足", "")], "しゅんそく しゅんぞく", "fast runner", "<stagr>しゅんぞく</stagr>swift horse"),
    entry([("核", "")], "かく", "stone (of a fruit)", "core (of an organization, team, etc.)"),
    entry([("三人", ""), ("３人", "")], "さんにん", "three people"),
    entry([("二社", "")], "にしゃ", "<misc>&company;</misc>Nisha"),
    entry([("読む", "")], "よむ", "to read"),
    entry([("読める", "")], "よめる", "to be able to read"),
    entry([("切る", "")], "きる", "to cut"),
    entry([("切れる", "")], "きれる", "to break"),
    entry([("画", "")], "え", "picture"),
    entry([("死ぬ", "")], "しぬ ﾀﾋぬ@sk", "to die"),
    entry([("遅い", ""), ("鈍い", "sK")], "おそい", "slow"),
    entry([("鈍い", "")], "にぶい", "dull"),
]) + "</JMdict>"
MANABI = {"僕": {
    "primary_reading": "ぼく", "readings": ["ぼく"], "meaning": "I (male)", "rank": 1, "furigana": "", "notes": "",
}}
CSV = """Word,Form,Rank
僕,ボク,144
僕,しもべ,9000
響き,ひびき,3844
厚い,あつい,4000
甲斐,かい,8878
虹,にじ,9327
翻す,ひるがえす,12717
翻す,こぼす,116180
鈍い,にぶい,7000
"""

with tempfile.TemporaryDirectory(prefix="kukkiri_meanings_") as tmp:
    build_curriculum.JMDICT_GZ_PATH = Path(tmp) / "JMdict_e.gz"
    with gzip.open(build_curriculum.JMDICT_GZ_PATH, "wt", encoding="utf-8") as f:
        f.write(JMDICT)
    (Path(tmp) / "jiten.csv").write_text(CSV, encoding="utf-8")
    jiten = load_jiten(Path(tmp) / "jiten.csv")
    build_curriculum.LEFT_OUT = {"画", "僕"}
    words = build_curriculum.parse_jmdict(set("二次虹許赦甲斐僕響翻厚篤俊足核三人社読切画死遅鈍"), MANABI, jiten)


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

# 5. A word gets the reading Jiten ranks highest, whichever entry comes first, and that entry's meaning
assert meaning("響き") == ("ひびき", "echo", "1. echo"), meaning("響き")
assert meaning("翻す") == ("ひるがえす", "to turn over", "1. to turn over"), meaning("翻す")

# 6. Its rank is for that spelling and reading, and a word Jiten doesn't have comes after all those it does
assert [(words[w]["jiten_rank"], words[w]["eff_freq"]) for w in ("僕", "翻す", "篤い")] == [
    (144, 144), (12717, 12717), (None, 500000),
]

# 7. It only has the meanings its spelling and reading have, without archaic ones after the first
assert meaning("厚い")[2] == "1. thick<br>2. kind<br>3. serious", meaning("厚い")
assert meaning("篤い") == ("あつい", "kind; serious", "1. kind<br>2. serious"), meaning("篤い")
assert meaning("俊足") == ("しゅんそく", "fast runner", "1. fast runner"), meaning("俊足")

# 8. FIRST_MEANING puts one first
assert meaning("核")[1] == "core (of an organization, team, etc.); stone (of a fruit)", meaning("核")

# 9. Numbers in digits, company names, “can do” forms and LEFT_OUT are left out, but Manabi's words never are
assert {"三人", "読む", "切れる", "僕"} <= set(words), set(words)
assert not {"３人", "二社", "読める", "画"} & set(words), set(words)

# 10. A word's furigana shares its reading out among its kanji, by hand where the first way to do it is wrong
assert build_curriculum.make_furigana("遥か昔", "はるかむかし") == "遥[はる]か 昔[むかし]"
assert build_curriculum.make_furigana("掌の上", "てのひらのうえ") == "掌[てのひら]の 上[うえ]"

# 11. Manabi's slips are put right as its list is loaded
MANABI_ROWS = """一生懸命,いっしょけんめい,一[いっ]生[しょう]懸[けん]命[めい],,with all effort
格好いい,かっこいい,格[かっ]好[こう]いい,,cool
ヶ月,かげつ,ヶ 月[かげつ],,months
確か,たしか,確[たし]か,,certain\u200b
"""
with tempfile.TemporaryDirectory(prefix="kukkiri_manabi_") as tmp:
    build_curriculum.MANABI_CSV_PATH = Path(tmp) / "manabi.csv"
    build_curriculum.MANABI_CSV_PATH.write_text(MANABI_ROWS, encoding="utf-8")
    manabi = build_curriculum.load_manabi()[0]
assert manabi["一生懸命"]["primary_reading"] == "いっしょうけんめい", manabi["一生懸命"]
assert manabi["格好いい"]["furigana"] == "格好[かっこ]いい", manabi["格好いい"]
assert manabi["確か"]["meaning"] == "certain", manabi["確か"]


def word(
    expr: str, reading: str, kanji: str, rank: int | None, manabi_rank: int | None = None, pos: str = "noun", marked: bool = False
) -> dict:
    return {
        "expr": expr, "primary_reading": reading, "kanji": list(kanji), "jiten_rank": rank, "tier": 1,
        "in_manabi": manabi_rank is not None, "manabi_rank": manabi_rank, "pos": [pos], "is_marked_common": marked,
    }


# 12. Every Manabi word and every one in Jiten's top 4,000 gets a card once its kanji are known, but another
#    spelling of a word that has one doesn't, nor does a phrase. 再開 isn't another spelling of 再会.
known = [word("何か", "なにか", "何", None, 9), word("気付く", "きづく", "気付", 450), word("再会", "さいかい", "再会", 5000)]
common = [
    word("何", "なに", "何", None, 5), word("気", "き", "気", 4000), word("術", "じゅつ", "術", 4001),
    word("気づく", "きづく", "気", 450), word("気になる", "きになる", "気", 300, pos="expressions (phrases, clauses, etc.)"),
    word("再開", "さいかい", "再開", 2500),
]
added = build_curriculum.add_common_words(
    {0: known}, {k: i for i, k in enumerate("何気付再会術開")}, {w["expr"]: w for w in known + common}
)
assert {pos: [w["expr"] for w in ws] for pos, ws in added.items()} == {0: ["何"], 1: ["気"], 6: ["再開"]}, added
assert added[0][0]["furigana"] == "何[なに]", added[0][0]

# 13. A word Jiten doesn't rank in its top 40,000 goes, the rarest first, but never so that a kanji has fewer than two
def left(*words: dict, readings: list[dict] = []) -> list[str]:
    by_pos = {0: list(words)}
    info = {k: {"display_readings": readings} for w in words for k in w["kanji"]}
    build_curriculum.drop_rare_words([by_pos, {}], info)
    return [w["expr"] for w in by_pos[0]]


a, b = word("人", "ひと", "人", 10), word("人々", "ひとびと", "人", 20)
assert left(a, b, word("人夫", "にんぷ", "人", 60000), word("人語", "じんご", "人", 70000)) == ["人", "人々"]
assert left(a, word("人夫", "にんぷ", "人", 60000), word("人語", "じんご", "人", 70000)) == ["人", "人夫"]
assert left(a, b, word("人夫", "にんぷ", "人", 40000)) == ["人", "人々", "人夫"]

# 14. It stays if it's one of Manabi's, JMdict marks it as common, or it's in KEPT_WORDS
assert left(a, b, word("人夫", "にんぷ", "人", None, manabi_rank=9)) == ["人", "人々", "人夫"]
assert left(a, b, word("人夫", "にんぷ", "人", None, marked=True)) == ["人", "人々", "人夫"]
assert left(a, b, word("愛媛", "えひめ", "人", None)) == ["人", "人々", "愛媛"]

# 15. So does a kanji's most common word, and the only word with one of its main readings
rare = [word("媼", "おうな", "媼", 60000), word("老媼", "ろうおう", "媼", 70000), word("媼心", "おうなごころ", "媼", 80000)]
assert left(*rare) == ["媼", "老媼"]
assert left(a, b, word("人夫", "にんぷ", "人", None), readings=[{"reading": "にん", "pct": 34}]) == ["人", "人々", "人夫"]
assert left(a, b, word("人夫", "にんぷ", "人", None), readings=[{"reading": "にん", "pct": 9}]) == ["人", "人々"]

# 16. Levels have about the same number of cards, however many each wave has, and every level has some
waves = [30 + 20 * (i < 50) for i in range(600)]
levels = build_curriculum.balance_levels(waves)
cards = [sum(size for size, level in zip(waves, levels) if level == n) for n in range(1, 61)]
assert levels == sorted(levels) and set(levels) == set(range(1, 61)), levels
assert max(cards) - min(cards) <= 2 * max(waves), cards

# 17. A word accepts the readings its spelling has where it's regular, but no odd kana forms, and its own reading comes first
assert words["死ぬ"]["readings"] == ["しぬ"], words["死ぬ"]
assert (words["鈍い"]["primary_reading"], words["鈍い"]["readings"]) == ("にぶい", ["にぶい"]), words["鈍い"]
assert words["翻す"]["readings"] == ["ひるがえす", "こぼす"], words["翻す"]

print("ALL WORD MEANING, READING, CHOICE AND LEVEL TESTS PASSED!")
