"""Tap-to-look-up words, made once with UniDic and JMdict and then kept in content/words.json.

`make words` adds an entry for every card sentence that has none: the content words in it, each
as [start, end, headword, reading, gloss], with offsets into the sentence. Particles, auxiliaries
and a verb straight after て (the いる of ている, the みる of てみる) get no entry: they are the
grammar the deck teaches, not vocabulary. Like readings.json it never overwrites an entry, so a
gloss fixed by hand stays fixed.

Glosses come from JMdict (EDRDG, CC BY-SA 4.0).
"""

from __future__ import annotations

import gzip
import json
import urllib.request
from pathlib import Path

from .furigana import READING_FIXES, kata_to_hira, make_tagger

JMDICT_URL = "https://www.edrdg.org/pub/Nihongo/JMdict_e.gz"
CONTENT_POS = {"名詞", "代名詞", "動詞", "形容詞", "形状詞", "副詞", "連体詞", "感動詞", "接続詞"}
# Grammar dressed as a content word: the stems of そう, よう, みたい, and so on.
GRAMMAR_POS2 = {"助動詞語幹"}
# The verbs after て that are the grammar this deck teaches: ている, てある, てしまう, ておく, てみる,
# てあげる, てくれる, てもらう and their polite forms. Any other verb after て is vocabulary.
AUX_AFTER_TE = {"居る", "有る", "仕舞う", "置く", "見る", "上げる", "呉れる", "貰う", "差し上げる",
                "頂く", "下さる", "遣る", "おる"}
NAME_GLOSS = {"姓": "(surname)", "名": "(given name)"}
MAX_GLOSS = 60

Word = list  # [start, end, headword, reading, gloss]


def fetch_jmdict(dest: Path) -> Path:
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(JMDICT_URL, headers={"User-Agent": "shikkuri-build"})
        with urllib.request.urlopen(req, timeout=300) as r:
            dest.write_bytes(r.read())
    return dest


class Dictionary:
    """Just enough of JMdict to gloss a word: spellings, readings, priority and the first senses."""

    def __init__(self, path: Path):
        from lxml import etree

        self.by_kanji: dict[str, list[dict]] = {}
        self.by_kana: dict[str, list[dict]] = {}
        with gzip.open(path, "rb") as f:
            for _, el in etree.iterparse(f, tag="entry", load_dtd=True, resolve_entities=True, huge_tree=True):
                entry = {
                    "k": [k.text for k in el.iterfind("k_ele/keb")],
                    "r": [r.text for r in el.iterfind("r_ele/reb")],
                    "pri": el.find("k_ele/ke_pri") is not None or el.find("r_ele/re_pri") is not None,
                    "uk": any("kana alone" in (m.text or "") for m in el.iterfind("sense/misc")),
                    "s": [[g.text for g in s.iterfind("gloss")] for s in el.iterfind("sense")][:3],
                }
                for k in entry["k"]:
                    self.by_kanji.setdefault(k, []).append(entry)
                for r in entry["r"]:
                    self.by_kana.setdefault(r, []).append(entry)
                el.clear()

    def find(self, lemma: str, kana: str, surface: str = "") -> dict | None:
        """The entry for a word, preferring one spelt with the sentence's own kanji (帰る, not 返る)."""
        hits = self.by_kanji.get(lemma, []) + self.by_kana.get(kana, []) + self.by_kana.get(lemma, [])
        if not hits:
            return None
        first = _kanji(surface)[:1]

        def rank(e):
            own = bool(first) and any(k.startswith(first) or _kanji(k)[:1] == first for k in e["k"])
            return (not own if first else False, kana not in e["r"], not e["pri"], lemma not in e["k"])

        return sorted({id(e): e for e in hits}.values(), key=rank)[0]


def gloss(entry: dict) -> str:
    seen: list[str] = []
    for g in entry["s"][0][:3] + (entry["s"][1][:1] if len(entry["s"]) > 1 else []):
        if g not in seen:
            seen.append(g)
    out = "; ".join(seen[:3])
    if len(seen) > 3 and len(out) < MAX_GLOSS - 15:
        out += "; " + seen[3]
    return out if len(out) <= MAX_GLOSS else out[: MAX_GLOSS - 1].rsplit(";", 1)[0]


def _katakana(text: str) -> bool:
    return bool(text) and all("\u30a0" <= c <= "\u30ff" for c in text)


def _kanji(text: str) -> str:
    return "".join(c for c in text if "\u3400" <= c <= "\u9fff" or c in "々〆ヶ")


def _spelling(entry: dict, lemma: str, surface: str) -> str:
    """The entry's spelling that uses the sentence's own kanji: 閉まっ -> 閉まる, not 締まる."""
    kanji = _kanji(surface)
    same = [k for k in entry["k"] if kanji and _kanji(k).startswith(kanji)]
    if same:
        return same[0]
    return lemma if lemma in entry["k"] else entry["k"][0]


COMPOUND_POS = {"名詞", "接頭辞", "接尾辞"}


