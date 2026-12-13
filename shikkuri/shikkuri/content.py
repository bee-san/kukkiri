"""The deck's own content: grammar points, their sentences and questions, and contrast sets.

Content lives in YAML under content/ (committed, public sources only) and, optionally, local/
(git-ignored, for a personal build that also uses sentences from the commercial sources).
See docs/AUTHORING.md for the format.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .corpus import PUBLIC_SOURCES, REAL_SOURCES, canonical_source, needs_reading

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REGISTERS = {"neutral", "casual", "formal"}
STATUSES = {"draft", "audited"}
MIN_ITEMS = 2
# A point's sentences. Meet shows its own sentences, never ones Catch will ask about later.
MIN_MEET = 2
MIN_CATCH = 6
WANT_CATCH = 8
MIN_BUILD = 3
MIN_SET_ITEMS = 5
# A `kind: read` point is built straight from the dictionary: its Catch sentences ask nothing,
# the card shows a real sentence and its real translation, and Build is optional.
KINDS = {"quiz", "read"}
MIN_READ = 2
# A wrong option tagged `trap` is a known misreading that isn't another point (安い for やすい,
# a past た in たほうがいい). Every other wrong option must name the point it would mean.
TRAP = "trap"
# The right option may be at most this much longer than the longest wrong one, and may be the
# longest in at most this share of a point's sentences, so length never gives it away.
LENGTH_SLACK = 1.3
LENGTH_SLACK_CHARS = 4
MAX_LONGEST_SHARE = 0.4
JAPANESE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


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
class MeetItem:
    ja: str
    hl: str
    en: str
    src: str
    where: str = ""


@dataclass
class Close:
    text: str
    note: str


@dataclass
class BuildItem:
    cue: str
    before: str
    after: str
    answers: list[str]
    also: list[str]          # other natural answers: they count as right, never as a miss
    why: str = ""
    note: str = ""           # shown when someone answers with an `also` form that has no note of its own
    also_notes: dict[str, str] = field(default_factory=dict)  # "form | note" in `also`: shown for that form
    # natural, but it says something else than the cue: never a miss, shown with its note
    close: list[Close] = field(default_factory=list)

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
    misleads: str
    meet_items: list[MeetItem]
    catch: list[CatchItem]
    build: list[BuildItem]
    status: str
    where: str
    kind: str = "quiz"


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
    # Set when the items are a comparison dictionary's own ○/× sentences, not written for the deck:
    # such a set may be small, and may contrast its point with forms that aren't points.
    source: str = ""


@dataclass
class Content:
    points: list[Point] = field(default_factory=list)
    sets: list[ContrastSet] = field(default_factory=list)
    # Teaching order from an `order:` list (point ids), which overrides `stage`. Points it leaves
    # out follow, by stage.
    order: list[str] = field(default_factory=list)

    def point(self, pid: str) -> Point:
        for p in self.points:
            if p.id == pid:
                return p
        raise KeyError(pid)

    def quoted_sentences(self) -> list[tuple[str, str]]:
        """(source, sentence) for every sentence quoted from the dictionary."""
        out: list[tuple[str, str]] = []
        for p in self.points:
            out += [(c.src, c.ja) for c in [*p.meet_items, *p.catch] if c.src != "deck"]
        return list(dict.fromkeys(out))

    def deck_sentences(self) -> list[str]:
        """Every sentence written for the deck, which needs an entry in content/readings.json."""
        out: list[str] = []
        for p in self.points:
            out += [c.ja for c in [*p.meet_items, *p.catch] if c.src == "deck"]
            out += [b.sentence for b in p.build]
        for s in self.sets:
            for it in s.items:
                out += [it.sentence(o) for o in [it.ok, *it.no]]
        return list(dict.fromkeys(out))

    def card_sentences(self) -> list[str]:
        """Every sentence a card shows whole, which needs an entry in content/words.json."""
        out: list[str] = []
        for p in self.points:
            out += [c.ja for c in [*p.meet_items, *p.catch]]
            out += [b.sentence for b in p.build]
        for s in self.sets:
            out += [it.sentence(o) for it in s.items for o in [it.ok, *it.no]]  # the back shows the wrong ones too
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


_GRADE_DROP = re.compile(r"[\s、。，．,.！？!?「」『』（）()・〜～-]")


def grade_key(form: str) -> str:
    """What the card's grader compares (SK.normalize in core.js): NFKC, katakana as hiragana, no punctuation."""
    s = unicodedata.normalize("NFKC", form)
    s = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)
    return _GRADE_DROP.sub("", s)


