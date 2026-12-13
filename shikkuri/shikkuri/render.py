"""Turning content into Anki note fields and card templates."""

from __future__ import annotations

import json
from dataclasses import dataclass

from .audio import audio_name
from .content import TRAP, BuildItem, CatchItem, Content, ContrastItem, ContrastSet, MeetItem, Option, Point
from .corpus import Corpus
from .curriculum import Plan
from .ruby import Segments, slice_segments, to_ruby_html
from .source import grammar_url
from . import TEMPLATE_DIR

POINT_MODEL = "shikkuri_grammar"
CONTRAST_MODEL = "shikkuri_contrast"
POINT_FIELDS = [
    "Key", "Title", "Expression", "JLPT", "Level", "Register", "Idea", "Shape", "Notes", "English",
    "Examples", "Link", "Pool", "Build", "Meta",
]
CONTRAST_FIELDS = ["Key", "Title", "Members", "Rule", "Links", "Pool", "Meta"]


def json_field(obj) -> str:
    """JSON that is safe inside <script type="application/json"> in a card template."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def _read(name: str) -> str:
    return (TEMPLATE_DIR / name).read_text(encoding="utf-8")


def _script(call: str) -> str:
    return "<script>\n" + _read("core.js") + "\nSK." + call + "();\n</script>"


def css() -> str:
    return _read("card.css")


def point_templates() -> list[dict]:
    data = _read("point_data.html")
    build_data = data + '<script type="application/json" id="sk-build">{{Build}}</script>\n'
    return [
        {"name": "Meet", "qfmt": data + _script("meetFront"), "afmt": data + _script("meetBack")},
        {"name": "Catch", "qfmt": data + _script("catchFront"), "afmt": data + _script("catchBack")},
        {
            # Only notes with Build sentences get this card: Anki skips a card whose front is empty.
            "name": "Build",
            "qfmt": "{{#Build}}" + build_data + _script("buildFront") + "{{/Build}}",
            "afmt": build_data + _script("buildBack"),
        },
    ]


def contrast_templates() -> list[dict]:
    data = _read("point_data.html")
    return [{"name": "Tell apart", "qfmt": data + _script("contrastFront"), "afmt": data + _script("contrastBack")}]


@dataclass
class Sentences:
    corpus: Corpus
    readings: dict[str, Segments]
    # sentence text -> media file name, for the sentences that have a recording
    audio: dict[str, str] | None = None
    # sentence text -> [[start, end, headword, reading, gloss]], for tap-to-look-up
    words: dict | None = None

    def sound(self, ja: str) -> dict:
        name = (self.audio or {}).get(ja)
        return {"au": name} if name else {}

    def look(self, ja: str) -> dict:
        found = (self.words or {}).get(ja)
        return {"w": found} if found else {}

    def segs(self, src: str, ja: str) -> Segments:
        # readings.json also holds hand-corrected furigana for a quoted sentence, which wins over the source's.
        if src == "deck" or ja in self.readings:
            return self.readings[ja]
        found = self.corpus.sentence(src, ja)
        assert found is not None, ja
        return found


# Words that are themselves the grammar a card tests, beyond what the point's expression spells.
GRAMMAR_WORDS = {"過ぎる", "食べすぎ", "食べ過ぎる", "昔のまま", "かまう", "構う", "よろしい", "らしくない"}


def _front_hidden(p: Point, words: list, hl: list[int]) -> list[int]:
    """Indexes of the words inside the marked part that would give the answer away on the front:
    the point's own grammar (はず, まま, ことになる...). Other words there stay tappable."""
    expr = p.expression + ("よい良い" if "いい" in p.expression else "")
    out = []
    for i, w in enumerate(words):
        if w[0] >= hl[0] and w[1] <= hl[1]:
            if w[2] in GRAMMAR_WORDS or any(len(x) >= 2 and x in expr for x in (w[2], w[3])):
                out.append(i)
    return out


def _catch_item(item: CatchItem, sents: Sentences, p: Point) -> dict:
    start = item.ja.index(item.hl)
    options = [] if not item.ok else [{"t": item.ok, "k": 1}] + [
        {"t": o.text, **({"w": o.twin} if o.twin and o.twin != TRAP else {}), **({"y": o.why} if o.why else {})}
        for o in item.no
    ]
    out = {
        "s": sents.segs(item.src, item.ja),
        "h": [start, start + len(item.hl)],
        "e": item.en,
        "q": item.q,
        "o": options,
        **({"r": 1} if not item.ok else {}),
        **sents.sound(item.ja),
        **sents.look(item.ja),
    }
    if "w" in out:
        out["x"] = _front_hidden(p, out["w"], out["h"])
    if item.why:
        out["y"] = item.why
    if sents.corpus.credit(item.src):
        out["c"] = sents.corpus.credit(item.src)
    return out


def _sound_refs(*items) -> str:
    """[sound:] references for a note's recordings, in a field no card shows. Anki exports and keeps
    only media that some field refers to, and the card script plays them from the JSON."""
    names = []
    for group in items:
        for it in group:
            if it.get("au") and it["au"] not in names:
                names.append(it["au"])
    return "".join(f"[sound:{n}]" for n in names)