def words(sentence: str, tagger, dic: Dictionary) -> list[Word]:
    toks, pos = [], 0
    for w in tagger(sentence):
        pos += len(getattr(w, "white_space", "") or "")
        toks.append((pos, pos + len(w.surface), w))
        pos += len(w.surface)
    out: list[Word] = []
    i = 0
    while i < len(toks):
        start, end, w = toks[i]
        f = w.feature
        # The longest word the dictionary knows that starts here: 飛行機 not 飛行 + 機,
        # ばんそうこう not ばん + そうこう, もったいない not もったい + ない.
        for j in range(min(i + 4, len(toks)), i + 1, -1):
            span = toks[i:j]
            text = sentence[span[0][0]:span[-1][1]]
            short = len(text) < 3 and not (len(text) == 2 and len(_kanji(text)) == 2)
            if f.pos1 not in CONTENT_POS | COMPOUND_POS or short or any(
                t[2].feature.pos1 in ("補助記号", "記号") for t in span
            ):
                continue
            nouns = all(t[2].feature.pos1 in COMPOUND_POS for t in span) or _katakana(text)
            if _kanji(text):
                hits = dic.by_kanji.get(text, [])
            elif _katakana(text) or not any(
                t[2].feature.pos1 in ("助詞", "助動詞", "動詞") or t[2].feature.pos2 in GRAMMAR_POS2 for t in span
            ):
                hits = dic.by_kana.get(text, [])
            else:
                hits = []
            hits = sorted(hits, key=lambda e: not e["pri"])
            entry = hits[0] if hits and (nouns or hits[0]["pri"] or not _kanji(text)) else None
            if entry:
                kana = entry["r"][0]
                head = text
                out.append([span[0][0], span[-1][1], head, "" if kana == head else kana, gloss(entry)])
                i = j
                break
        else:
            i += 1
            prev = toks[i - 2][2] if i >= 2 else None
            after_te = (prev is not None and prev.surface in ("て", "で") and prev.feature.pos2 == "接続助詞"
                        and (f.lemma or "") in AUX_AFTER_TE)
            kamo = prev is not None and prev.surface == "も" and (f.lemma or "").startswith("知れる")
            # する: the noun before it carries the meaning (パンクする), or it is the grammar (ようにする).
            suru = (f.lemma or "") == "為る"
            # A name is glossed only if the dictionary has it as written (京都), never by its sound.
            if f.pos2 == "固有名詞" and f.pos3 == "人名" and _kanji(w.surface) and f.kana:
                out.append([start, end, w.surface, kata_to_hira(f.kana), NAME_GLOSS.get(f.pos4, "(name)")])
                continue
            if f.pos2 == "固有名詞":
                hits = dic.by_kanji.get(w.surface) or dic.by_kana.get(w.surface)
                if hits:
                    e = hits[0]
                    out.append([start, end, w.surface, "" if e["r"][0] == w.surface else e["r"][0], gloss(e)])
                continue
            suffix = f.pos1 == "接尾辞" and bool(_kanji(w.surface))
            number = f.pos2 == "数詞" and not _kanji(w.surface)
            if ((f.pos1 not in CONTENT_POS and not suffix) or f.pos1 == "感動詞" or f.pos2 in GRAMMAR_POS2 or number
                    or (f.pos1 == "動詞" and after_te) or kamo or suru):
                continue
            lemma = (f.lemma or w.surface).split("-")[0]
            if _katakana(w.surface):
                kana = lemma
            else:
                kana = kata_to_hira(READING_FIXES.get(w.surface) or f.lForm or f.kana or "")
            entry = dic.find(lemma, kana, w.surface)
            if not entry:
                continue
            if not _kanji(w.surface):
                readings = [kata_to_hira(r) for r in entry["r"]]
                plain = kata_to_hira(w.surface)
                if f.pos1 in ("動詞", "形容詞"):
                    if not any(r[:1] == plain[:1] for r in readings):
                        continue
                elif plain not in readings:
                    continue
            nxt = toks[i][2] if i < len(toks) else None
            if w.surface == "いけ" and nxt is not None and nxt.surface.startswith("な"):
                continue
            # A name before さん, ちゃん, 君: never glossed by its sound (りょうちゃん).
            if nxt is not None and nxt.surface in ("さん", "ちゃん", "くん", "君", "様", "さま") and not _kanji(w.surface):
                continue
            if lemma == "無い" and not _kanji(w.surface):  # ない, なきゃ: grammar, not vocabulary
                continue
            if _kanji(w.surface) and entry["k"]:
                head = _spelling(entry, lemma, w.surface)
            else:
                head = kana if kana in entry["r"] else entry["r"][0]
            reading = kana if kana in entry["r"] else entry["r"][0]
            out.append([start, end, head, "" if reading == head else reading, gloss(entry)])
    return out


def load_words(path: Path) -> dict[str, list[Word]]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_words(path: Path, table: dict[str, list[Word]]) -> None:
    lines = ["{"]
    items = sorted(table.items())
    for i, (k, v) in enumerate(items):
        comma = "," if i < len(items) - 1 else ""
        lines.append(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}{comma}")
    lines.append("}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def fill_words(sentences: list[str], path: Path, jmdict: Path, known: dict | None = None) -> int:
    """Look up the words of each sentence that has none in `path` (or in `known`) and save them to `path`."""
    table = load_words(path)
    missing = [s for s in dict.fromkeys(sentences) if s not in table and s not in (known or {})]
    if not missing:
        return 0
    tagger, dic = make_tagger(), Dictionary(fetch_jmdict(jmdict))
    for s in missing:
        table[s] = words(s, tagger, dic)
    save_words(path, table)
    return len(missing)
