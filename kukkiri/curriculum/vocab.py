"""Kanji-locked i+1 vocabulary selection, common-word inclusion, rare-word pruning, and level balancing."""

from __future__ import annotations

from collections import Counter, defaultdict

from kukkiri.curriculum.data import COMMON_RANK, KEPT_WORDS, NUM_LEVELS, RARE_RANK
from kukkiri.curriculum.sources import make_furigana
from kukkiri.jp import kata_to_hira

def select_vocab_per_kanji(ordered_kanji: list[str], kanji_pos: dict, kanji_info: dict, vocab_map: dict):
    """
    Strict kanji-locked i+1 vocabulary pairing:
    Every word is placed at the position of its LAST-introduced kanji (`unlock_pos`).
    For each kanji, pick 2-4 crisp, modern, high-frequency words covering its main readings.
    """
    # Group candidate words by unlock_pos (index of last kanji in the word)
    unlocked_at = defaultdict(list)
    for expr, rec in vocab_map.items():
        ks = rec["kanji"]
        if not ks:
            continue
        upos = max(kanji_pos[k] for k in ks)
        unlocked_at[upos].append(rec)

    selected_by_kanji_pos = defaultdict(list)
    used_words = set()
    kanji_word_count = Counter()  # how many selected words contain each kanji (including later words)

    for pos, k in enumerate(ordered_kanji):
        cands = unlocked_at.get(pos, [])
        if not cands:
            continue

        info = kanji_info[k]
        target_rdgs = [d["reading"] for d in info["display_readings"][:3]]

        def word_score(rec, covered_rdgs):
            # Lower score is better
            tier = rec["tier"]
            # Penalize single-kanji words that are identical to the kanji unless it's super common standalone
            is_single_same = (rec["expr"] == k)
            eff = rec["eff_freq"]
            if rec["in_manabi"]:
                base = rec["manabi_rank"] * 0.8
            else:
                base = 3000 + eff

            # Sweet spot length: 2-3 chars (classic vocab compound or verb/adj)
            l = len(rec["expr"])
            len_pen = 0 if l in (2, 3) else (400 if l == 4 else (1200 if l == 1 else 2500))
            if is_single_same and not rec["in_manabi"] and eff > 1500:
                len_pen += 3000

            # Reading coverage bonus: reward covering a major reading of `k` not yet covered!
            rdg = rec["primary_reading"]
            rdg_bonus = 0
            matched_r = None
            for idx, tr in enumerate(target_rdgs):
                if tr and tr in rdg:
                    matched_r = tr
                    if tr not in covered_rdgs:
                        rdg_bonus = -1800 if idx == 0 else -1100
                    break

            # Slight bonus for 2-kanji compounds where partner kanji was learned relatively recently
            # (reinforces existing kanji!)
            return (tier, base + len_pen + rdg_bonus), matched_r

        # Target 3 words per kanji (up to 4 if Manabi core words are waiting, 2 minimum if scarce)
        chosen = []
        covered_rdgs = set()
        remaining = [c for c in cands if c["expr"] not in used_words]

        # Decide cap: 3 by default, 4 if there are multiple Manabi core words unlocked here!
        manabi_here = sum(1 for c in remaining if c["in_manabi"])
        target_n = 4 if manabi_here >= 3 else 3

        while len(chosen) < target_n and remaining:
            best_idx = None
            best_key = None
            best_mr = None
            for idx, c in enumerate(remaining):
                # Avoid selecting tier 3 (archaic/uk) unless we have < 2 words so far
                if c["tier"] >= 3 and len(chosen) >= 2:
                    continue
                # Avoid picking 2 words with identical primary reading (homophones) on same kanji
                if any(c["primary_reading"] == x["primary_reading"] for x in chosen) and len(remaining) > 2:
                    continue
                key, mr = word_score(c, covered_rdgs)
                if best_key is None or key < best_key:
                    best_key = key
                    best_idx = idx
                    best_mr = mr
            if best_idx is None:
                break
            pick = remaining.pop(best_idx)
            chosen.append(pick)
            used_words.add(pick["expr"])
            if best_mr:
                covered_rdgs.add(best_mr)
            for ck in pick["kanji"]:
                kanji_word_count[ck] += 1

        # Enrich chosen words with furigana and unlock kanji info
        for pick in chosen:
            if not pick.get("manabi_furigana"):
                pick["furigana"] = make_furigana(pick["expr"], pick["primary_reading"])
            else:
                pick["furigana"] = pick["manabi_furigana"]
            pick["unlock_kanji"] = k
            pick["unlock_pos"] = pos
            selected_by_kanji_pos[pos].append(pick)

    # Second pass: for any kanji that STILL got 0 words at its own unlock_pos (usually very first
    # few kanji like 乙 or rare Joyo kanji whose only words need a slightly later kanji — wait,
    # if a word needs a later kanji it can't unlock early, so we only check if a later word already
    # contains `k`; if `kanji_word_count[k] == 0`, add 1-2 words from the earliest pos where a word
    # containing `k` becomes kanji-locked!).
    zero_word_kanji = [k for k in ordered_kanji if kanji_word_count[k] == 0]
    if zero_word_kanji:
        zero_set = set(zero_word_kanji)
        # Map each zero_kanji -> candidate words containing it (anywhere) sorted by (unlock_pos, tier, eff_freq)
        by_zk = defaultdict(list)
        for expr, rec in vocab_map.items():
            if expr in used_words:
                continue
            hit = [k for k in rec["kanji"] if k in zero_set]
            if not hit:
                continue
            upos = max(kanji_pos[k] for k in rec["kanji"])
            for zk in hit:
                by_zk[zk].append((upos, rec["tier"], rec["eff_freq"], rec))
        for zk in zero_word_kanji:
            opts = sorted(by_zk.get(zk, []), key=lambda x: (x[1] >= 3, x[0], x[2]))
            added = 0
            for upos, _, _, rec in opts:
                if rec["expr"] in used_words:
                    continue
                if not rec.get("manabi_furigana"):
                    rec["furigana"] = make_furigana(rec["expr"], rec["primary_reading"])
                else:
                    rec["furigana"] = rec["manabi_furigana"]
                rec["unlock_kanji"] = ordered_kanji[upos]
                rec["unlock_pos"] = upos
                selected_by_kanji_pos[upos].append(rec)
                used_words.add(rec["expr"])
                for ck in rec["kanji"]:
                    kanji_word_count[ck] += 1
                added += 1
                if added >= 2:
                    break

    return selected_by_kanji_pos, kanji_word_count


