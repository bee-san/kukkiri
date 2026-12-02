"""Kanji metadata construction, visual-twin graph, component diffing, and anti-blindness ordering."""

from __future__ import annotations

import re
from collections import Counter, defaultdict

from kukkiri.curriculum.data import (
    ATOMIC_DIFF_NOTES,
    GENERIC_RADICALS,
    MEANING_CONTRAST_PAIRS,
    RADICAL_NAMES,
)
from kukkiri.curriculum.sources import clean_meaning_str
from kukkiri.jp import kata_to_hira

def component_label(comp: str, kiku: dict, kd_all: dict) -> str:
    if comp in RADICAL_NAMES:
        # Prefer kiku keyword if it's a standard standalone kanji with clean keyword
        if comp in kiku and kiku[comp][4] and kiku[comp][4] != "???" and len(kiku[comp][4]) <= 18:
            return kiku[comp][4]
        return RADICAL_NAMES[comp]
    if comp in kiku and kiku[comp][4] and kiku[comp][4] != "???":
        return kiku[comp][4]
    if comp in kd_all and kd_all[comp]["meanings"]:
        return clean_meaning_str(kd_all[comp]["meanings"][0])[:22]
    return ""



def build_kanji_metadata(target_kanji: set[str], kd_all: dict, kiku: dict, sim_tsv: dict):
    """Build rich per-kanji records: keywords, accepted meanings, ranked readings, components, twins."""
    kanji_info = {}

    # 1. Precompute raw components and component inverse index for shared-component twins
    comp_to_kanji = defaultdict(set)
    for k in target_kanji:
        kk = kiku.get(k)
        comps = [c for c in (kk[0] if kk else []) if c != k]
        for c in comps:
            comp_to_kanji[c].add(k)

    for k in target_kanji:
        kd = kd_all[k]
        kk = kiku.get(k)
        raw_kw = (kk[4] if kk and kk[4] and kk[4] not in ("???", "missing") else "").strip()
        kw = clean_meaning_str(raw_kw)
        if kw.lower().startswith("to ") and len(kw) > 4:
            kw = kw[3:].strip()
        # If keyword is overly verbose or contains non-ASCII (e.g. "archaic の", "turn back to how it was"),
        # prefer the first clean concise KANJIDIC2 meaning!
        if (not kw or len(kw) > 20 or not kw.isascii()) and kd["meanings"]:
            for km in kd["meanings"]:
                ckm = clean_meaning_str(km)
                if ckm.lower().startswith("to ") and len(ckm) > 4:
                    ckm = ckm[3:].strip()
                if ckm and len(ckm) <= 20 and ckm.isascii() and "radical" not in ckm.lower():
                    kw = ckm
                    break
        if not kw and kd["meanings"]:
            kw = clean_meaning_str(kd["meanings"][0])

        # Build clean accepted meanings list
        accepted_m = []
        seen_m = set()

        def add_meaning(m_raw: str):
            s = clean_meaning_str(m_raw)
            if not s or "radical (no." in s.lower() or len(s) > 36:
                return
            # Split comma/semicolon short glosses
            parts = [p.strip() for p in re.split(r"[;/]", s) if p.strip()]
            for p in parts:
                if len(p) > 32 or not re.search(r"[a-zA-Z]", p) or not p.isascii():
                    continue
                low = p.lower()
                # Add bare verb form without leading "to " and bare root without trailing " to"/" of"
                candidates = [p]
                if low.startswith("to ") and len(p) > 4:
                    candidates.append(p[3:].strip())
                if low.endswith(" to") and len(p) > 4:
                    candidates.append(p[:-3].strip())
                for cand in candidates:
                    clow = cand.lower()
                    if clow not in seen_m and len(cand) >= 2:
                        seen_m.add(clow)
                        accepted_m.append(cand)

        add_meaning(kw)
        add_meaning(raw_kw)
        for m in kd["meanings"]:
            add_meaning(m)
        if kk and kk[3]:
            for m in kk[3][:8]:
                if len(accepted_m) >= 12:
                    break
                add_meaning(m)
        accepted_m = accepted_m[:12]

        # Build clean readings (On'yomi + Kun'yomi + real-world corpus %)
        on_hira = []
        for r in kd["on"]:
            h = kata_to_hira(r.strip("-"))
            if h and h not in on_hira:
                on_hira.append(h)

        kun_entries = []  # (stem, full, raw_display)
        kun_stems = set()
        kun_fulls = set()
        for r in kd["kun"]:
            cleaned = r.strip("-")
            if not cleaned:
                continue
            if "." in cleaned:
                stem, okuri = cleaned.split(".", 1)
                full = stem + okuri
                disp = f"{stem}({okuri})"
            else:
                stem = cleaned
                full = cleaned
                disp = cleaned
            stem_h = kata_to_hira(stem)
            full_h = kata_to_hira(full)
            if stem_h:
                kun_entries.append((stem_h, full_h, disp))
                kun_stems.add(stem_h)
                kun_fulls.add(full_h)

        # Parse kiku corpus usage percentages
        corpus_rdgs = []
        if kk and kk[5]:
            for item in kk[5]:
                r = kata_to_hira(item.get("reading", "").strip())
                pct_str = item.get("percentage", "").replace("%", "").strip()
                pct = int(pct_str) if pct_str.isdigit() else 0
                if r:
                    corpus_rdgs.append((r, pct))

        # Classify and rank display readings
        display_rdgs = []
        seen_disp = set()
        on_set = set(on_hira)

        def is_sokuon_artifact(r: str) -> bool:
            return r == "っ" or (r.endswith("っ") and r not in on_set and r not in kun_stems)

        for r, pct in corpus_rdgs:
            if is_sokuon_artifact(r):
                continue
            if pct < 3 and len(display_rdgs) >= 3:
                continue
            if r in seen_disp:
                continue
            if r in on_set:
                kind = "on"
                label = r
            elif r in kun_stems or r in kun_fulls:
                kind = "kun"
                # Find nice okurigana display if stem
                match_disp = next((d for st, fl, d in kun_entries if st == r or fl == r), r)
                label = match_disp
            else:
                # Could be rendaku or compound reading; only keep if high pct >= 10
                if pct < 10:
                    continue
                kind = "on" if len(r) <= 2 else "kun"
                label = r
            seen_disp.add(r)
            display_rdgs.append({"reading": r, "label": label, "kind": kind, "pct": pct})
            if len(display_rdgs) >= 5:
                break

        # Fallback if corpus readings were sparse (e.g., rare Joyo kanji)
        if not display_rdgs:
            for r in on_hira[:2]:
                if r not in seen_disp:
                    seen_disp.add(r)
                    display_rdgs.append({"reading": r, "label": r, "kind": "on", "pct": 0})
            for st, fl, d in kun_entries[:2]:
                if st not in seen_disp:
                    seen_disp.add(st)
                    display_rdgs.append({"reading": st, "label": d, "kind": "kun", "pct": 0})

        # Ensure at least one ON and one KUN are visible in display if both exist and high-ish
        if on_hira and not any(x["kind"] == "on" for x in display_rdgs) and len(display_rdgs) < 5:
            r = on_hira[0]
            if r not in seen_disp:
                seen_disp.add(r)
                display_rdgs.append({"reading": r, "label": r, "kind": "on", "pct": 0})

        primary_reading = display_rdgs[0]["reading"] if display_rdgs else (on_hira[0] if on_hira else (kun_entries[0][0] if kun_entries else ""))

        # AcceptedReadings: generous & fair (all display readings + major corpus >=5% + top 3 on + top 4 kun stems & fulls)
        accepted_r = []
        seen_ar = set()

        def add_ar(r: str):
            r = kata_to_hira(r.strip())
            if r and r != "っ" and not r.endswith("っ") and r not in seen_ar:
                seen_ar.add(r)
                accepted_r.append(r)

        add_ar(primary_reading)
        for d in display_rdgs:
            add_ar(d["reading"])
        for r, pct in corpus_rdgs:
            if pct >= 5:
                add_ar(r)
        for r in on_hira[:3]:
            add_ar(r)
        for st, fl, _ in kun_entries[:4]:
            add_ar(st)
            if fl != st and len(fl) <= 5:
                add_ar(fl)

        comps = [c for c in (kk[0] if kk else []) if c != k]
        comp_objs = [
            {"glyph": c, "name": component_label(c, kiku, kd_all)} for c in comps
        ]

        kanji_info[k] = {
            "kanji": k,
            "keyword": kw,
            "accepted_meanings": accepted_m,
            "primary_reading": primary_reading,
            "accepted_readings": accepted_r,
            "display_readings": display_rdgs,
            "on_readings": on_hira,
            "kun_readings": [d for _, _, d in kun_entries[:5]],
            "strokes": kd["strokes"],
            "grade": kd["grade"],
            "is_joyo": kd["grade"] in (1, 2, 3, 4, 5, 6, 8),
            "jiten_rank": kd["jiten_rank"] if kd["jiten_rank"] is not None else 99999,
            "components": comps,
            "component_objs": comp_objs,
            "twins": [],  # populated next
        }

    # 2. Build symmetric visual twin lists (WK visually similar + shared phonetic/body component)
    primary_twins = defaultdict(set)
    for k in target_kanji:
        kk = kiku.get(k)
        if kk and kk[8]:
            for s in kk[8]:
                if s in target_kanji and s != k:
                    primary_twins[k].add(s)
                    primary_twins[s].add(k)
        for s in sim_tsv.get(k, ()):
            if s in target_kanji and s != k:
                primary_twins[k].add(s)
                primary_twins[s].add(k)
    # Also ensure every hand-curated ATOMIC_DIFF_NOTES pair is linked
    for a, b in list(ATOMIC_DIFF_NOTES.keys()):
        if a in target_kanji and b in target_kanji:
            primary_twins[a].add(b)
            primary_twins[b].add(a)

    for k in target_kanji:
        info = kanji_info[k]
        p_set = primary_twins[k]
        # Secondary shared-component candidates (sharing a distinctive body/phonetic component)
        sec_scores = Counter()
        for c in info["components"]:
            if c in GENERIC_RADICALS:
                continue
            mates = comp_to_kanji.get(c, set())
            if 2 <= len(mates) <= 18:
                for m in mates:
                    if m != k and m not in p_set and m in target_kanji:
                        # Prefer close stroke count (visually confusable!)
                        s_diff = abs(kanji_info[m]["strokes"] - info["strokes"])
                        if s_diff <= 5:
                            sec_scores[m] += 10 - s_diff

        scored = []
        for t in p_set:
            # Prefer twins that share a component or have a curated note + high frequency
            shared = set(info["components"]) & set(kanji_info[t]["components"])
            has_note = (k, t) in ATOMIC_DIFF_NOTES or (t, k) in ATOMIC_DIFF_NOTES
            score = 1000 + (200 if has_note else 0) + len(shared) * 120 - kanji_info[t]["jiten_rank"] * 0.05
            scored.append((score, t, True))
        for t, sc in sec_scores.items():
            score = 200 + sc * 30 - kanji_info[t]["jiten_rank"] * 0.05
            scored.append((score, t, False))

        scored.sort(key=lambda x: -x[0])
        # Keep top 6 visual twins for UI contrast, and keep full primary twin set for spacing
        info["twins_ui"] = [t for _, t, _ in scored[:6]]
        info["twins_spacing"] = set([t for _, t, is_p in scored if is_p] + [t for _, t, _ in scored[:4]])

        # Fallback: if a kanji still has 0 visual twins, link close-stroke kanji sharing a component or containment
        if not info["twins_ui"]:
            fb_scores = Counter()
            for c in info["components"]:
                for m in comp_to_kanji.get(c, ()):
                    if m != k and m in target_kanji:
                        s_diff = abs(kanji_info[m]["strokes"] - info["strokes"])
                        if s_diff <= 4:
                            fb_scores[m] += 10 - s_diff
            for m in comp_to_kanji.get(k, ()):
                if m != k and m in target_kanji:
                    s_diff = abs(kanji_info[m]["strokes"] - info["strokes"])
                    if s_diff <= 5:
                        fb_scores[m] += 14 - s_diff
            for c in info["components"]:
                if c in target_kanji and c != k:
                    s_diff = abs(kanji_info[c]["strokes"] - info["strokes"])
                    if s_diff <= 5:
                        fb_scores[c] += 14 - s_diff
            fb_sorted = sorted(fb_scores.items(), key=lambda kv: (-kv[1], kanji_info[kv[0]]["jiten_rank"]))
            info["twins_ui"] = [t for t, _ in fb_sorted[:3]]

    # 3. Attach curated meaning-contrast pairs (e.g. 事 こと vs 物 もの) without crowding visual twins
    meaning_links = defaultdict(list)
    for a, b in MEANING_CONTRAST_PAIRS:
        if a in target_kanji and b in target_kanji:
            if b not in meaning_links[a]:
                meaning_links[a].append(b)
            if a not in meaning_links[b]:
                meaning_links[b].append(a)
    for k in target_kanji:
        vis_set = set(kanji_info[k]["twins_ui"])
        kanji_info[k]["meaning_twins"] = [t for t in meaning_links.get(k, ()) if t not in vis_set][:2]

    return kanji_info