def _option(raw, where: str) -> Option:
    if isinstance(raw, dict):
        if "text" not in raw:
            raise ContentError(f"{where}: an option was read as a mapping (an unquoted \": \" in it?); quote it")
        return Option(str(raw.get("text", "")).strip(), str(raw.get("twin", "") or "").strip(), str(raw.get("why", "") or "").strip())
    parts = [p.strip() for p in str(raw).split("|")]
    if not parts[0]:
        raise ContentError(f"{where}: empty option")
    return Option(parts[0], parts[1] if len(parts) > 1 else "", parts[2] if len(parts) > 2 else "")


def _close(raw, where: str) -> Close:
    if not isinstance(raw, str):
        raise ContentError(f"{where}: a `close` form was not read as text (an unquoted \": \" in it?); quote it")
    parts = [p.strip() for p in str(raw).split("|", 1)]
    if not parts[0] or len(parts) < 2 or not parts[1]:
        raise ContentError(f"{where}: a `close` form is written \"form | how its meaning differs\"")
    return Close(parts[0], parts[1])


def _forms(raw, where: str, key: str) -> list[str]:
    out = []
    for a in raw or []:
        if isinstance(a, (dict, list)):
            raise ContentError(f"{where}: an `{key}` form was not read as text (an unquoted \": \" in it?); quote it")
        out.append(str(a).strip())
    return out


def _also(raw, where: str) -> tuple[list[str], dict[str, str]]:
    """`also` forms, each optionally written "form | note" to say something about that form alone."""
    forms, notes = [], {}
    for a in _forms(raw, where, "also"):
        form, _, note = (x.strip() for x in a.partition("|"))
        if not form or ("|" in a and not note):
            raise ContentError(f"{where}: an `also` form with a note is written \"form | note\"")
        forms.append(form)
        if note:
            notes[form] = note
    return forms, notes


def _wrong(d: dict) -> list:
    return d.get("no") or []


def _need(d: dict, key: str, where: str) -> str:
    v = d.get(key)
    if v is None or str(v).strip() == "":
        raise ContentError(f"{where}: `{key}` is required")
    return str(v).strip()


def _parse_catch(raw: list, where: str, read: bool = False) -> list[CatchItem]:
    catch = []
    for i, c in enumerate(raw or []):
        w = f"{where} catch[{i}]"
        catch.append(
            CatchItem(
                ja=_need(c, "ja", w),
                hl=str(c.get("hl") or "") if read else _need(c, "hl", w),
                en=_need(c, "en", w),
                src=canonical_source(_need(c, "src", w)),
                q=str(c.get("q") or "").strip() if read else _need(c, "q", w),
                ok=str(c.get("ok") or "").strip() if read else _need(c, "ok", w),
                no=[_option(o, w) for o in _wrong(c)],
                why=str(c.get("why") or "").strip(),
                where=w,
            )
        )
    return catch


def _parse_meet(raw: list, where: str, read: bool = False) -> list[MeetItem]:
    meet_items = []
    for i, m in enumerate(raw or []):
        w = f"{where} meet.examples[{i}]"
        if not isinstance(m, dict):
            raise ContentError(f"{w}: Meet examples are sentences of their own (ja, hl, en, src), not catch indexes")
        meet_items.append(
            MeetItem(ja=_need(m, "ja", w), hl=str(m.get("hl") or "") if read else _need(m, "hl", w), en=_need(m, "en", w),
                     src=canonical_source(_need(m, "src", w)), where=w)
        )
    return meet_items


