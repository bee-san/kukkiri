"""Build-time linguistic enrichment: Kanjium pitch, Keisei phonetics, verb pairs, and vocab confusables."""

from __future__ import annotations

import functools
import re
import sys
from pathlib import Path

from kukkiri.curriculum.data import NUANCE_NOTES
from kukkiri.jp import KANJI_RE, hira_to_kata, kata_to_hira
from kukkiri.paths import KANJIUM_ACCENTS_TXT, TOOLS_DIR

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
from personal_dicts import shorten_main_def

VERB_ENDINGS = frozenset("うくぐすつぬぶむる")

# Classic Japanese transitive/intransitive verb ending pairs (longest-suffix match)
_VERB_PAIR_ENDINGS = (
    ("まる", "める"), ("める", "まる"),
    ("わる", "える"), ("える", "わる"),
    ("かれる", "ける"), ("ける", "かれる"),
    ("がる", "げる"), ("げる", "がる"),
    ("かる", "ける"), ("ける", "かる"),
    ("ざる", "ぜる"), ("ぜる", "ざる"),
    ("さる", "せる"), ("せる", "さる"),
    ("たる", "てる"), ("てる", "たる"),
    ("なる", "ねる"), ("ねる", "なる"),
    ("ばる", "べる"), ("べる", "ばる"),
    ("ある", "える"), ("える", "ある"),
    ("れる", "す"), ("す", "れる"),
    ("れる", "る"), ("る", "れる"),
    ("える", "やす"), ("やす", "える"),
    ("える", "あす"), ("あす", "える"),
    ("える", "す"), ("す", "える"),
    ("いる", "おす"), ("おす", "いる"),
    ("いる", "やす"), ("やす", "いる"),
    ("いる", "す"), ("す", "いる"),
    ("びる", "ぼす"), ("ぼす", "びる"),
    ("ちる", "とす"), ("とす", "ちる"),
    ("ぎる", "ごす"), ("ごす", "ぎる"),
    ("きる", "こす"), ("こす", "きる"),
    ("りる", "ろす"), ("ろす", "りる"),
    ("う", "わせる"), ("わせる", "う"),
    ("う", "わす"), ("わす", "う"),
    ("う", "える"), ("える", "う"),
    ("く", "ける"), ("ける", "く"),
    ("く", "かす"), ("かす", "く"),
    ("ぐ", "げる"), ("げる", "ぐ"),
    ("ぐ", "がす"), ("がす", "ぐ"),
    ("む", "める"), ("める", "む"),
    ("む", "ます"), ("ます", "む"),
    ("ぶ", "べる"), ("べる", "ぶ"),
    ("ぶ", "ばす"), ("ばす", "ぶ"),
    ("つ", "てる"), ("てる", "つ"),
    ("つ", "たす"), ("たす", "つ"),
    ("ぬ", "ねる"), ("ねる", "ぬ"),
    ("る", "す"), ("す", "る"),
    ("る", "せる"), ("せる", "る"),
    ("る", "える"), ("える", "る"),
)

_KEISEI_RADICAL_SHAPES = frozenset(
    "氵扌亻心忄糸言金女艹辶貝門阝彳宀广疒禾竹⺮肉月火灬土山石目示礻衣衤"
    "雨足車馬魚鳥食飠虫犭牜刀刂力欠頁巾弓舟米皿玉王⻌⻏⺡⺘⺅⺖⺾⺣⺭⻂⺨⺩⺰⻟⻖⻕"
    "一丨丶丿乙亅二亠人儿入八冂冖冫几凵匕匚十卜卩厂厶又囗夕大子小川幺"
    "廴廾弋彡手攵文水爪牛犬田穴立羽老耳臣自舌色虍血行見角豆赤走身隹木日口"
)


@functools.lru_cache(maxsize=2)
def load_kanjium_pitch(path: Path = KANJIUM_ACCENTS_TXT) -> dict[tuple[str, str], str]:
    """Load primary pitch accent positions from Kanjium's accents.txt if present, by word and reading."""
    by_pair: dict[tuple[str, str], str] = {}
    if not path.is_file():
        return by_pair
    with path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t")
            if len(parts) < 3:
                continue
            expr, rdg, pos = parts[0], kata_to_hira(parts[1]), parts[2].strip()
            m = re.search(r"\d+", pos)
            if not m:
                continue
            by_pair.setdefault((expr, rdg), m.group(0))
    return by_pair


