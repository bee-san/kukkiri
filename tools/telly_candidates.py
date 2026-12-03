#!/usr/bin/env python3
"""
Candidate i+1 sentences for Kukkiri's vocab cards, from a Telly library.

Telly (https://github.com/bee-san/telly) keeps every spoken line of the anime in your
library, with the words in it and when it is said. This tool finds the lines each vocab
word is said in and writes the best few per word as candidates for
`tools/apply_i1_sentences.py`. Each candidate says where its audio is, and
`tools/sentence_audio.py` cuts the clips the deck ends up using.

Telly's files are only read: `telly.sqlite` (episodes and their rips),
`telly-lines.sqlite` (lines and their words) and `subtitles/` (where a caption breaks).

A line is a candidate when it is one person speaking: no songs, sound descriptions,
speaker names or captions that run on into the next, nothing a machine transcribed,
and no other line said over it. A song the captions don't mark is left out where
Telly knows the opening or ending is playing, and where its words come round again
in other episodes of the show. A word is found by the dictionary form Telly saved
for it and by how IPADIC reads the line (Telly keeps no word for 私 or 気にする),
and only where the line writes it with its kanji, clear of any other kanji.

Needs `fugashi` and `ipadic` (`pip install fugashi ipadic`).
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from apply_i1_sentences import deck_lemma
from kukkiri.jp import KANJI_RE, kata_to_hira

# Room for an episode's lines among telly-lines.sqlite's rowids.
PER_EPISODE = 1_000_000
# What a clip plays before and after its line, as Telly's cards do.
PADDING = 0.25
MAX_CLIP = 12.0
# How long an ending runs from where Telly has it starting.
ENDING = 100.0
# A line this long that comes round in this many episodes of a show is its opening, its ending or its narration.
REFRAIN_LENGTH, REFRAIN_EPISODES = 8, 3

KANJI_RUN = r"[\u4e00-\u9fff\u3400-\u4dbf々〆ヶヵ]+"
RUNS_RE = re.compile(rf"{KANJI_RUN}|[^\u4e00-\u9fff\u3400-\u4dbf々〆ヶヵ]+")
KANA_RE = re.compile(r"[\u3041-\u3096\u30a1-\u30fa]")
KANJI_CHAR_RE = re.compile(KANJI_RUN)
# Kana, kanji and the punctuation of speech. Brackets, notes, arrows, digits and Latin
# letters mark what isn't one person speaking a whole line, or what can't be read aloud one way.
SPOKEN_RE = re.compile(r"[\u3041-\u3096\u30a1-\u30fc\u4e00-\u9fff\u3400-\u4dbf々〆、。！？!?…‥～〜 \u3000—―]+")
KATAKANA_WORD_RE = re.compile(r"[\u30a1-\u30fc]{2,}")
INVISIBLE = "\u200e\u200f\ufeff"
SPACES = " \u3000"
NAN_BEFORE = set("だでどとてのならじ")


def kanji_of(text: str) -> str:
    return "".join(KANJI_RE.findall(text))


def stands_clear(text: str, start: int, end: int) -> bool:
    """Whether the word from `start` to `end` isn't a piece of a longer run of kanji: 人目 in 一人目, 田 in a name."""
    kanji = KANJI_CHAR_RE.fullmatch
    before = start > 0 and kanji(text[start - 1]) and kanji(text[start])
    after = end < len(text) and kanji(text[end - 1]) and kanji(text[end])
    return not (before or after)


# ---- The deck ----


class Deck:
    """Kukkiri's kanji and vocab, and where each comes in the curriculum."""

    def __init__(self, curriculum: dict):
        self.vocab: dict[str, dict] = {}
        self.vocab_pos: dict[str, int] = {}
        self.kanji_pos: dict[str, int] = {}
        self.kanji_level: dict[str, int] = {}
        for i, item in enumerate(curriculum["items"]):
            if item["kind"] == "kanji":
                self.kanji_pos[item["kanji"]] = i
                self.kanji_level[item["kanji"]] = item["level"]
            else:
                self.vocab[item["expr"]] = item
                self.vocab_pos[item["expr"]] = i
        self.exprs = set(self.vocab)


# ---- Telly's library ----


def read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


