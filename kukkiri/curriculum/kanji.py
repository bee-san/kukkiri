"""Kanji metadata construction, visual-twin graph, component diffing, and anti-blindness ordering."""

from __future__ import annotations

import re
from collections import Counter, defaultdict

from kukkiri.curriculum.data import ATOMIC_DIFF_NOTES, GENERIC_RADICALS, RADICAL_NAMES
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
        # Keep top 5 twins for UI contrast, and keep full primary twin set for spacing
        info["twins_ui"] = [t for _, t, _ in scored[:5]]
        info["twins_spacing"] = set([t for _, t, is_p in scored if is_p] + [t for _, t, _ in scored[:4]])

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



def compute_component_diff(k: str, twin: str, kanji_info: dict, kiku: dict, kd_all: dict):
    """Compute exact shared vs differentiating components between `k` and `twin`."""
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

    t_info = kanji_info[twin]
    return {
        "k": twin,
        "kw": t_info["keyword"],
        "ms": [m.lower() for m in t_info["accepted_meanings"][:6]],
        "r": t_info["primary_reading"],
        "rs": t_info["accepted_readings"][:6],
        "shared": fmt(shared),
        "selfDiff": fmt(only_self),
        "twinDiff": fmt(only_twin),
        "note": note,
        "strokes": t_info["strokes"],
    }