def format_kanji_hover_entry(k_item: dict) -> dict:
    """Compact offline metadata for Kiku-style hover-over-kanji popovers."""
    rdgs = []
    for r in (k_item.get("display_readings") or [])[:3]:
        lbl = r.get("label") or r.get("reading") or ""
        pct = r.get("pct")
        if lbl:
            rdgs.append(f"{lbl} {pct}%" if pct else lbl)
    parts = [
        {"g": c.get("g") or c.get("glyph") or "", "n": c.get("n") or c.get("name") or ""}
        for c in (k_item.get("components") or [])[:4]
        if (c.get("g") or c.get("glyph"))
    ]
    diff = ""
    confs = k_item.get("confusables") or []
    if confs:
        c0 = next((c for c in confs if c.get("kind") != "meaning"), confs[0])
        if c0.get("note"):
            diff = c0["note"]
        elif c0.get("selfDiff") and c0.get("twinDiff"):
            sd = c0["selfDiff"][0]
            td = c0["twinDiff"][0]
            diff = f"{k_item['kanji']} has {sd['g']} ({sd['n']}); {c0['k']} has {td['g']} ({td['n']})"
    words = [
        [w["expr"], w["rdg"]]
        for w in (k_item.get("anchor_words") or [])[:3]
        if w.get("expr")
    ]
    return {
        "kw": k_item.get("keyword", ""),
        "lv": k_item.get("level", 0),
        "rdgs": " · ".join(rdgs),
        "parts": parts,
        "diff": diff,
        "words": words,
    }


def _kanji_verb_prefix(expr: str) -> str:
    """Return leading 1–2 kanji stem for a pure kanji+kana verb (e.g. '決める' -> '決'), else ''."""
    if len(expr) < 2 or expr[-1] not in VERB_ENDINGS or not KANJI_RE.match(expr[0]):
        return ""
    i = 0
    while i < len(expr) and KANJI_RE.match(expr[i]):
        i += 1
    if not (1 <= i <= 2 and i < len(expr)):
        return ""
    if KANJI_RE.search(expr[i:]):
        return ""
    return expr[:i]


def _common_prefix_len(a: str, b: str) -> int:
    n = 0
    for ca, cb in zip(a, b):
        if ca != cb:
            break
        n += 1
    return n


def _is_morph_verb_pair(r1: str, r2: str) -> bool:
    """True when two opposite-transitivity readings sharing a kanji stem form a genuine vi/vt morphological pair."""
    for s1, s2 in _VERB_PAIR_ENDINGS:
        if r1.endswith(s1) and r2.endswith(s2):
            stem1 = r1[: -len(s1)]
            stem2 = r2[: -len(s2)]
            if stem1 and stem1 == stem2:
                return True
    return False


def build_verb_pair_index(
    vocab_items: list[dict],
    personal_dicts: dict[str, dict[str, str]],
) -> dict[str, list[tuple[dict, str, str]]]:
    """
    Map each verb expression to its best opposite-transitivity partner(s) sharing the same kanji stem,
    using authoritative `vi`/`vt` POS tags from Sankoku 8 / Daijirin 4 and Japanese vi/vt morphology.
    """
    by_prefix: dict[str, list[tuple[dict, str, str]]] = {}
    for v in vocab_items:
        pref = _kanji_verb_prefix(v["expr"])
        if not pref:
            continue
        rdg = kata_to_hira(v.get("primary_reading", ""))
        tr = (personal_dicts.get(f"{v['expr']}|{rdg}") or {}).get("trans", "")
        if tr in ("vi", "vt"):
            by_prefix.setdefault(pref, []).append((v, rdg, tr))

    index: dict[str, list[tuple[dict, str, str]]] = {}
    for group in by_prefix.values():
        vis = [x for x in group if x[2] == "vi"]
        vts = [x for x in group if x[2] == "vt"]
        if not vis or not vts:
            continue
        for v, rdg, tr in group:
            opposites = vts if tr == "vi" else vis
            # Require genuine morphological vi/vt pair (eliminates false matches like 見つける <-> 見える).
            morph_hits = [o for o in opposites if _is_morph_verb_pair(rdg, o[1])]
            if not morph_hits:
                continue
            scored = sorted(
                morph_hits,
                key=lambda o: (
                    -_common_prefix_len(rdg, o[1]),
                    abs(len(rdg) - len(o[1])),
                    o[0].get("jiten_rank") or 999999,
                ),
            )
            index[v["expr"]] = [(scored[0][0], tr, scored[0][2])]
    return index