def load_episodes(telly: Path) -> dict[int, dict]:
    """The episodes whose lines can be trusted: synced, and written by people."""
    db = read_only(telly / "telly.sqlite")
    db.row_factory = sqlite3.Row
    rows = db.execute(
        "SELECT e.id, e.show_id, e.number, e.path, e.play_path, e.media_state, e.audio_index, e.subs_nudge_ms,"
        " e.subs_detail, e.ending_at, o.start AS op_start, o.end AS op_end, o.ed_start, o.ed_end, s.title"
        " FROM episodes e JOIN shows s ON s.id = e.show_id LEFT JOIN openings o ON o.episode_id = e.id"
        " WHERE e.subs_state = 'synced' AND e.subs_detail NOT LIKE '%machine-made%'"
        " AND (e.subs_score IS NULL OR e.subs_score >= 0.8)"
    )
    episodes = {}
    for r in rows:
        # Telly's own copy when it has one, else the rip, whose Japanese track is found when the clip is cut.
        ready = r["media_state"] == "ready" and r["play_path"]
        songs = [(r["op_start"], r["op_end"]), (r["ed_start"], r["ed_end"])]
        if r["ending_at"] is not None:
            songs.append((r["ending_at"], r["ending_at"] + ENDING))
        episodes[r["id"]] = {
            "show_id": r["show_id"],
            "show": r["title"],
            "number": r["number"],
            "video": r["play_path"] if ready else r["path"],
            "track": r["audio_index"] if ready else None,
            "nudge": r["subs_nudge_ms"] / 1000,
            # Telly matched these subtitles' timing to this very rip. A file you put beside
            # a rip it takes as it is, and one timed to another release plays the wrong line.
            "timed": "matched" in r["subs_detail"],
            # Where Telly knows the opening and the ending play.
            "songs": [(a, b) for a, b in songs if a is not None and b is not None],
        }
    db.close()
    return episodes


