"""Turning content into Anki note fields and card templates."""

from __future__ import annotations

import json
from dataclasses import dataclass

from .content import BuildItem, CatchItem, Content, ContrastItem, ContrastSet, Option, Point
from .corpus import CREDITS, Corpus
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

    def segs(self, src: str, ja: str) -> Segments:
        if src == "deck":
            return self.readings[ja]
        found = self.corpus.sentence(src, ja)
        assert found is not None, ja
        return found


def _catch_item(item: CatchItem, sents: Sentences) -> dict:
    start = item.ja.index(item.hl)
    options = [{"t": item.ok, "k": 1}] + [{"t": o.text, **({"w": o.twin} if o.twin else {})} for o in item.no]
    out = {
        "s": sents.segs(item.src, item.ja),
        "h": [start, start + len(item.hl)],
        "e": item.en,
        "q": item.q,
        "o": options,
    }
    if item.why:
        out["y"] = item.why
    if CREDITS.get(item.src):
        out["c"] = CREDITS[item.src]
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
        opts.append(o)
    first_full = sents.readings[item.sentence(item.ok)]
    return {
        "b": slice_segments(first_full, 0, len(item.before)),
        "a": slice_segments(first_full, len(item.before) + len(item.ok.text), len(item.sentence(item.ok))),
        "o": opts,
        "e": item.en,
    }


def point_fields(p: Point, content: Content, plan: Plan, sents: Sentences, *, public: bool) -> dict[str, str]:
    from .corpus import PUBLIC_SOURCES

    catch = [c for c in p.catch if not public or c.src in PUBLIC_SOURCES]
    pool = [_catch_item(c, sents) for c in catch]
    build = [_build_item(b, sents) for b in p.build]
    twins = {}
    for t in set(p.twins) | {o.twin for c in catch for o in c.no if o.twin}:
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
        "meet": [i for i in p.meet_examples if i < len(pool)] or [0],
        "twins": twins,
        "link": link,
        "status": p.status,
    }
    examples = "<br>".join(to_ruby_html(pool[i]["s"]) for i in meta["meet"] if i < len(pool))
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
        "Examples": examples,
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
        "Links": " ".join(f'<a href="{l["u"]}">{l["t"]}</a>' for l in links),
        "Pool": json_field(pool),
        "Meta": json_field(meta),
    }