def _all_on_readings(k_item: dict) -> list[str]:
    """All ON readings (katakana) for a kanji in `display_readings`."""
    ons: list[str] = []
    for r in k_item.get("display_readings") or []:
        if r.get("kind") == "on" and r.get("reading"):
            kr = hira_to_kata(r["reading"])
            if kr not in ons:
                ons.append(kr)
    return ons


def _primary_on_readings(k_item: dict) -> list[str]:
    """
    Return the primary (highest-usage) ON reading plus any secondary ON reading >= 25%
    so gemination artifacts (like 決 -> ケ at 11% from 決心) never create spurious 2-kanji series.
    """
    raw = [
        (hira_to_kata(r["reading"]), r.get("pct") or 0)
        for r in (k_item.get("display_readings") or [])
        if r.get("kind") == "on" and r.get("reading")
    ]
    if not raw:
        return []
    raw.sort(key=lambda x: -x[1])
    out = [raw[0][0]]
    for kr, pct in raw[1:]:
        if pct >= 25 and kr not in out:
            out.append(kr)
    return out


def build_keisei_phonetics(kanji_items: list[dict]) -> dict[str, dict]:
    """
    Detect high-confidence 形声 (Keisei) phonetic component series directly from Kukkiri's
    `components` + `display_readings` (e.g. 青 -> セイ across 青・晴・清・精・静・請,
    寺 -> ジ across 寺・時・持・侍, 包 -> ホウ across 包・抱・砲・飽・泡・胞).
    Returns `series_by_component[glyph] = {g, r, hit, total, hit_set, family}`.
    """
    by_k = {x["kanji"]: x for x in kanji_items}
    comp_members: dict[str, list[tuple[str, list[str], list[str], int]]] = {}
    for it in kanji_items:
        k = it["kanji"]
        p_ons = _primary_on_readings(it)
        a_ons = _all_on_readings(it)
        seen_g: set[str] = set()
        for c in it.get("components") or []:
            g = c.get("glyph") or c.get("g") or ""
            if g and g not in seen_g:
                seen_g.add(g)
                comp_members.setdefault(g, []).append((k, p_ons, a_ons, it.get("level", 99)))

    # Include standalone phonetic root kanji in its own series (e.g. 青 in 青/晴/清/精/静/請)
    for g, members in list(comp_members.items()):
        if g in by_k and all(m[0] != g for m in members):
            it = by_k[g]
            members.append((g, _primary_on_readings(it), _all_on_readings(it), it.get("level", 99)))

    series: dict[str, dict] = {}
    for g, members in comp_members.items():
        if g in _KEISEI_RADICAL_SHAPES or len(members) < 2 or len(members) > 30:
            continue
        # Discover candidate phonetic readings from primary ON readings only (high precision)
        prim_map: dict[str, list[tuple[int, str]]] = {}
        for k, p_ons, _a_ons, lv in members:
            for r in p_ons:
                prim_map.setdefault(r, []).append((lv, k))
        if not prim_map:
            continue
        best_r, prim_ks = max(prim_map.items(), key=lambda kv: (len(kv[1]), -min(x[0] for x in kv[1])))
        # Once `best_r` is discovered, include any member that also has `best_r` among all its ON readings (e.g. 抱=ホウ)
        hit_ks = sorted((lv, k) for k, _p, a_ons, lv in members if best_r in a_ons)
        nh, nt = len(hit_ks), len(members)
        ratio = nh / nt
        g_ons = _all_on_readings(by_k[g]) if g in by_k else []
        ok = False
        if nh >= 3 and ratio >= 0.50:
            if not g_ons or best_r in g_ons or ratio >= 0.70:
                ok = True
        elif nh == 2 and len(prim_ks) == 2 and nt in (2, 3) and ratio >= 0.66:
            if (g_ons and best_r in g_ons) or (not g_ons and nt == 2):
                ok = True
        if ok:
            hit_ordered = [k for _, k in hit_ks]
            series[g] = {
                "g": g,
                "r": best_r,
                "hit": nh,
                "total": nt,
                "hit_set": set(hit_ordered),
                "family": hit_ordered,
            }
    return series