def caption_breaks(telly: Path, episode_id: int) -> list[list[int]] | None:
    """For each spoken line of an episode, the places in its text (without them) a caption row ended."""
    try:
        lines = json.loads((telly / "subtitles" / f"{episode_id}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    out = []
    for line in lines:
        if line.get("sign"):
            continue
        at, breaks = 0, []
        for row in line["text"].split("\n")[:-1]:
            at += len(row)
            breaks.append(at)
        out.append(breaks)
    return out


def telly_words(packed: str, raw: str) -> list[tuple[str, int, int]]:
    """A line's words as Telly's index keeps them: (headword, start, end), in characters."""
    data = raw.encode("utf-8")
    out = []
    for row in packed.split("\n"):
        parts = row.split(" ")
        if len(parts) == 4:
            start, end = int(parts[2]), int(parts[3])
            out.append((parts[0], len(data[:start].decode("utf-8", "ignore")), len(data[:end].decode("utf-8", "ignore"))))
    return out


def tidy(raw: str, breaks: list[int]) -> tuple[str, list[int]]:
    """The line as a card shows it, a space where a caption row ended, and where each of raw's characters went."""
    out: list[str] = []
    where = []
    for i, ch in enumerate(raw):
        if i in breaks and out and out[-1] not in SPACES and ch not in SPACES:
            # Kanji on both sides is a row that ended inside a word (山 / 田さん): it's joined up again.
            if not (KANJI_CHAR_RE.fullmatch(out[-1]) and KANJI_CHAR_RE.fullmatch(ch)):
                out.append(" ")
        where.append(len(out))
        if ch not in INVISIBLE:
            out.append(ch)
    where.append(len(out))
    text = "".join(out)
    lead = len(text) - len(text.lstrip(SPACES))
    text = text.strip(SPACES)
    return text, [min(max(w - lead, 0), len(text)) for w in where]


# ---- Reading a line ----


class Reader:
    """IPADIC's reading of a line, as Telly's own word splitting has it."""

    def __init__(self):
        import fugashi
        import ipadic

        self.tagger = fugashi.GenericTagger(ipadic.MECAB_ARGS)

    def tokens(self, text: str) -> list[dict]:
        out = []
        at = 0
        for node in self.tagger(text):
            at = text.index(node.surface, at)
            f = node.feature
            out.append({
                "surface": node.surface,
                "start": at,
                "end": at + len(node.surface),
                "pos": f[0],
                "pos2": f[1],
                "pos3": f[2] if len(f) > 2 else "",
                "form": f[5] if len(f) > 5 else "",
                "base": f[6] if len(f) > 6 and f[6] != "*" else node.surface,
                "reading": kata_to_hira(f[7]) if len(f) > 7 and f[7] != "*" else "",
            })
            at += len(node.surface)
        return out


def is_ending(token: dict) -> bool:
    """Whether a token carries on the verb or adjective before it (た, ない, られる, て, and the て of てた)."""
    if token["pos"] == "助動詞":
        return True
    if token["pos"] == "動詞":
        return token["pos2"] == "接尾" or token["base"] in ("てる", "でる")
    return token["pos"] == "助詞" and token["pos2"] == "接続助詞" and token["surface"] in ("て", "で", "ば")


def stands_alone(token: dict, before: dict | None) -> bool:
    """Whether a token is a word said for itself, not a suffix, a counter, a number or someone's name
    (a place's name is a word: 日本, 東京). IPADIC takes 者 in あの者 for a suffix (しゃ), but a
    suffix hangs on the noun before it: with none there, it's a word."""
    if token["pos"] in ("名詞", "動詞", "形容詞"):
        if token["pos2"] == "接尾":
            return before is None or before["pos"] != "名詞" or before["end"] != token["start"]
        return token["pos2"] not in ("非自立", "数") and token["pos3"] != "人名"
    return token["pos"] in ("副詞", "連体詞", "接続詞")


# Said after a whole clause, not endings of the word before it: 終わりだ, 可愛いです, 嫌がってたじゃん.
CLAUSE_ENDINGS = {"だ", "です", "じゃん", "らしい"}


def ends_clause(token: dict, before: dict) -> bool:
    """Whether a token is said after the clause, not as an ending of the word before it. IPADIC gives
    the past だ of 込んだ the copula's base, but it follows a verb's 連用タ接続 form; でし in ませんでした follows ん."""
    return token["base"] in CLAUSE_ENDINGS and not before["form"].startswith("連用タ接続") and before["base"] not in ("ん", "ぬ")


I_AND_E_ROWS ="いきぎしじちぢにひびぴみりえけげせぜてでねへべぺめれ"


def sokuon_verbs(expr: str, surface: str, deck: Deck) -> list[str]:
    """The deck verbs a form with っ could be, the most common first: 行って is 行く or 行う,
    通って is 通る or 通う. Nothing in the line says which, and neither Telly's dictionary
    nor IPADIC can be trusted to: both take 行ってきます for 行う."""
    stem = expr[:-1]
    if expr[-1] not in "うつるく" or not surface.startswith(stem + "っ"):
        return [expr]

    def has_form(verb: str) -> bool:
        # Of the verbs in く only 行く has one. One in る has when it can't be a る-dropping verb:
        # 通る (とおる) has, 経る (へる) is taken not to.
        if verb[-1] == "く":
            return verb.endswith("行く")
        return verb[-1] != "る" or deck.vocab[verb]["primary_reading"][-2:-1] not in I_AND_E_ROWS

    verbs = [stem + end for end in "うつるく" if stem + end in deck.vocab and has_form(stem + end)]
    return sorted(verbs, key=lambda v: deck.vocab[v].get("jiten_rank") or float("inf")) or [expr]


def find_in_tokens(tokens: list[dict], exprs: set[str], longest: int) -> list[tuple[str, int, int]]:
    """Deck words found in IPADIC's tokens: (expr, start, end). Telly keeps no headword
    for a pronoun (私) or for words that make one together (気 に する), so its index alone misses them.
    A run of tokens is a word when their text is it, or is with the last in its dictionary form."""
    found = []
    for i, first in enumerate(tokens):
        text = ""
        for j in range(i, len(tokens)):
            if j > i and tokens[j]["start"] != tokens[j - 1]["end"]:
                break
            as_base = text + tokens[j]["base"]
            text += tokens[j]["surface"]
            if len(text) > longest and len(as_base) > longest:
                break
            if i == j and not stands_alone(first, tokens[i - 1] if i else None):
                continue
            # A verb's stem is the verb, not the noun written the same: 守り in 守ります is 守る.
            stem = i == j and first["pos"] == "動詞" and first["form"].startswith("連用")
            if text in exprs and not stem:
                found.append((text, first["start"], tokens[j]["end"]))
            elif as_base in exprs:
                end = j
                while (
                    end + 1 < len(tokens)
                    and tokens[end + 1]["start"] == tokens[end]["end"]
                    and is_ending(tokens[end + 1])
                    and not ends_clause(tokens[end + 1], tokens[end])
                ):
                    end += 1
                found.append((as_base, first["start"], tokens[end]["end"]))
    return found


def left_out_words(
    tokens: list[dict], words: list[tuple[str, int, int]], found: list[tuple[str, int, int]]
) -> list[tuple[str, int, int]]:
    """The words a line writes with kanji that Telly keeps no headword for (何): the longest deck word found
    there, or IPADIC's dictionary form. Numbers and people's names aren't words to teach."""
    out = []
    for t in tokens:
        if not KANJI_RE.search(t["surface"]) or t["pos2"] == "数" or t["pos3"] == "人名":
            continue
        if any(start < t["end"] and t["start"] < end for _, start, end in words):
            continue
        over = [w for w in found if w[1] <= t["start"] and t["end"] <= w[2]]
        out.append(max(over, key=lambda w: w[2] - w[1]) if over else (t["base"], t["start"], t["end"]))
    return list(dict.fromkeys(out))


def split_ruby(surface: str, reading: str) -> list[tuple[str, str]]:
    """A word cut into kana and the kanji each part of its reading belongs to:
    思い出し (おもいだし) is 思 (おも), い, 出 (だ) and し."""
    runs = RUNS_RE.findall(surface)
    kanji = [bool(re.fullmatch(KANJI_RUN, run)) for run in runs]
    if not reading or not any(kanji):
        return [(surface, "")]
    pattern = "".join("(.+)" if k else re.escape(kata_to_hira(run)) for run, k in zip(runs, kanji))
    match = re.fullmatch(pattern, reading)
    if not match:
        return [(surface, reading)]
    groups = iter(match.groups())
    return [(run, next(groups) if k else "") for run, k in zip(runs, kanji)]


def parse_furigana(furigana: str) -> list[tuple[str, str]]:
    """Anki's 思[おも]い 出[で] as (text, reading) pairs."""
    out = []
    for part in furigana.split(" "):
        while match := re.match(r"([^\[\]]+)\[([^\[\]]+)\]", part):
            out.append((match.group(1), match.group(2)))
            part = part[match.end():]
        if part:
            out.append((part, ""))
    return out


def read_as(tokens: list[dict], start: int, end: int, item: dict) -> str:
    """How IPADIC reads a deck word from `start` to `end`, or nothing when it can't say:
    it has to know the word whole, as one token with all of its kanji."""
    inside = [t for t in tokens if t["start"] >= start and t["end"] <= end]
    if not inside or inside[0]["start"] != start or inside[-1]["end"] != end:
        return ""
    if kanji_of(inside[0]["surface"]) != kanji_of(item["expr"]) or not inside[0]["reading"]:
        return ""
    return "".join(t["reading"] or kata_to_hira(t["surface"]) for t in inside)


def reads_as(here: str, reading: str, inflected: bool) -> bool:
    """Whether a word read `here` in a line has this dictionary reading."""
    return here.startswith(reading[:-1]) if inflected else here == reading


def lay_reading(surface: str, parts: list[tuple[str, str]]) -> list[tuple[int, str, str]] | None:
    """A card's readings over its word as a line has it: 敵[かな]わない over 敵わなくて."""
    out, at = [], 0
    for part, reading in parts:
        if not reading:
            continue
        found = surface.find(part, at)
        if found < 0:
            return None
        if found > at:
            out.append((at, surface[at:found], ""))
        out.append((found, part, reading))
        at = found + len(part)
    if at < len(surface):
        out.append((at, surface[at:], ""))
    return out


def furigana_segments(text: str, tokens: list[dict], deck_spans: list[tuple[str, int, int]], deck: Deck) -> list[tuple[int, str, str]]:
    """The line as (start, text, reading) pieces. A deck word reads as its card says, the
    rest as IPADIC has it. Where IPADIC reads a deck word another way the card takes, it is
    wrong three times in four (者 as しゃ, 今 as こん, 他 as た), so the card is kept to."""
    pieces: list[tuple[int, str, str]] = []
    taken: list[tuple[int, int]] = []
    for expr, start, end in sorted(deck_spans, key=lambda s: s[1] - s[2]):
        surface = text[start:end]
        if kanji_of(surface) != kanji_of(expr) or any(start < e and s < end for s, e in taken):
            continue
        # 来る is read く, き or こ by what follows it, which IPADIC knows and the card doesn't.
        if surface != expr and expr.endswith("来る") and not surface.endswith("来る"):
            continue
        # So is 何: なに or なん.
        if expr == "何":
            continue
        laid = lay_reading(surface, parse_furigana(deck.vocab[expr]["furigana"]))
        if laid is None:
            continue
        taken.append((start, end))
        pieces.extend((start + at, part, reading) for at, part, reading in laid)
    at = 0
    for token in tokens:
        if any(token["start"] < e and s < token["end"] for s, e in taken):
            continue
        at = token["start"]
        reading = token["reading"]
        # 何 is said なん before だ, で, と, の, な and the like (何の, 何て, 何です, 何なの, 何らか), where IPADIC
        # often reads なに
        if token["surface"] == "何" and text[token["end"]:token["end"] + 1] in NAN_BEFORE:
            reading = "なん"
        for part, reading in split_ruby(token["surface"], reading):
            pieces.append((at, part, reading))
            at += len(part)
    pieces.sort()
    # What lies between the pieces: the spaces IPADIC passes over.
    out, at = [], 0
    for start, part, reading in pieces:
        if start > at:
            out.append((at, text[at:start], ""))
        out.append((start, part, reading))
        at = start + len(part)
    if at < len(text):
        out.append((at, text[at:], ""))
    return out


def sentence_furigana(text: str, pieces: list[tuple[int, str, str]], bold: tuple[int, int]) -> str:
    """Anki's furigana for the line, the word in bold. A reading's base starts after a
    space or a tag, so each gets a space before it that Anki takes out again."""
    cuts = sorted(set(bold))
    out: list[str] = []

    def write(start: int, part: str, reading: str) -> None:
        if start in cuts:
            out.append("<b>" if start == bold[0] else "</b>")
        if reading:
            if out and not out[-1].endswith(">"):
                out.append(" ")
            out.append(f"{html.escape(part)}[{html.escape(reading)}]")
        elif part:
            out.append(html.escape(part))

    for start, part, reading in pieces:
        inner = [c for c in cuts if start < c < start + len(part)]
        if not inner:
            write(start, part, reading)
            continue
        # The word starts or ends inside this piece: its reading can't be split, so it goes without.
        at = start
        for cut in inner + [start + len(part)]:
            write(at, text[at:cut], "")
            at = cut
    if bold[1] == len(text):
        out.append("</b>")
    return "".join(out)


# ---- Choosing ----


def quality(text: str, seconds: float, rows: int, words: int, tokens: list[dict], off_reading: bool, times: int, around: str) -> float:
    """How far a line is from a good card sentence; lower is better."""
    length = len(re.sub(r"[ \u3000]", "", text))
    penalty = (7 - length) * 1.5 if length < 7 else max(0, length - 20) * 0.5
    # Names and loanwords are words to learn too, though no kanji says so.
    penalty += min(2, len(KATAKANA_WORD_RE.findall(around)))
    penalty += 1.5 * (rows > 1)
    penalty += seconds < 1.2 or seconds > 6
    # A word with nothing around it has no context; a long run of them is hard going.
    penalty += 2 if words <= 1 else max(0, words - 6)
    said = [t for t in tokens if t["pos"] != "記号"]
    if said and said[-1]["pos"] == "助詞":
        # A line that ends on a particle carries on in the next one.
        penalty += {"終助詞": 0, "接続助詞": 1.5, "副助詞／並立助詞／終助詞": 0}.get(said[-1]["pos2"], 3)
    # A line that trails off, or stops and starts, is less of a sentence.
    penalty += text.rstrip(SPACES).endswith(("…", "‥")) + max(0, text.count("…") + text.count("‥") - 1)
    penalty += 3 * off_reading + 2 * (times > 1)
    return penalty


def main() -> None:
    parser = argparse.ArgumentParser(description="Write candidate i+1 sentences for Kukkiri from a Telly library.")
    parser.add_argument("--telly", type=Path, default=Path(os.environ.get("LOCALAPPDATA", "")) / "Telly", help="Telly's data folder")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum.json"))
    parser.add_argument("--out", type=Path, default=Path("data/i1_candidates.jsonl"))
    parser.add_argument("--per-word", type=int, default=20, help="Candidates to keep for each word")
    parser.add_argument("--per-show", type=int, default=6, help="How many of a word's candidates one show may give")
    parser.add_argument("--max-defer-levels", type=int, default=2, help="As given to apply_i1_sentences.py: sentences a word can wait that long for come before those it can't")
    parser.add_argument("--count-kana", action="store_true", help="Count the words a line writes in kana as words it needs, as apply_i1_sentences.py --count-kana does")
    args = parser.parse_args()

    deck = Deck(json.loads(args.curriculum.read_text(encoding="utf-8")))
    episodes = load_episodes(args.telly)
    lines_db = read_only(args.telly / "telly-lines.sqlite")
    reader = Reader()
    longest = max(len(e) for e in deck.exprs)
    kana = None
    if args.count_kana:
        from kana_words import KanaCounter, load_kana_meanings

        kana = KanaCounter(load_kana_meanings(), {e: v["primary_reading"] for e, v in deck.vocab.items()})

    # Each show's refrains: its opening, ending and narration come round again, episode after episode.
    heard: dict[tuple[int, str], list[int]] = {}
    for rowid, raw in lines_db.execute("SELECT rowid, text FROM lines"):
        episode = episodes.get(rowid // PER_EPISODE)
        if episode and len(raw) >= REFRAIN_LENGTH:
            last = heard.setdefault((episode["show_id"], raw), [0, 0])
            if last[0] != rowid // PER_EPISODE:
                last[0] = rowid // PER_EPISODE
                last[1] += 1
    refrains = {line for line, (_, times) in heard.items() if times >= REFRAIN_EPISODES}
    del heard

    kept: dict[str, list[tuple]] = defaultdict(list)
    counts = Counter()

    def prune(expr: str, to: int) -> None:
        kept[expr].sort(key=lambda c: c[0])
        del kept[expr][to:]

    for episode_id, episode in episodes.items():
        rows = lines_db.execute(
            "SELECT rowid, words, text, start_s, end_s FROM lines WHERE rowid >= ? AND rowid < ? ORDER BY rowid",
            (episode_id * PER_EPISODE, (episode_id + 1) * PER_EPISODE),
        ).fetchall()
        breaks = caption_breaks(args.telly, episode_id)
        if breaks is None or len(breaks) != len(rows):
            breaks = [[] for _ in rows]
        counts["lines"] += len(rows)
        for n, (rowid, packed, raw, start, end) in enumerate(rows):
            seconds = end - start
            # Someone else's line said over this one would be in its audio.
            if (n > 0 and rows[n - 1][4] > start + 0.05) or (n + 1 < len(rows) and rows[n + 1][3] < end - 0.05):
                continue
            if (episode["show_id"], raw) in refrains or any(a <= (start + end) / 2 <= b for a, b in episode["songs"]):
                continue
            text, where = tidy(raw, breaks[n])
            length = len(re.sub(r"[ \u3000]", "", text))
            if not SPOKEN_RE.fullmatch(text) or not KANA_RE.search(text) or text.endswith(("—", "―")):
                continue
            # Under 3 characters a second is sung or drawn out; over 12, the timing is off.
            if not (4 <= length <= 30 and 0.9 <= seconds <= 8 and 3 <= length / seconds <= 12):
                continue
            counts["spoken"] += 1
            tokens = reader.tokens(text)
            words = [(head, where[s], where[e]) for head, s, e in telly_words(packed, raw)]
            # A form that could be two verbs counts, among the line's words, as the commoner one.
            words = [(sokuon_verbs(head, text[s:e], deck)[0] if head in deck.vocab else head, s, e) for head, s, e in words]
            # Telly finds a word however it's written; a card for its kanji wants them on the page.
            found = [w for w in words if w[0] in deck.exprs and kanji_of(text[w[1]:w[2]]) == kanji_of(w[0])]
            in_tokens = find_in_tokens(tokens, deck.exprs, longest)
            found += in_tokens
            left_out = left_out_words(tokens, words, in_tokens)
            # A word found both ways is one word, and a piece of a longer run of kanji is none.
            # Nor is a form that could be two verbs an example of either.
            spans: dict[tuple[str, int], tuple[str, int, int]] = {}
            for expr, a, b in found:
                if not stands_clear(text, a, b) or len(sokuon_verbs(expr, text[a:b], deck)) > 1:
                    continue
                if (expr, a) not in spans or b > spans[expr, a][2]:
                    spans[expr, a] = (expr, a, b)
            targets = list(spans.values())
            if not targets:
                continue
            # Every deck word in the line gets its card's reading, whether or not the line is a candidate for it.
            deck_words = tuple(set(targets) | {w for w in words if w[0] in deck.vocab and stands_clear(text, w[1], w[2])})
            kanji = set(KANJI_RE.findall(text))
            for expr, a, b in targets:
                item = deck.vocab[expr]
                # The words the line writes with kanji, besides the one it's a candidate for.
                others = [head for head, s, e in words + left_out if KANJI_RE.search(text[s:e]) and (e <= a or s >= b)]
                needs = [deck_lemma(w, deck.exprs) for w in others]
                if kana:
                    needs += [deck_lemma(w, deck.exprs) for w in kana.words(tokens, [(a, b)]) if w != expr]
                never = sum(1 for w in needs if w is None) + sum(1 for k in kanji if k not in deck.kanji_pos)
                levels = [deck.vocab[w]["level"] for w in needs if w] + [deck.kanji_level[k] for k in kanji if k in deck.kanji_level]
                late = sum(1 for lvl in levels if lvl > item["level"] + args.max_defer_levels)
                # Sentences the word can have where it stands come first, then those it
                # can wait for (the soonest first), then those with the fewest words it never gets.
                if never == 0:
                    ready = max([deck.vocab_pos[w] for w in needs] + [deck.kanji_pos[k] for k in kanji], default=0)
                if never == 0 and ready < deck.vocab_pos[expr]:
                    order = (0, 0, 0, 0)
                elif never == 0 and late == 0:
                    order = (1, 0, 0, max(levels))
                else:
                    order = (2, never, late, 0)
                here = read_as(tokens, a, b, item)
                off_reading = bool(here) and not reads_as(here, item["primary_reading"], text[a:b] != expr)
                times = sum(1 for t in targets if t[0] == expr)
                score = quality(text, seconds, len(breaks[n]) + 1, len(words), tokens, off_reading, times, text[:a] + " " + text[b:])
                jitter = hashlib.sha1(f"{expr}{rowid}".encode()).hexdigest()[:6]
                # Among sentences as readable, one whose audio is sure to be its own comes first.
                kept[expr].append((order + (not episode["timed"], score, jitter), rowid, text, a, b, start, end, tuple([expr] + others), deck_words))
                if len(kept[expr]) > 8 * args.per_word:
                    prune(expr, 4 * args.per_word)

    written = 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as out:
        for expr in deck.vocab:
            prune(expr, len(kept[expr]))
            seen: set[str] = set()
            shows = Counter()
            chosen, spare = [], []
            for candidate in kept[expr]:
                show = episodes[candidate[1] // PER_EPISODE]["show"]
                if candidate[2] in seen:
                    continue
                seen.add(candidate[2])
                # One long show doesn't crowd the rest out, unless the word has few lines anywhere.
                (chosen if shows[show] < args.per_show else spare).append(candidate)
                shows[show] += 1
            chosen = sorted(chosen + spare[: max(0, args.per_word - len(chosen))])[: args.per_word]
            for _, rowid, text, a, b, start, end, words, deck_spans in chosen:
                episode = episodes[rowid // PER_EPISODE]
                tokens = reader.tokens(text)
                clip_start = max(0.0, start + episode["nudge"] - PADDING)
                clip_end = min(end + episode["nudge"] + PADDING, clip_start + MAX_CLIP)
                name = hashlib.sha1(f"{episode['show']}|{episode['number']}|{clip_start:.3f}|{clip_end:.3f}".encode()).hexdigest()[:12]
                pieces = furigana_segments(text, tokens, list(deck_spans), deck)
                out.write(json.dumps({
                    "Expression": expr,
                    "Sentence": f"{html.escape(text[:a])}<b>{html.escape(text[a:b])}</b>{html.escape(text[b:])}",
                    "SentenceFurigana": sentence_furigana(text, pieces, (a, b)),
                    "SentenceAudio": f"[sound:kukkiri_sent_{name}.opus]",
                    "Words": list(words),
                    "Clip": {
                        "show": episode["show"],
                        "episode": episode["number"],
                        "video": episode["video"],
                        "track": episode["track"],
                        "timed": episode["timed"],
                        "start": round(clip_start, 3),
                        "end": round(clip_end, 3),
                    },
                }, ensure_ascii=False) + "\n")
                written += 1
            counts["words with candidates"] += bool(chosen)

    print(f"{counts['lines']} lines in {len(episodes)} episodes, {counts['spoken']} of them one person speaking")
    print(f"Wrote {written} candidates for {counts['words with candidates']} of {len(deck.vocab)} words to {args.out}")



if __name__ == "__main__":
    main()
