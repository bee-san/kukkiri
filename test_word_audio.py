#!/usr/bin/env python3
"""Unit tests for tools/word_audio.py: which recording a word gets, and that it says the card's reading."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from word_audio import audio_name, choose, spoken

# 1. Long vowels, accent marks, quiet kana and the nasal が are spelt differently but sound the same
assert spoken("オビフー [0]") == spoken("おびふう")
assert spoken("オヒ＼メサマ [2]") == spoken("おひめさま")
assert spoken("セ＼ンセー") == spoken("せんせい") and spoken("オーキ＼イ") == spoken("おおきい")
assert spoken("イリク" + chr(0x309A) + "チ [0]") == spoken("いりぐち")
assert spoken("ツズク") == spoken("つづく")
assert spoken("ドーブツ [0]") == spoken("どうぶつ")
assert spoken("ビョーイン") != spoken("びよういん") and spoken("イク") != spoken("ユク")

# 2. A recording that says another reading, or a phrase, isn't used, whatever it's filed under
assert choose([("nhk16", "いく", "ユク [0]", "yuku"), ("nhk16", "いく", "イク [0]", "iku")], "いく") == ("nhk16", "iku")
assert choose([("nhk16", "ひと", "ひトオ・ヨブ [0・0]", "phrase"), ("jpod", "ひと", None, "hito")], "ひと") == ("jpod", "hito")

# 3. The dictionaries come first, whichever order the rows are in
assert choose([("jpod", "みる", None, "j"), ("nhk16", "みる", "ミ＼ル [1]", "n")], "みる") == ("nhk16", "n")

# 4. Another reading of the word is never used
assert choose([("nhk16", "しじょう", "シジョー [0]", "shijou")], "いちば") is None

# 5. One filed under no reading is used last, and never when the word is filed under another reading
assert choose([("nhk16", None, None, "n"), ("jpod", "みる", None, "j")], "みる") == ("jpod", "j")
assert choose([("jpod", None, None, "j")], "みみにする") == ("jpod", "j")
assert choose([("jpod", None, None, "j"), ("nhk16", "しじょう", "シジョー [0]", "n")], "いちば") is None

# 6. Forvo's are never used
assert choose([("forvo", None, "akitomo", "f"), ("forvo_ext", None, None, "g")], "めにする") is None

# 7. A rejected recording gives way to the next, but the reading it's filed under still counts
rows = [("daijisen", "ため", "タメ＼ [2]", "audio\\d.mp3"), ("taas", "ため", None, "media\\t.mp3")]
assert choose(rows, "ため", frozenset({audio_name("daijisen", "audio/d.mp3")})) == ("taas", "media\\t.mp3")
rows = [("nhk16", "しじょう", "シジョー [0]", "n"), ("jpod", None, None, "j")]
assert choose(rows, "いちば", frozenset({audio_name("nhk16", "n")})) is None

print("ALL WORD AUDIO TESTS PASSED!")