def enrich_kanji_components_with_keisei(k_item: dict, keisei_series: dict[str, dict]) -> list[dict]:
    """Attach Keisei phonetic metadata to a kanji's component list without changing the Anki field schema."""
    k = k_item["kanji"]
    comps = [dict(c) for c in (k_item.get("components") or [])]
    best_idx: int | None = None
    best_score: tuple[float, int] = (-1.0, -1)

    for idx, c in enumerate(comps):
        g = c.get("glyph") or c.get("g") or ""
        s = keisei_series.get(g)
        if not s:
            continue
        sc = (s["hit"] / s["total"], s["hit"])
        if sc > best_score:
            best_score = sc
            best_idx = idx

    if best_idx is not None:
        g = comps[best_idx].get("glyph") or comps[best_idx].get("g") or ""
        s = keisei_series[g]
        is_match = k in s["hit_set"]
        # Only emit an Exception warning for strong phonetic series (hit >= 3), avoiding weak 2/3 noise (e.g. 真/具)
        if is_match or s["hit"] >= 3:
            peers = [m for m in s["family"] if m != k][:6]
            comps[best_idx]["phonetic"] = {
                "r": s["r"],
                "hit": s["hit"],
                "total": s["total"],
                "match": is_match,
                "family": peers,
            }
    elif k in keisei_series:
        s = keisei_series[k]
        peers = [m for m in s["family"] if m != k][:7]
        if peers:
            comps.append(
                {
                    "phoneticRoot": True,
                    "g": k,
                    "r": s["r"],
                    "hit": s["hit"],
                    "total": s["total"],
                    "match": k in s["hit_set"],
                    "family": peers,
                }
            )
    return comps


def add_keyword_nuance(kanji_items: list[dict]) -> None:
    """Give kanji that share an English keyword a `nuance` note on each other, for the Nuance box
    on their Meaning cards. One that isn't among a kanji's twins yet joins them as a meaning contrast."""
    notes = {frozenset(group): note for group, note in NUANCE_NOTES.items()}
    by_keyword: dict[str, list[dict]] = {}
    for it in kanji_items:
        by_keyword.setdefault(it["keyword"].lower(), []).append(it)
    for group in by_keyword.values():
        if len(group) < 2:
            continue
        note = notes[frozenset(it["kanji"] for it in group)]  # every group needs one in NUANCE_NOTES
        for it in group:
            for other in group:
                if other is it:
                    continue
                entry = next((c for c in it["confusables"] if c["k"] == other["kanji"]), None)
                if entry is None:
                    entry = {
                        "k": other["kanji"],
                        "kind": "meaning",
                        "kw": other["keyword"],
                        "ms": list(dict.fromkeys(m.lower() for m in [other["keyword"], *other["accepted_meanings"]])),
                        "r": other["primary_reading"],
                        "rs": list(dict.fromkeys(r for r in [other["primary_reading"], *other["accepted_readings"]] if r)),
                        "shared": [],
                        "selfDiff": [],
                        "twinDiff": [],
                        "note": note,
                        "strokes": other["strokes"],
                    }
                    it["confusables"].append(entry)
                entry["nuance"] = note