def order_kanji_anti_blindness(kanji_info: dict, min_twin_gap: int = 25):
    """
    Order kanji frequency-first (Jiten rank) while respecting:
    1. Component prerequisites (when component A is a curriculum kanji of B, A precedes B,
       with cycle-breaking and bounded pull-forward so rare phonetic components don't drag
       obscure kanji ahead of Level 1 basics unless genuinely useful).
    2. Anti-interference visual-twin spacing (avoid placing visual twins within `min_twin_gap`
       kanji of each other).
    """
    all_k = set(kanji_info.keys())

    # Build component prerequisite DAG: A -> B means A should come before B.
    # Smart sentence-friendly rule: enforce component prerequisite whenever component A
    # is reasonably common relative to B (`rank(A) <= max(rank(B) * 3, 350)` and `<= 1800`,
    # or `rank(A) <= rank(B) + 500`), so common building blocks (`目`->`見`, `口`->`言`,
    # `田`+`心`->`思`, `門`+`日`->`間`, `寺`->`時`/`持`/`待`/`特`, `青`->`情`/`静`/`精`/`晴`)
    # ALWAYS come first without dragging rare filler kanji like `丁` (#796) ahead of
    # core anime sentence starters like `何` (#5)!
    prereqs = defaultdict(set)
    dependents = defaultdict(set)
    for k, info in kanji_info.items():
        k_rank = info["jiten_rank"]
        for c in info["components"]:
            if c in all_k and c != k:
                c_rank = kanji_info[c]["jiten_rank"]
                if c_rank <= min(1800, max(k_rank * 2, 200)) or (k_rank > 200 and c_rank <= k_rank + 500):
                    prereqs[k].add(c)
                    dependents[c].add(k)

    # Break any cycles in component graph by removing edges pointing from rarer -> more frequent
    # (standard DFS cycle removal)
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {k: WHITE for k in all_k}
    edges_to_drop = []

    def dfs(u):
        color[u] = GRAY
        for v in list(dependents[u]):
            if color[v] == GRAY:
                # Cycle detected: drop edge u -> v
                edges_to_drop.append((u, v))
            elif color[v] == WHITE:
                dfs(v)
        color[u] = BLACK

    for k in sorted(all_k, key=lambda x: kanji_info[x]["jiten_rank"]):
        if color[k] == WHITE:
            dfs(k)

    for u, v in edges_to_drop:
        dependents[u].discard(v)
        prereqs[v].discard(u)

    # Propagate effective priority rank upward to prerequisites so components arrive right before
    # the first common kanji that needs them!
    eff_rank = {k: float(kanji_info[k]["jiten_rank"]) for k in all_k}
    # Topological order (reverse) for DP
    in_deg = {k: len(prereqs[k]) for k in all_k}
    topo = []
    q = [k for k in all_k if in_deg[k] == 0]
    while q:
        u = q.pop()
        topo.append(u)
        for v in dependents[u]:
            in_deg[v] -= 1
            if in_deg[v] == 0:
                q.append(v)

    for u in reversed(topo):
        if dependents[u]:
            child_min = min(eff_rank[v] for v in dependents[u])
            # Pull component slightly ahead of its earliest dependent
            eff_rank[u] = min(eff_rank[u], child_min - 0.1)

    # Greedy priority scheduler with anti-interference twin cooldown
    rem_prereqs = {k: len(prereqs[k]) for k in all_k}
    ready = set(k for k in all_k if rem_prereqs[k] == 0)

    ordered = []
    placed_pos = {}

    for pos in range(len(all_k)):
        # Evaluate ready candidates
        # Sort ready by (eff_rank, jiten_rank)
        sorted_ready = sorted(ready, key=lambda x: (eff_rank[x], kanji_info[x]["jiten_rank"]))

        chosen = None
        # First pass: pick highest-priority kanji with all placed twins at distance >= min_twin_gap
        for cand in sorted_ready:
            twins = kanji_info[cand]["twins_spacing"]
            ok = True
            for t in twins:
                tp = placed_pos.get(t)
                if tp is not None and (pos - tp) < min_twin_gap:
                    ok = False
                    break
            if ok:
                chosen = cand
                break

        # Fallback: if every ready kanji has a recent twin, pick the one maximizing min twin distance
        # (with priority tie-breaker)
        if chosen is None:
            best_key = None
            for cand in sorted_ready[:40]:
                twins = kanji_info[cand]["twins_spacing"]
                dists = [pos - placed_pos[t] for t in twins if t in placed_pos]
                min_d = min(dists) if dists else 9999
                key = (-min_d, eff_rank[cand], kanji_info[cand]["jiten_rank"])
                if best_key is None or key < best_key:
                    best_key = key
                    chosen = cand

        ordered.append(chosen)
        placed_pos[chosen] = pos
        ready.remove(chosen)
        for dep in dependents[chosen]:
            rem_prereqs[dep] -= 1
            if rem_prereqs[dep] == 0:
                ready.add(dep)

    return ordered, placed_pos, prereqs