def add_common_words(selected_by_pos: dict, kanji_pos: dict, vocab_map: dict) -> dict[int, list[dict]]:
    """
    The common words the limit on words per kanji leaves out (何, 時, 思い出す), by unlock position:
    every Manabi word, and the rest of Jiten's top COMMON_RANK. Another spelling of a word that has
    a card gets none, nor does a phrase, as its words are taught on their own.
    """
    kanji_by_reading = defaultdict(list)
    used = set()
    for words in selected_by_pos.values():
        for w in words:
            used.add(w["expr"])
            kanji_by_reading[w["primary_reading"]].append(set(w["kanji"]))

    def is_common(rec):
        if rec["in_manabi"]:
            return True
        is_phrase = any(p.startswith("expressions") for p in rec["pos"])
        return rec["tier"] <= 1 and not is_phrase and (rec["jiten_rank"] or float("inf")) <= COMMON_RANK

    common = [rec for expr, rec in vocab_map.items() if expr not in used and rec["kanji"] and is_common(rec)]
    added = defaultdict(list)
    for rec in sorted(common, key=lambda r: (not r["in_manabi"], r["manabi_rank"] or r["jiten_rank"])):
        ks = set(rec["kanji"])
        others = kanji_by_reading[rec["primary_reading"]]
        if any(ks <= o or o <= ks for o in others):
            continue
        others.append(ks)
        rec["furigana"] = rec.get("manabi_furigana") or make_furigana(rec["expr"], rec["primary_reading"])
        added[max(kanji_pos[k] for k in ks)].append(rec)
    return added


def drop_rare_words(words_by_pos: list[dict[int, list[dict]]], kanji_info: dict) -> None:
    """
    Take out the words Jiten ranks lower than RARE_RANK, the rarest first. Its list is mostly
    fiction, so words JMdict marks as common stay. So do Manabi's, each kanji's most common
    word, the only word with a reading its kanji has 10% of the time or more, and two words for each kanji.
    """
    positions = sorted(set().union(*words_by_pos))
    words = [w for pos in positions for by_pos in words_by_pos for w in by_pos.get(pos, [])]

    def rank(w):
        return w["jiten_rank"] or float("inf")

    def main_readings(w):
        reading = kata_to_hira(w["primary_reading"])
        return {
            (k, r["reading"])
            for k in w["kanji"]
            for r in kanji_info[k]["display_readings"]
            if (r.get("pct") or 0) >= 10 and r["reading"] in reading
        }

    words_left = Counter(k for w in words for k in set(w["kanji"]))
    readings_left = Counter(r for w in words for r in main_readings(w))
    kept = set(KEPT_WORDS)
    for k in words_left:
        kept.add(min((w for w in words if k in w["kanji"]), key=rank)["expr"])

    dropped = set()
    for w in sorted(words, key=rank, reverse=True):
        ks, readings = set(w["kanji"]), main_readings(w)
        if rank(w) <= RARE_RANK or w["in_manabi"] or w["expr"] in kept or w["is_marked_common"]:
            continue
        if any(words_left[k] <= 2 for k in ks) or any(readings_left[r] <= 1 for r in readings):
            continue
        dropped.add(w["expr"])
        words_left.subtract(ks)
        readings_left.subtract(readings)
    for by_pos in words_by_pos:
        for pos, ws in by_pos.items():
            by_pos[pos] = [w for w in ws if w["expr"] not in dropped]


def balance_levels(sizes: list[int]) -> list[int]:
    """Each wave's level, from the cards in each wave, so that every level has about as many cards as the rest."""
    per_level = sum(sizes) / NUM_LEVELS
    levels, before = [], 0
    for size in sizes:
        levels.append(int((before + size / 2) / per_level) + 1)
        before += size
    return levels

