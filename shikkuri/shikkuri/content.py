"""The deck's own content: grammar points, their sentences and questions, and contrast sets.

Content lives in YAML under content/ (committed, public sources only) and, optionally, local/
(git-ignored, for a personal build that also uses sentences from the commercial sources).
See docs/AUTHORING.md for the format.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .corpus import PUBLIC_SOURCES, REAL_SOURCES, canonical_source

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REGISTERS = {"neutral", "casual", "formal"}
STATUSES = {"draft", "audited"}
MIN_ITEMS = 2
WANT_ITEMS = 4


@dataclass
class Option:
    text: str
    twin: str = ""
    why: str = ""


@dataclass
class CatchItem:
    ja: str
    hl: str
    en: str
    src: str
    q: str
    ok: str
    no: list[Option]
    why: str = ""
    where: str = ""


@dataclass
class BuildItem:
    cue: str
    before: str
    after: str
    answers: list[str]
    also: list[str]          # other natural answers: they count as right, never as a miss
    why: str = ""
    note: str = ""           # shown when someone answers with an `also` form

    @property
    def sentence(self) -> str:
        return self.before + self.answers[0] + self.after


@dataclass
class Point:
    id: str
    title: str
    expression: str
    jlpt: str
    stage: int
    register: str
    requires: list[str]
    twins: dict[str, str]
    idea: str
    shape: str
    notes: str
    english: str
    meet_examples: list[int]
    catch: list[CatchItem]
    build: list[BuildItem]
    status: str
    where: str


@dataclass
class ContrastItem:
    before: str
    after: str
    ok: Option
    no: list[Option]
    en: str

    def sentence(self, option: Option) -> str:
        return self.before + option.text + self.after


@dataclass
class ContrastSet:
    id: str
    title: str
    members: list[str]
    rule: str
    items: list[ContrastItem]
    status: str
    where: str


@dataclass
class Content:
    points: list[Point] = field(default_factory=list)
    sets: list[ContrastSet] = field(default_factory=list)

    def point(self, pid: str) -> Point:
        for p in self.points:
            if p.id == pid:
                return p
        raise KeyError(pid)

    def deck_sentences(self) -> list[str]:
        """Every sentence written for the deck, which needs an entry in content/readings.json."""
        out: list[str] = []
        for p in self.points:
            out += [c.ja for c in p.catch if c.src == "deck"]
            out += [b.sentence for b in p.build]
        for s in self.sets:
            for it in s.items:
                out += [it.sentence(o) for o in [it.ok, *it.no]]
        return list(dict.fromkeys(out))


class ContentError(Exception):
    pass


class _Loader(yaml.SafeLoader):
    """SafeLoader with YAML 1.2 booleans: only true/false. Under YAML 1.1 an option written as
    `Yes` or `No`, or the key `no:`, would silently turn into a boolean."""


_Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:bool"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF")
)


def _option(raw, where: str) -> Option:
    if isinstance(raw, dict):
        return Option(str(raw.get("text", "")).strip(), str(raw.get("twin", "") or "").strip(), str(raw.get("why", "") or "").strip())
    parts = [p.strip() for p in str(raw).split("|")]
    if not parts[0]:
        raise ContentError(f"{where}: empty option")
    return Option(parts[0], parts[1] if len(parts) > 1 else "", parts[2] if len(parts) > 2 else "")


def _wrong(d: dict) -> list:
    return d.get("no") or []


def _need(d: dict, key: str, where: str) -> str:
    v = d.get(key)
    if v is None or str(v).strip() == "":
        raise ContentError(f"{where}: `{key}` is required")
    return str(v).strip()


def _parse_point(d: dict, where: str) -> Point:
    pid = _need(d, "id", where)
    where = f"{where} [{pid}]"
    meet = d.get("meet") or {}
    catch = []
    for i, c in enumerate(d.get("catch") or []):
        w = f"{where} catch[{i}]"
        catch.append(
            CatchItem(
                ja=_need(c, "ja", w),
                hl=_need(c, "hl", w),
                en=_need(c, "en", w),
                src=canonical_source(_need(c, "src", w)),
                q=_need(c, "q", w),
                ok=_need(c, "ok", w),
                no=[_option(o, w) for o in _wrong(c)],
                why=str(c.get("why") or "").strip(),
                where=w,
            )
        )
    build = []
    for i, b in enumerate(d.get("build") or []):
        w = f"{where} build[{i}]"
        answers = [str(a).strip() for a in (b.get("answers") or [])]
        if not answers:
            raise ContentError(f"{w}: `answers` needs at least one form")
        build.append(
            BuildItem(
                cue=_need(b, "cue", w),
                before=str(b.get("before") or ""),
                after=str(b.get("after") or ""),
                answers=answers,
                also=[str(a).strip() for a in (b.get("also") or [])],
                why=str(b.get("why") or "").strip(),
                note=str(b.get("note") or "").strip(),
            )
        )
    return Point(
        id=pid,
        title=_need(d, "title", where),
        expression=_need(d, "expression", where),
        jlpt=str(d.get("jlpt") or "").strip(),
        stage=int(d.get("stage") or 1),
        register=str(d.get("register") or "neutral").strip(),
        requires=[str(x) for x in (d.get("requires") or [])],
        twins={str(k): str(v or "").strip() for k, v in (d.get("twins") or {}).items()},
        idea=_need(meet, "idea", where + " meet"),
        shape=_need(meet, "shape", where + " meet"),
        notes=str(meet.get("notes") or "").strip(),
        english=str(meet.get("english") or "").strip(),
        meet_examples=[int(x) for x in (meet.get("examples") or [0, 1])],
        catch=catch,
        build=build,
        status=str(d.get("status") or "draft").strip(),
        where=where,
    )


def _parse_set(d: dict, where: str) -> ContrastSet:
    sid = _need(d, "id", where)
    where = f"{where} [{sid}]"
    items = []
    for i, it in enumerate(d.get("items") or []):
        w = f"{where} items[{i}]"
        ok = _option(_need(it, "ok", w), w)
        items.append(
            ContrastItem(
                before=str(it.get("before") or ""),
                after=str(it.get("after") or ""),
                ok=ok,
                no=[_option(o, w) for o in _wrong(it)],
                en=_need(it, "en", w),
            )
        )
    return ContrastSet(
        id=sid,
        title=_need(d, "title", where),
        members=[str(m) for m in (d.get("members") or [])],
        rule=_need(d, "rule", where),
        items=items,
        status=str(d.get("status") or "draft").strip(),
        where=where,
    )


def load_content(*dirs: Path) -> Content:
    content = Content()
    for base in dirs:
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.yaml")):
            data = yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader) or {}
            rel = path.relative_to(base.parent)
            for i, d in enumerate(data.get("points") or []):
                content.points.append(_parse_point(d, f"{rel} points[{i}]"))
            for i, d in enumerate(data.get("sets") or []):
                content.sets.append(_parse_set(d, f"{rel} sets[{i}]"))
    return content


def validate(content: Content, corpus, readings: dict, *, public: bool) -> tuple[list[str], list[str]]:
    """Every problem that would make a broken or misleading card. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    ids = [p.id for p in content.points]
    known = set(ids)
    for pid in sorted({x for x in ids if ids.count(x) > 1}):
        errors.append(f"point id `{pid}` is used more than once")
    set_ids = [s.id for s in content.sets]
    for sid in sorted({x for x in set_ids if set_ids.count(x) > 1}):
        errors.append(f"set id `{sid}` is used more than once")

    def check_source(src: str, ja: str, where: str) -> None:
        if src != "deck" and src not in REAL_SOURCES:
            errors.append(f"{where}: unknown source `{src}`")
            return
        if public and src not in PUBLIC_SOURCES:
            errors.append(f"{where}: `{src}` text cannot ship in the public deck; move it to local/")
        if src == "deck":
            if ja not in readings:
                errors.append(f"{where}: no furigana for this sentence; run `make readings`")
        elif corpus.sentence(src, ja) is None:
            errors.append(f"{where}: not found among {src}'s example sentences in the dictionary")

    for p in content.points:
        w = p.where
        if not ID_RE.match(p.id):
            errors.append(f"{w}: id must be lowercase words joined by hyphens")
        if not corpus.has(p.expression):
            errors.append(f"{w}: `{p.expression}` is not a headword in the dictionary, so its link would break")
        if p.jlpt and p.jlpt not in {"N1", "N2", "N3", "N4", "N5"}:
            errors.append(f"{w}: jlpt must be N1–N5 or empty")
        if p.register not in REGISTERS:
            errors.append(f"{w}: register must be one of {sorted(REGISTERS)}")
        if p.status not in STATUSES:
            errors.append(f"{w}: status must be draft or audited")
        for r in p.requires:
            if r not in known:
                errors.append(f"{w}: requires unknown point `{r}`")
        for t in p.twins:
            if t not in known:
                errors.append(f"{w}: twin `{t}` is not a point")
            elif t == p.id:
                errors.append(f"{w}: a point cannot be its own twin")
        if len(p.catch) < MIN_ITEMS:
            errors.append(f"{w}: needs at least {MIN_ITEMS} catch sentences (has {len(p.catch)})")
        elif len(p.catch) < WANT_ITEMS:
            warnings.append(f"{w}: only {len(p.catch)} catch sentences; {WANT_ITEMS}+ keeps the card from being memorised")
        for i in p.meet_examples:
            if not 0 <= i < len(p.catch):
                errors.append(f"{w}: meet example {i} is not a catch sentence")
        seen = set()
        for c in p.catch:
            if c.ja in seen:
                errors.append(f"{c.where}: the same sentence appears twice")
            seen.add(c.ja)
            if c.hl not in c.ja:
                errors.append(f"{c.where}: hl `{c.hl}` does not occur in the sentence")
            if not 1 <= len(c.no) <= 3:
                errors.append(f"{c.where}: needs 1 to 3 wrong options")
            texts = [c.ok] + [o.text for o in c.no]
            if len(set(texts)) != len(texts):
                errors.append(f"{c.where}: two options have the same text")
            for o in c.no:
                if o.twin and o.twin not in known:
                    errors.append(f"{c.where}: option twin `{o.twin}` is not a point")
            check_source(c.src, c.ja, c.where)
        for i, b in enumerate(p.build):
            bw = f"{w} build[{i}]"
            if set(b.answers) & set(b.also):
                errors.append(f"{bw}: a form cannot be both an answer and `also`")
            if b.sentence not in readings:
                errors.append(f"{bw}: no furigana for this sentence; run `make readings`")

    for s in content.sets:
        w = s.where
        if not ID_RE.match(s.id):
            errors.append(f"{w}: id must be lowercase words joined by hyphens")
        if len(s.members) < 2:
            errors.append(f"{w}: a contrast set needs at least two members")
        for m in s.members:
            if m not in known:
                errors.append(f"{w}: member `{m}` is not a point")
        if len(s.items) < MIN_ITEMS:
            errors.append(f"{w}: needs at least {MIN_ITEMS} items")
        for i, it in enumerate(s.items):
            iw = f"{w} items[{i}]"
            opts = [it.ok, *it.no]
            if not it.no:
                errors.append(f"{iw}: needs at least one wrong option")
            if len({o.text for o in opts}) != len(opts):
                errors.append(f"{iw}: two options have the same text")
            for o in opts:
                if o.twin and o.twin not in s.members:
                    errors.append(f"{iw}: `{o.twin}` is not a member of this set")
                if it.sentence(o) not in readings:
                    errors.append(f"{iw}: no furigana for 「{it.sentence(o)}」; run `make readings`")
            for o in it.no:
                if not o.why:
                    warnings.append(f"{iw}: wrong option `{o.text}` has no `why`")
    return errors, warnings