def compute_component_diff(
    k: str,
    twin: str,
    kanji_info: dict,
    kiku: dict,
    kd_all: dict,
    *,
    kind: str = "visual",
):
    """Compute exact shared vs differentiating components between `k` and `twin`."""
    t_info = kanji_info[twin]
    if kind == "meaning":
        note = MEANING_CONTRAST_PAIRS.get((k, twin)) or MEANING_CONTRAST_PAIRS.get((twin, k)) or ""
        return {
            "k": twin,
            "kind": "meaning",
            "kw": t_info["keyword"],
            "ms": [m.lower() for m in t_info["accepted_meanings"]],
            "r": t_info["primary_reading"],
            "rs": list(t_info["accepted_readings"]),
            "shared": [],
            "selfDiff": [],
            "twinDiff": [],
            "note": note,
            "strokes": t_info["strokes"],
        }

    c_self = kanji_info[k]["components"]
    c_twin = kanji_info[twin]["components"]
    s_self = set(c_self)
    s_twin = set(c_twin)
    shared = [c for c in c_self if c in s_twin]
    only_self = [c for c in c_self if c not in s_twin]
    only_twin = [c for c in c_twin if c not in s_self]

    def fmt(lst):
        out = []
        for g in lst:
            nm = component_label(g, kiku, kd_all)
            out.append({"g": g, "n": nm})
        return out

    note = ATOMIC_DIFF_NOTES.get((k, twin)) or ATOMIC_DIFF_NOTES.get((twin, k)) or ""

    return {
        "k": twin,
        "kw": t_info["keyword"],
        "ms": [m.lower() for m in t_info["accepted_meanings"]],
        "r": t_info["primary_reading"],
        "rs": list(t_info["accepted_readings"]),
        "shared": fmt(shared),
        "selfDiff": fmt(only_self),
        "twinDiff": fmt(only_twin),
        "note": note,
        "strokes": t_info["strokes"],
    }


