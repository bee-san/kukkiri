#!/usr/bin/env python3
"""Unit tests for parse_jmdict in build_curriculum.py: which entry's meaning a word takes when entries share its spelling."""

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
    entry([("皿", ""), ("盤", "rK")], "さら", "plate"),
    entry([("盤", "")], "ばん", "board"),
    entry([("甲斐", "ateji")], "かい", "worth"),
    entry([("甲斐", "")], "かい", "Kai (former province)"),
    entry([("僕", "")], "しもべ", "servant"),
    entry([("僕", "")], "ぼく", "I, me"),
]) + "</JMdict>"
MANABI = {"僕": {
    "primary_reading": "ぼく", "readings": ["ぼく"], "meaning": "I (male)", "rank": 1, "furigana": "", "notes": "",
}}
RANKS = {"虹": 9327, "盤": 14041, "甲斐": 8878, "僕": 144}

with tempfile.TemporaryDirectory(prefix="kukkiri_meanings_") as tmp:
    build_curriculum.JMDICT_GZ_PATH = Path(tmp) / "JMdict_e.gz"
    with gzip.open(build_curriculum.JMDICT_GZ_PATH, "wt", encoding="utf-8") as f:
        f.write(JMDICT)
    words = build_curriculum.parse_jmdict(set("二次虹皿盤甲斐僕"), MANABI, {}, RANKS, {})


def meaning(expr: str) -> tuple[str, str, str]:
    return words[expr]["primary_reading"], words[expr]["main_def"], words[expr]["glossary"]


# 1. An entry where the spelling is irregular doesn't give a word its meaning, though it comes first
assert meaning("虹") == ("にじ", "rainbow", "1. rainbow"), meaning("虹")

# 2. It does if no other entry has the word's reading
assert meaning("盤") == ("さら", "plate", "1. plate"), meaning("盤")

# 3. An ateji spelling isn't irregular
assert meaning("甲斐") == ("かい", "worth", "1. worth"), meaning("甲斐")

# 4. A Manabi word keeps Manabi's meaning, and its glossary comes from the entry with Manabi's reading
assert meaning("僕") == ("ぼく", "I (male)", "1. I, me"), meaning("僕")

# 5. What words are chosen by stays as it was
assert [(w, words[w]["tier"], words[w]["eff_freq"], words[w]["readings"]) for w in ("虹", "盤", "甲斐", "僕")] == [
    ("虹", 1, 9327, ["にじ"]),
    ("盤", 1, 14041, ["さら", "ばん"]),
    ("甲斐", 1, 8878, ["かい"]),
    ("僕", 0, 144, ["ぼく", "しもべ"]),
]

print("ALL WORD MEANING TESTS PASSED!")