def _parse_point(d: dict, where: str) -> Point:
    pid = _need(d, "id", where)
    where = f"{where} [{pid}]"
    meet = d.get("meet") or {}
    kind = str(d.get("kind") or "quiz").strip()
    catch = _parse_catch(d.get("catch"), where, read=kind == "read")
    meet_items = _parse_meet(meet.get("examples"), where, read=kind == "read")
    build = []
    for i, b in enumerate(d.get("build") or []):
        w = f"{where} build[{i}]"
        answers = _forms(b.get("answers"), w, "answers")
        if not answers:
            raise ContentError(f"{w}: `answers` needs at least one form")
        also, also_notes = _also(b.get("also"), w)
        build.append(
            BuildItem(
                cue=_need(b, "cue", w),
                before=str(b.get("before") or ""),
                after=str(b.get("after") or ""),
                answers=answers,
                also=also,
                also_notes=also_notes,
                why=str(b.get("why") or "").strip(),
                note=str(b.get("note") or "").strip(),
                close=[_close(x, w) for x in (b.get("close") or [])],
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
        misleads=str(meet.get("misleads") or "").strip(),
        meet_items=meet_items,
        catch=catch,
        build=build,
        status=str(d.get("status") or "draft").strip(),
        where=where,
        kind=kind,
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
        source=canonical_source(str(d.get("source"))) if d.get("source") else "",
    )


def load_content(*dirs: Path) -> Content:
    """Every point and set under `dirs`. A file's `extend:` list adds Catch sentences to a point
    defined elsewhere (`point: <id>`, then `catch:`), which is how local/ adds sentences from
    the commercial sources to the public points."""
    content = Content()
    extends: list[tuple[str, list[CatchItem], str]] = []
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
            content.order += [str(x) for x in (data.get("order") or [])]
            for i, d in enumerate(data.get("extend") or []):
                w = f"{rel} extend[{i}]"
                pid = _need(d, "point", w)
                extends.append((pid, _parse_catch(d.get("catch"), f"{w} [{pid}]"), w))
    for pid, catch, w in extends:
        try:
            content.point(pid).catch.extend(catch)
        except KeyError:
            raise ContentError(f"{w}: no point `{pid}` to extend") from None
    return content


def validate(content: Content, corpus, readings: dict, *, public: bool) -> tuple[list[str], list[str]]:
    """Every problem that would make a broken or misleading card. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    ids = [p.id for p in content.points]
    known = set(ids)
    for pid in sorted({x for x in ids if ids.count(x) > 1}):
        errors.append(f"point id `{pid}` is used more than once")
    for pid in dict.fromkeys(content.order):
        if pid not in known:
            errors.append(f"order: `{pid}` is not a point")
    for pid in sorted({x for x in content.order if content.order.count(x) > 1}):
        errors.append(f"order: `{pid}` is listed more than once")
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
        elif ja in corpus.ai_generated.get(src, set()):
            errors.append(f"{where}: the dictionary marks this sentence as AI-generated; quote a real one")
        elif needs_reading(corpus.sentence(src, ja)) and ja not in readings:
            errors.append(f"{where}: {src} gives no furigana for this sentence; run `make readings`")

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
        if p.kind not in KINDS:
            errors.append(f"{w}: kind must be one of {sorted(KINDS)}")
        read = p.kind == "read"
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
        if len(p.meet_items) < MIN_MEET:
            errors.append(f"{w}: needs at least {MIN_MEET} Meet example sentences (has {len(p.meet_items)})")
        if read:
            if len(p.catch) < MIN_READ:
                errors.append(f"{w}: needs at least {MIN_READ} sentences to read (has {len(p.catch)})")
        elif len(p.catch) < MIN_CATCH:
            errors.append(f"{w}: needs at least {MIN_CATCH} catch sentences (has {len(p.catch)})")
        elif len(p.catch) < WANT_CATCH:
            warnings.append(f"{w}: only {len(p.catch)} catch sentences; {WANT_CATCH}+ keeps the card from being memorised")
        seen = set()
        for m in p.meet_items:
            if m.ja in seen:
                errors.append(f"{m.where}: the same sentence appears twice")
            seen.add(m.ja)
            if m.hl not in m.ja:
                errors.append(f"{m.where}: hl `{m.hl}` does not occur in the sentence")
            check_source(m.src, m.ja, m.where)
        longest = 0
        for c in p.catch:
            if c.ja in seen:
                errors.append(f"{c.where}: this sentence is already used (Meet shows its own sentences; Catch must not reuse them)")
            seen.add(c.ja)
            if c.hl not in c.ja:
                errors.append(f"{c.where}: hl `{c.hl}` does not occur in the sentence")
            if read:
                if c.ok or c.no:
                    errors.append(f"{c.where}: a read point's sentences have no options")
                check_source(c.src, c.ja, c.where)
                continue
            if not 2 <= len(c.no) <= 3:
                errors.append(f"{c.where}: needs 2 or 3 wrong options")
            texts = [c.ok] + [o.text for o in c.no]
            if len(set(texts)) != len(texts):
                errors.append(f"{c.where}: two options have the same text")
            if JAPANESE_RE.search(c.q):
                errors.append(f"{c.where}: the question quotes Japanese; ask about the meaning, never name the form")
            for o in c.no:
                if not o.twin:
                    errors.append(f"{c.where}: wrong option `{o.text}` names no twin; give the point it would mean, or `{TRAP}` for a known misreading")
                elif o.twin != TRAP and o.twin not in known:
                    errors.append(f"{c.where}: option twin `{o.twin}` is not a point")
                elif o.twin == p.id:
                    errors.append(f"{c.where}: a wrong option can't be this point's own reading")
                if not o.why:
                    errors.append(f"{c.where}: wrong option `{o.text}` has no `why`")
            if c.no:
                far = max(len(o.text) for o in c.no)
                if len(c.ok) > far * LENGTH_SLACK + LENGTH_SLACK_CHARS:
                    errors.append(f"{c.where}: the right option is much longer than the others, which gives it away")
                if len(c.ok) > far:
                    longest += 1
            check_source(c.src, c.ja, c.where)
        if p.catch and longest / len(p.catch) > MAX_LONGEST_SHARE:
            errors.append(
                f"{w}: the right option is the longest in {longest} of {len(p.catch)} sentences; "
                f"at most {int(MAX_LONGEST_SHARE * 100)}%, so length isn't a clue"
            )
        if len(p.build) < MIN_BUILD and not read:
            errors.append(f"{w}: needs at least {MIN_BUILD} build sentences (has {len(p.build)})")
        cues = set()
        for i, b in enumerate(p.build):
            bw = f"{w} build[{i}]"
            if b.cue in cues:
                errors.append(f"{bw}: the same cue is used twice")
            cues.add(b.cue)
            seen: dict[str, str] = {}
            for f in b.answers + b.also + [x.text for x in b.close]:
                key = grade_key(f)
                if key in seen:
                    errors.append(f"{bw}: `{f}` grades the same as `{seen[key]}`; list it once")
                seen.setdefault(key, f)
            if b.sentence not in readings:
                errors.append(f"{bw}: no furigana for this sentence; run `make readings`")

    for s in content.sets:
        w = s.where
        if not ID_RE.match(s.id):
            errors.append(f"{w}: id must be lowercase words joined by hyphens")
        if s.source and s.source not in REAL_SOURCES:
            errors.append(f"{w}: unknown source `{s.source}`")
        if public and s.source and s.source not in PUBLIC_SOURCES:
            errors.append(f"{w}: `{s.source}` text cannot ship in the public deck; move it to local/")
        if len(s.members) < (1 if s.source else 2):
            errors.append(f"{w}: a contrast set needs at least two members")
        for m in s.members:
            if m not in known:
                errors.append(f"{w}: member `{m}` is not a point")
        if len(s.items) < (MIN_READ if s.source else MIN_SET_ITEMS):
            errors.append(f"{w}: needs at least {MIN_SET_ITEMS} items (has {len(s.items)})")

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
                    errors.append(f"{iw}: wrong option `{o.text}` has no `why`")

    return errors, warnings