def refresh_curriculum_confusables(
    items: list[dict],
    visual_sim: dict[str, list] | None = None,
    *,
    max_visual_twins: int = 6,
    max_meaning_twins: int = 2,
) -> dict[str, int]:
    """
    Upgrade `confusables` in place on an existing curriculum stream (`curriculum*.json`):
      1. Preserves existing visual twins and expands with curated `ATOMIC_DIFF_NOTES` pairs (symmetric).
      2. Fills any zero-twin kanji (and enriches weak 0-note pairs) using `visual_sim` + component containment.
      3. Restores full un-truncated `accepted_meanings` (`ms`) & `accepted_readings` (`rs`) on every twin.
      4. Attaches curated `MEANING_CONTRAST_PAIRS` (`kind: "meaning"`, e.g. 事 vs 物) without crowding visual twins.
    """
    kanji_items = [x for x in items if x.get("kind") == "kanji"]
    k_map = {x["kanji"]: x for x in kanji_items}
    all_ks = set(k_map.keys())

    # Extract clean component lists & labels per kanji (ignore phoneticRoot entries)
    comp_list_by_k: dict[str, list[dict[str, str]]] = {}
    comp_inv: dict[str, set[str]] = defaultdict(set)
    for k, it in k_map.items():
        clean: list[dict[str, str]] = []
        seen_g: set[str] = set()
        for c in it.get("components") or []:
            if c.get("phoneticRoot"):
                continue
            g = c.get("glyph") or c.get("g") or ""
            n = c.get("name") or c.get("n") or RADICAL_NAMES.get(g, "")
            if g and g != k and g not in seen_g:
                seen_g.add(g)
                clean.append({"g": g, "n": n})
                comp_inv[g].add(k)
        comp_list_by_k[k] = clean

    # Collect existing visual twins + reverse mentions + curated ATOMIC_DIFF_NOTES
    orig_vis: dict[str, list[str]] = {}
    rev_vis: dict[str, list[str]] = defaultdict(list)
    for k, it in k_map.items():
        lst: list[str] = []
        for tw in it.get("confusables") or []:
            if tw.get("kind") == "meaning":
                continue
            tk = tw.get("k") or ""
            if tk in all_ks and tk != k and tk not in lst:
                lst.append(tk)
                rev_vis[tk].append(k)
        orig_vis[k] = lst

    atomic_links: dict[str, list[str]] = defaultdict(list)
    for a, b in ATOMIC_DIFF_NOTES:
        if a in all_ks and b in all_ks and a != b:
            if b not in atomic_links[a]:
                atomic_links[a].append(b)
            if a not in atomic_links[b]:
                atomic_links[b].append(a)

    meaning_links: dict[str, list[str]] = defaultdict(list)
    for a, b in MEANING_CONTRAST_PAIRS:
        if a in all_ks and b in all_ks and a != b:
            if b not in meaning_links[a]:
                meaning_links[a].append(b)
            if a not in meaning_links[b]:
                meaning_links[b].append(a)

    def make_entry(k: str, tk: str, kind: str = "visual") -> dict:
        t_it = k_map[tk]
        all_ms = list(dict.fromkeys([t_it["keyword"].lower()] + [m.lower() for m in t_it.get("accepted_meanings") or []]))
        all_rs = list(dict.fromkeys([t_it["primary_reading"]] + list(t_it.get("accepted_readings") or [])))
        all_rs = [r for r in all_rs if r]
        if kind == "meaning":
            note = MEANING_CONTRAST_PAIRS.get((k, tk)) or MEANING_CONTRAST_PAIRS.get((tk, k)) or ""
            return {
                "k": tk,
                "kind": "meaning",
                "kw": t_it["keyword"],
                "ms": all_ms,
                "r": t_it["primary_reading"],
                "rs": all_rs,
                "shared": [],
                "selfDiff": [],
                "twinDiff": [],
                "note": note,
                "strokes": t_it["strokes"],
            }
        c_self = comp_list_by_k[k]
        c_twin = comp_list_by_k[tk]
        s_self = {c["g"] for c in c_self}
        s_twin = {c["g"] for c in c_twin}
        shared = [c for c in c_self if c["g"] in s_twin]
        self_diff = [c for c in c_self if c["g"] not in s_twin]
        twin_diff = [c for c in c_twin if c["g"] not in s_self]
        note = ATOMIC_DIFF_NOTES.get((k, tk)) or ATOMIC_DIFF_NOTES.get((tk, k)) or ""
        if not note and not self_diff and not twin_diff:
            # Never leave a twin card with empty diff & empty note
            s_a, s_b = k_map[k]["strokes"], t_it["strokes"]
            note = f"{k} ({k_map[k]['keyword']}, {s_a} strokes) vs {tk} ({t_it['keyword']}, {s_b} strokes)"
        return {
            "k": tk,
            "kw": t_it["keyword"],
            "ms": all_ms,
            "r": t_it["primary_reading"],
            "rs": all_rs,
            "shared": shared,
            "selfDiff": self_diff,
            "twinDiff": twin_diff,
            "note": note,
            "strokes": t_it["strokes"],
        }

    stats = {"total": len(kanji_items), "filled_zero": 0, "visual_edges": 0, "meaning_edges": 0, "still_zero": 0}
    for k, it in k_map.items():
        was_zero = not orig_vis[k]
        chosen: list[str] = []
        seen: set[str] = {k}

        def add_vis(tk: str) -> None:
            if tk in all_ks and tk not in seen and len(chosen) < max_visual_twins:
                seen.add(tk)
                chosen.append(tk)

        # 1. Existing visual twins first (preserve proven WaniKani/sim_tsv links)
        for tk in orig_vis[k]:
            add_vis(tk)

        # 2. Curated ATOMIC_DIFF_NOTES pairs (sorted by frequency/level so core lookalikes like 事<->専/当 land cleanly)
        for tk in sorted(atomic_links.get(k, ()), key=lambda t: (k_map[t]["level"], k_map[t]["jiten_rank"])):
            add_vis(tk)

        # 3. Reverse-mentioned visual twins (restore symmetry for twins that already list `k`!)
        for tk in sorted(rev_vis.get(k, ()), key=lambda t: (k_map[t]["level"], k_map[t]["jiten_rank"])):
            add_vis(tk)

        # 4. Visual glyph similarity + component containment fallback when a kanji still has < 2 visual twins
        if len(chosen) < 2 and visual_sim:
            target_n = 3 if not chosen else 2
            for sc, sim, tk in visual_sim.get(k, ()):
                if len(chosen) >= target_n:
                    break
                if sim >= 0.62 or sc >= 0.72:
                    add_vis(tk)

        # 5. Final structural fallback if still 0 (component containment or shared components)
        if not chosen:
            fb: list[tuple[int, int, str]] = []
            st_k = it["strokes"]
            c_glyphs = {c["g"] for c in comp_list_by_k[k]}
            for m in comp_inv.get(k, ()):
                if m in all_ks and m not in seen:
                    fb.append((0, abs(k_map[m]["strokes"] - st_k), m))
            for g in c_glyphs:
                if g in all_ks and g not in seen:
                    fb.append((1, abs(k_map[g]["strokes"] - st_k), g))
                for m in comp_inv.get(g, ()):
                    if m in all_ks and m not in seen:
                        fb.append((2, abs(k_map[m]["strokes"] - st_k), m))
            fb.sort(key=lambda x: (x[0], x[1], k_map[x[2]]["jiten_rank"]))
            for _, _, tk in fb:
                if len(chosen) >= 3:
                    break
                add_vis(tk)

        # Reorder slightly so curated ATOMIC_DIFF_NOTES pairs appear near the front
        chosen_entries = [make_entry(k, tk, "visual") for tk in chosen]

        # Append curated meaning-contrast twins (skipping any already in visual twins)
        meaning_entries = []
        for tk in meaning_links.get(k, ()):
            if tk not in seen and len(meaning_entries) < max_meaning_twins:
                seen.add(tk)
                meaning_entries.append(make_entry(k, tk, "meaning"))

        it["confusables"] = chosen_entries + meaning_entries
        stats["visual_edges"] += len(chosen_entries)
        stats["meaning_edges"] += len(meaning_entries)
        if was_zero and chosen_entries:
            stats["filled_zero"] += 1
        if not it["confusables"]:
            stats["still_zero"] += 1

    return stats