def _meet_item(item: MeetItem, sents: Sentences, p: Point) -> dict:
    start = item.ja.index(item.hl)
    out = {"s": sents.segs(item.src, item.ja), "h": [start, start + len(item.hl)], "e": item.en, **sents.sound(item.ja), **sents.look(item.ja)}
    if "w" in out:
        out["x"] = _front_hidden(p, out["w"], out["h"])
    if sents.corpus.credit(item.src):
        out["c"] = sents.corpus.credit(item.src)
    return out


def _build_item(item: BuildItem, sents: Sentences) -> dict:
    full = sents.readings[item.sentence]
    b0, b1 = len(item.before), len(item.before) + len(item.answers[0])
    return {
        "c": item.cue,
        "b": slice_segments(full, 0, b0),
        "a": slice_segments(full, b1, len(item.sentence)),
        "f": full,
        "h": [b0, b1],
        "ans": item.answers,
        "also": item.also,
        **({"y": item.why} if item.why else {}),
        **({"n": item.note} if item.note else {}),
        **({"an": item.also_notes} if item.also_notes else {}),
        **({"cl": [{"t": x.text, "n": x.note} for x in item.close]} if item.close else {}),
        **sents.sound(item.sentence),
        **sents.look(item.sentence),
    }


def _contrast_item(item: ContrastItem, sents: Sentences) -> dict:
    opts = []
    for opt, ok in [(item.ok, True)] + [(o, False) for o in item.no]:
        sentence = item.sentence(opt)
        full = sents.readings[sentence]
        b0, b1 = len(item.before), len(item.before) + len(opt.text)
        o = {"t": opt.text, "s": slice_segments(full, b0, b1), "f": full, "h": [b0, b1]}
        if ok:
            o["k"] = 1
        if opt.twin:
            o["m"] = opt.twin
        if opt.why:
            o["y"] = opt.why
        o.update(sents.look(sentence))
        opts.append(o)
    first_full = sents.readings[item.sentence(item.ok)]
    return {
        "b": slice_segments(first_full, 0, len(item.before)),
        "a": slice_segments(first_full, len(item.before) + len(item.ok.text), len(item.sentence(item.ok))),
        "o": opts,
        "e": item.en,
        **sents.sound(item.sentence(item.ok)),
        **sents.look(item.sentence(item.ok)),
    }


def point_fields(p: Point, content: Content, plan: Plan, sents: Sentences, *, public: bool) -> dict[str, str]:
    from .corpus import PUBLIC_SOURCES

    catch = [c for c in p.catch if not public or c.src in PUBLIC_SOURCES]
    meet = [_meet_item(m, sents, p) for m in p.meet_items if not public or m.src in PUBLIC_SOURCES]
    pool = [_catch_item(c, sents, p) for c in catch]
    build = [_build_item(b, sents) for b in p.build]
    twins = {}
    for t in sorted(set(p.twins) | {o.twin for c in catch for o in c.no if o.twin and o.twin != TRAP}):
        twins[t] = {"t": content.point(t).title, "n": p.twins.get(t, "")}
    link = grammar_url(p.expression)
    meta = {
        "key": p.id,
        "title": p.title,
        "expression": p.expression,
        "jlpt": p.jlpt,
        "level": plan.level[p.id],
        "register": p.register,
        "idea": p.idea,
        "shape": p.shape,
        "notes": p.notes,
        "english": p.english,
        "misleads": p.misleads,
        "meet": meet,
        "twins": twins,
        "link": link,
        "status": p.status,
    }
    examples = "<br>".join(to_ruby_html(m["s"]) for m in meet)
    return {
        "Key": p.id,
        "Title": p.title,
        "Expression": p.expression,
        "JLPT": p.jlpt,
        "Level": str(plan.level[p.id]),
        "Register": p.register,
        "Idea": p.idea,
        "Shape": p.shape,
        "Notes": p.notes,
        "English": p.english,
        "Examples": examples + _sound_refs(meet, pool, build),
        "Link": link,
        "Pool": json_field(pool),
        "Build": json_field(build) if build else "",
        "Meta": json_field(meta),
    }


def contrast_fields(s: ContrastSet, content: Content, sents: Sentences) -> dict[str, str]:
    pool = [_contrast_item(it, sents) for it in s.items]
    links = [{"t": content.point(m).title, "u": grammar_url(content.point(m).expression)} for m in s.members]
    meta = {"key": s.id, "title": s.title, "rule": s.rule, "links": links, "status": s.status}
    return {
        "Key": s.id,
        "Title": s.title,
        "Members": " ・ ".join(content.point(m).title for m in s.members),
        "Rule": s.rule,
        "Links": " ".join(f'<a href="{l["u"]}">{l["t"]}</a>' for l in links) + _sound_refs([{"au": it.get("au")} for it in pool]),
        "Pool": json_field(pool),
        "Meta": json_field(meta),
    }