def build_vocab_confusables(
    item: dict,
    kanji_map: dict[str, dict],
    vocab_map: dict[str, dict],
    verb_pairs: dict[str, list[tuple[dict, str, str]]] | None = None,
) -> list[dict]:
    """Find twin-kanji lookalikes, swapped 2-kanji compounds, and transitive/intransitive verb pairs."""
    expr = item["expr"]
    acc = {kata_to_hira(r) for r in item.get("accepted_readings") or [item.get("primary_reading", "")]}
    out: list[dict] = []
    seen: set[str] = {expr}

    # 1. Visual twin-kanji lookalikes (highest priority — fights kanji blindness)
    for k in item.get("kanji") or []:
        ki = kanji_map.get(k)
        if not ki:
            continue
        for tw in ki.get("confusables") or []:
            if tw.get("kind") == "meaning":
                continue
            tk = tw.get("k") or ""
            if not tk or tk == k:
                continue
            alt_expr = expr.replace(k, tk)
            if alt_expr in seen or alt_expr not in vocab_map:
                continue
            tv = vocab_map[alt_expr]
            tv_rdgs = [kata_to_hira(r) for r in tv.get("accepted_readings") or [tv.get("primary_reading", "")]]
            if any(r in acc for r in tv_rdgs):
                continue
            seen.add(alt_expr)

            self_diff = tw.get("selfDiff") or []
            twin_diff = tw.get("twinDiff") or []
            sd = next((x for x in self_diff if x.get("g") != tk), self_diff[0] if self_diff else None)
            td = next((x for x in twin_diff if x.get("g") != k), twin_diff[0] if twin_diff else None)

            out.append(
                {
                    "kind": "twin",
                    "word": alt_expr,
                    "reading": tv.get("primary_reading", ""),
                    "readings": tv_rdgs,
                    "def": shorten_main_def(tv.get("main_def", ""), tv.get("in_manabi", False)),
                    "selfK": k,
                    "selfKw": ki.get("keyword", ""),
                    "selfRad": sd.get("g", "") if sd else "",
                    "selfRadName": sd.get("n", "") if sd else "",
                    "twinK": tk,
                    "twinKw": tw.get("kw", ""),
                    "twinRad": td.get("g", "") if td else "",
                    "twinRadName": td.get("n", "") if td else "",
                    "note": tw.get("note", ""),
                }
            )
            if len(out) >= 3:
                break
        if len(out) >= 3:
            break

    # 2. Swapped 2-kanji compounds (e.g. 会社 <-> 社会, 実現 <-> 現実, 段階 <-> 階段)
    if len(expr) == 2 and expr[0] != expr[1] and KANJI_RE.match(expr[0]) and KANJI_RE.match(expr[1]):
        rev = expr[1] + expr[0]
        if rev not in seen and rev in vocab_map:
            tv = vocab_map[rev]
            tv_rdgs = [kata_to_hira(r) for r in tv.get("accepted_readings") or [tv.get("primary_reading", "")]]
            if not any(r in acc for r in tv_rdgs):
                seen.add(rev)
                out.append(
                    {
                        "kind": "swap",
                        "word": rev,
                        "reading": tv.get("primary_reading", ""),
                        "readings": tv_rdgs,
                        "def": shorten_main_def(tv.get("main_def", ""), tv.get("in_manabi", False)),
                        "selfK": expr,
                        "twinK": rev,
                        "note": f"Same kanji in reverse order: {expr} vs {rev}",
                    }
                )

    # 3. Verified transitive / intransitive verb pairs sharing a kanji stem (e.g. 合う <-> 合わせる)
    if verb_pairs and expr in verb_pairs:
        for tv, self_tr, twin_tr in verb_pairs[expr]:
            alt_expr = tv["expr"]
            if alt_expr in seen:
                continue
            tv_rdgs = [kata_to_hira(r) for r in tv.get("accepted_readings") or [tv.get("primary_reading", "")]]
            if any(r in acc for r in tv_rdgs):
                continue
            seen.add(alt_expr)
            out.append(
                {
                    "kind": "pair",
                    "word": alt_expr,
                    "reading": tv.get("primary_reading", ""),
                    "readings": tv_rdgs,
                    "def": shorten_main_def(tv.get("main_def", ""), tv.get("in_manabi", False)),
                    "selfK": _kanji_verb_prefix(expr) or expr[0],
                    "twinK": _kanji_verb_prefix(alt_expr) or alt_expr[0],
                    "selfTrans": self_tr,
                    "twinTrans": twin_tr,
                }
            )

    return out[:4]
