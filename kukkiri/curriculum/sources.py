"""Loaders and parsers for KANJIDIC2, Kiku DB, Manabi CSV, similar_kanji.tsv, and JMdict XML."""

from __future__ import annotations

import csv
import gzip
import html
import json
import re
import sqlite3
import tarfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from kukkiri.curriculum.data import FIRST_MEANING, FURIGANA, LEFT_OUT, MANABI_FIXES, UNRANKED
from kukkiri.jp import POTENTIAL, extract_word_kanji, is_kanji, kata_to_hira
from kukkiri.paths import (
    JMDICT_GZ_PATH,
    KANJI_DB_PATH,
    KIKU_DB_TAR_PATH,
    MANABI_CSV_PATH,
    SIMILAR_TSV_PATH,
)

def clean_meaning_str(m: str) -> str:
    s = html.unescape(m).strip()
    s = re.sub(r"\([^)]*\)", "", s).strip()
    s = s.replace("occurence", "occurrence").replace("Occurence", "Occurrence")
    s = re.sub(r"\s+", " ", s)
    return s


def normalize_manabi_expr(expr: str, primary_reading: str) -> str | None:
    """Clean Manabi learner annotations like 見事(な), 感心(する), 一時(的), 人[じん]."""
    # Skip bracket-disambiguated duplicate suffix forms like 人[じん], 時[じ], 初[はつ]
    if "[" in expr or "]" in expr:
        return None
    # Handle parenthetical grammar suffixes like (する), (な), (の), (に), (だ), (と), (を)
    s = re.sub(r"[\(（](?:する|な|の|に|だ|と|を|が|て|た)[\)）]", "", expr)
    # Handle optional prefix/suffix kanji/kana in parens like 一時(的) or (お)茶:
    # if the inner text is part of the reading (or kanji), remove just the parens;
    # otherwise strip the parenthetical altogether.
    def _paren_sub(m):
        inner = m.group(1)
        if not inner:
            return ""
        if any(is_kanji(c) for c in inner):
            return inner
        if kata_to_hira(inner) in primary_reading:
            return inner
        return ""
    s = re.sub(r"[\(（]([^)）]*)[\)）]", _paren_sub, s).strip()
    # Reject anything still containing ASCII, spaces, tildes, or punctuation
    if not s or re.search(r"[\[\]\(\)（）~～〜\sA-Za-z0-9・、。！？]", s):
        return None
    return s


def make_furigana(expr: str, reading: str) -> str:
    """Align kanji expression with hiragana reading into Kiku's `漢字[かんじ]` ruby format."""
    if expr in FURIGANA:
        return FURIGANA[expr]
    if not any(is_kanji(c) or c == "々" for c in expr):
        return expr
    # Split expr into alternating (is_kanji_chunk, text) segments
    # Treat 々 as part of kanji chunk
    segs = []
    cur_is_k = None
    buf = []
    for ch in expr:
        k = is_kanji(ch) or ch == "々"
        if cur_is_k is None:
            cur_is_k = k
            buf = [ch]
        elif k == cur_is_k:
            buf.append(ch)
        else:
            segs.append((cur_is_k, "".join(buf)))
            cur_is_k = k
            buf = [ch]
    if buf:
        segs.append((cur_is_k, "".join(buf)))

    if len(segs) == 1 and segs[0][0]:
        return f"{expr}[{reading}]"

    # Build regex matching literal kana chunks (converted to hira) with wildcards for kanji chunks
    rdg_hira = kata_to_hira(reading)
    pat_parts = ["^"]
    for is_k, txt in segs:
        if is_k:
            pat_parts.append("(.+?)")
        else:
            pat_parts.append("(" + re.escape(kata_to_hira(txt)) + ")")
    pat_parts.append("$")
    m = re.match("".join(pat_parts), rdg_hira)
    if not m:
        return f"{expr}[{reading}]"

    out = []
    for idx, (is_k, txt) in enumerate(segs, start=1):
        grp = m.group(idx)
        if is_k:
            if out and not out[-1].endswith(" "):
                out.append(" ")
            out.append(f"{txt}[{grp}]")
        else:
            out.append(txt)
    return "".join(out).strip()


def load_kanji_sources():
    conn = sqlite3.connect(f"file:{KANJI_DB_PATH}?mode=ro", uri=True)
    cur = conn.cursor()
    kd_all = {}
    for row in cur.execute(
        "SELECT literal, meanings, on_readings, kun_readings, stroke_count, grade, radical, kanjidic_frequency, jiten_rank FROM kanji"
    ):
        kd_all[row[0]] = {
            "literal": row[0],
            "meanings": [x for x in row[1].split("\x1f") if x] if row[1] else [],
            "on": [x for x in row[2].split("\x1f") if x] if row[2] else [],
            "kun": [x for x in row[3].split("\x1f") if x] if row[3] else [],
            "strokes": row[4],
            "grade": row[5],
            "radical": row[6],
            "kd_freq": row[7],
            "jiten_rank": row[8],
        }
    conn.close()

    with tarfile.open(KIKU_DB_TAR_PATH) as tf:
        kiku = json.loads(
            gzip.decompress(tf.extractfile("kiku_db_kanji_compact.json.gz").read())
        )

    sim_tsv = defaultdict(set)
    with open(SIMILAR_TSV_PATH, encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.startswith("#") or line.startswith("kanji_a"):
                continue
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                a, b = parts[0], parts[1]
                sim_tsv[a].add(b)
                sim_tsv[b].add(a)

    return kd_all, kiku, sim_tsv


def load_manabi(path: Path | None = None):
    """Return dict expr -> {reading, furigana, meaning, rank, notes}."""
    manabi = {}
    manabi_kanji = set()
    with open(path or MANABI_CSV_PATH, encoding="utf-8-sig") as f:
        for row_idx, r in enumerate(csv.reader(f)):
            if not r or not r[0].strip():
                continue
            expr = r[0].strip()
            raw_rdg = r[1].strip() if len(r) > 1 else ""
            raw_furi = r[2].strip() if len(r) > 2 else ""
            # Some of Manabi's meanings have zero-width spaces in them
            meaning = html.unescape(r[4].strip()).replace("\u200b", "") if len(r) > 4 else ""
            notes = html.unescape(r[14].strip()) if len(r) > 14 else ""
            # Handle multiple readings separated by ・ or /
            rdgs = [
                kata_to_hira(x.strip())
                for x in re.split(r"[・/、,]", raw_rdg)
                if x.strip()
            ]
            # Handle multiple expressions like "何" or "私・僕"
            exprs = [x.strip() for x in re.split(r"[・/]", expr) if x.strip()]
            for raw_ex in exprs:
                if not rdgs:
                    continue
                ex = normalize_manabi_expr(raw_ex, rdgs[0])
                if not ex:
                    continue
                ks = extract_word_kanji(ex)
                manabi_kanji.update(ks)
                if ks and ex not in manabi:
                    furi_raw = raw_furi.split("・")[0].strip() if raw_furi else ""
                    furi_clean = re.sub(r"[\(（](?:する|な|の|に|だ|と|を|が)[\)）]", "", furi_raw)
                    if "(" in furi_clean or ")" in furi_clean or "（" in furi_clean:
                        furi_clean = ""
                    # A reading goes over everything back to the last space: こ in 閉[と]じ込[こ]める is じ込's
                    furi_clean = re.sub(r"(\][ぁ-ん]+)(?=[一-鿿]+\[)", r"\1 ", furi_clean)
                    manabi[ex] = {
                        "expr": ex,
                        "primary_reading": rdgs[0],
                        "readings": rdgs,
                        "furigana": furi_clean,
                        "meaning": meaning,
                        "rank": row_idx + 1,
                        "notes": notes,
                    }
    for expr, fix in MANABI_FIXES.items():
        manabi[expr].update(fix)
    return manabi, manabi_kanji


def is_potential_form(expr: str, rec: dict, vocab_map: dict) -> bool:
    """Whether a word is only the “can do” form of another: a verb in る after an え sound, whose meaning is “to be able to”."""
    if len(expr) < 3 or expr[-1] != "る" or expr[-2] not in POTENTIAL or "to be able to" not in rec["main_def"]:
        return False
    return expr[:-2] + POTENTIAL[expr[-2]] in vocab_map


def get_meanings(senses: list[dict], expr: str, reading: str) -> list[list[str]]:
    """The meanings a spelling has with a reading, leaving out old ones after the first. 篤い (あつい) isn't “thick”, as 厚い is."""
    senses = [
        s for s in senses
        if (not s["spellings"] or expr in s["spellings"]) and (not s["readings"] or reading in s["readings"])
    ]
    first = FIRST_MEANING.get(expr)
    meanings = [
        sorted(s["meaning"], key=lambda gloss: gloss != first)
        for i, s in enumerate(senses) if i == 0 or not s["is_old"]
    ]
    return sorted(meanings, key=lambda m: m[0] != first)


def parse_jmdict(
    target_kanji: set[str],
    manabi: dict,
    jiten: dict,
    *,
    jmdict_path: Path | None = None,
    left_out: set[str] | None = None,
):
    """
    Parse JMdict_e.gz and extract clean modern candidate vocabulary words whose kanji
    are 100% contained in `target_kanji`.
    """
    BAD_KE_INF = {"rK", "sK", "iK", "oK", "ateji"}
    BAD_MISC = {"arch", "obs", "obsc", "vulg", "derog", "rare", "dated", "hist"}
    ODD_KANA = {
        "out-dated or obsolete kana usage", "word containing irregular kana usage", "search-only kana form",
        "rarely used kana form",
    }
    # Map expr -> best aggregated candidate record
    vocab_map = {}
    # Map expr -> every entry for it, in JMdict order
    entries_by_expr = defaultdict(list)

    with gzip.open(jmdict_path or JMDICT_GZ_PATH, "rb") as gz:
        context = ET.iterparse(gz, events=("end",))
        for event, elem in context:
            if elem.tag != "entry":
                continue

            # Extract kanji elements
            k_eles = []
            for ke in elem.findall("k_ele"):
                keb = ke.findtext("keb")
                if not keb:
                    continue
                ke_infs = {x.text for x in ke.findall("ke_inf") if x.text}
                ke_pris = [x.text for x in ke.findall("ke_pri") if x.text]
                k_eles.append((keb, ke_infs, ke_pris))

            if not k_eles:
                elem.clear()
                continue

            # Extract reading elements
            r_eles = []
            for re_el in elem.findall("r_ele"):
                reb = re_el.findtext("reb")
                if not reb:
                    continue
                if re_el.find("re_nokanji") is not None:
                    continue
                re_infs = {x.text for x in re_el.findall("re_inf") if x.text}
                # Odd kana forms aren't readings to accept: ﾀﾋぬ for 死ぬ, すご〜い for 凄い
                if re_infs & ODD_KANA:
                    continue
                re_restrs = {x.text for x in re_el.findall("re_restr") if x.text}
                re_pris = [x.text for x in re_el.findall("re_pri") if x.text]
                r_eles.append((reb, re_restrs, re_pris))

            if not r_eles:
                elem.clear()
                continue

            # Extract senses
            senses = elem.findall("sense")
            first_sense_misc = set()
            is_uk_primary = False
            meanings = []
            pos_tags = []
            for s_idx, s in enumerate(senses):
                s_misc = {x.text for x in s.findall("misc") if x.text}
                if s_idx == 0:
                    first_sense_misc = s_misc
                    if "uk" in s_misc:
                        is_uk_primary = True
                    pos_tags = [x.text for x in s.findall("pos") if x.text]
                glosses = [g.text.strip() for g in s.findall("gloss") if g.text and g.text.strip()]
                if glosses:
                    meanings.append(
                        {
                            "meaning": glosses[:3],
                            "spellings": {x.text for x in s.findall("stagk")},
                            "readings": {kata_to_hira(x.text) for x in s.findall("stagr")},
                            "is_old": bool(s_misc & {"archaic", "obsolete term", "obscure term"}),
                        }
                    )

            if not meanings:
                elem.clear()
                continue

            is_bad_misc = bool(first_sense_misc & BAD_MISC)
            is_bad_all = bool(first_sense_misc & {"arch", "obs", "vulg", "derog"})

            # Evaluate each kanji form
            for k_idx, (keb, ke_infs, ke_pris) in enumerate(k_eles):
                ks = extract_word_kanji(keb)
                if not ks:
                    continue
                # Strict check: all kanji must be in our target set
                if not all(k in target_kanji for k in ks):
                    continue
                # Company names aren't words to learn (実業之日本社)
                if "company name" in first_sense_misc:
                    continue
                # Skip very long expressions (> 6 chars), non-standard punctuation, and numbers in digits (３人 is 三人)
                if len(keb) > 6 or any(c in keb for c in "・、。！？（）()[]「」〜～…０１２３４５６７８９"):
                    continue
                # Gather valid readings for this keb
                valid_rdgs = []
                for reb, re_restrs, re_pris in r_eles:
                    if re_restrs and keb not in re_restrs:
                        continue
                    hira = kata_to_hira(reb)
                    if hira not in valid_rdgs:
                        valid_rdgs.append(hira)
                if not valid_rdgs:
                    continue

                # The most common reading of this spelling is primary
                orig_idx = {r: idx for idx, r in enumerate(valid_rdgs)}
                valid_rdgs.sort(
                    key=lambda r: (
                        jiten.get((keb, r), 9999999),
                        orig_idx[r],
                    )
                )
                primary_rdg = valid_rdgs[0]

                # Jiten ranks each reading of a spelling, so a rare reading isn't taken for a common one
                j_rank = jiten.get((keb, primary_rdg))

                # Check kanji-form quality: a rare form needs a decent rank of its own
                is_rare_form = bool(ke_infs & BAD_KE_INF) or (k_idx >= 2 and keb not in manabi)
                if is_rare_form and keb not in manabi and (j_rank or 999999) > 30000:
                    continue

                # Detect heavily kana-preferred words (skip unless in Manabi or rare fallback)
                kana_dominant = False
                if is_uk_primary and keb not in manabi:
                    if j_rank is None or j_rank > 12000:
                        kana_dominant = True

                in_manabi = keb in manabi
                eff_freq = j_rank or UNRANKED
                # Quality tier: 0=Manabi, 1=High-freq modern, 2=Standard JMdict, 3=Fallback
                if in_manabi:
                    tier = 0
                elif not is_bad_misc and not kana_dominant and eff_freq <= 25000:
                    tier = 1
                elif not is_bad_all and not kana_dominant:
                    tier = 2
                else:
                    tier = 3

                # The XML parser turns codes like &sK; into their full text, so match that. The
                # codes in BAD_KE_INF, BAD_MISC and the checks for "uk" and "ok" never match, but
                # making them match would change which words are chosen. Ateji spellings are normal.
                is_irregular = bool(ke_infs - {"ateji (phonetic) reading"})
                entries_by_expr[keb].append(
                    {
                        "primary_reading": primary_rdg,
                        "readings": valid_rdgs,
                        "is_irregular": is_irregular,
                        "tier": tier,
                        "eff_freq": eff_freq,
                        "meanings": meanings,
                        "pos": pos_tags[:2],
                        "is_marked_common": not {"news1", "ichi1", "spec1"}.isdisjoint(ke_pris),
                    }
                )

                rec = vocab_map.get(keb)
                if rec is None:
                    vocab_map[keb] = {
                        "expr": keb,
                        "primary_reading": primary_rdg,
                        "readings": list(valid_rdgs),
                        "kanji": ks,
                        "jiten_rank": j_rank,
                        "eff_freq": eff_freq,
                        "tier": tier,
                        "in_manabi": in_manabi,
                        "manabi_rank": manabi[keb]["rank"] if in_manabi else None,
                        "is_uk": is_uk_primary or kana_dominant,
                        "is_bad_misc": is_bad_misc,
                        "pos": pos_tags[:2],
                    }
                else:
                    # Merge readings from homograph JMdict entries so typing ANY valid reading passes!
                    for r in valid_rdgs:
                        if r not in rec["readings"]:
                            rec["readings"].append(r)
                    # Keep the more frequent / cleaner entry's primary reading, and one Jiten ranks over one it doesn't
                    if (j_rank is None, tier, eff_freq) < (rec["jiten_rank"] is None, rec["tier"], rec["eff_freq"]):
                        rec["primary_reading"] = primary_rdg
                        rec["jiten_rank"] = j_rank
                        rec["eff_freq"] = eff_freq
                        rec["tier"] = tier
                        rec["is_uk"] = is_uk_primary or kana_dominant
                        rec["is_bad_misc"] = is_bad_misc

            elem.clear()

    # Entries can share a spelling: 虹 (にじ) is also a search-only form of 二次 ("second").
    # Take the meaning from an entry with the word's reading, then one where the spelling is
    # regular, if there is one.
    for expr, entries in entries_by_expr.items():
        rec = vocab_map[expr]
        reading = manabi[expr]["primary_reading"] if expr in manabi else rec["primary_reading"]
        best = min(
            entries,
            key=lambda e: (reading not in e["readings"], e["is_irregular"], e["tier"], e["eff_freq"]),
        )
        # A short definition from the first two meanings, and a longer one from the first five
        meanings = get_meanings(
            best["meanings"], expr, reading if reading in best["readings"] else best["primary_reading"]
        )
        rec["main_def"] = "; ".join(", ".join(m) for m in meanings[:2])
        rec["glossary"] = "<br>".join(f"{i}. " + "; ".join(m) for i, m in enumerate(meanings[:5], 1))
        rec["pos"] = best["pos"]
        rec["is_marked_common"] = any(e["is_marked_common"] for e in entries if reading in e["readings"])
        # It accepts the readings of the entries where its spelling is regular, its own reading first.
        # 上る isn't あがる, nor 鈍い おそい, though 上る is in 上がる's entry and 鈍い in 遅い's.
        regular = [r for e in entries if not e["is_irregular"] for r in e["readings"]]
        rec["readings"] = list(dict.fromkeys([rec["primary_reading"], *(regular or rec["readings"])]))

    # Overlay Manabi's clean meanings & readings where present
    for expr, m in manabi.items():
        ks = extract_word_kanji(expr)
        if not ks or not all(k in target_kanji for k in ks):
            continue
        if expr in vocab_map:
            rec = vocab_map[expr]
            rec["in_manabi"] = True
            rec["manabi_rank"] = m["rank"]
            rec["tier"] = 0
            # Prefer Manabi's clean learner meaning, keep JMdict in glossary
            if m["meaning"]:
                rec["main_def"] = m["meaning"]
            # Ensure all Manabi readings are accepted, keeping Manabi primary first
            merged_r = list(m["readings"])
            for r in rec["readings"]:
                if r not in merged_r:
                    merged_r.append(r)
            rec["readings"] = merged_r
            rec["primary_reading"] = merged_r[0]
            rec["jiten_rank"] = jiten.get((expr, kata_to_hira(merged_r[0])))
            if m["furigana"]:
                rec["manabi_furigana"] = m["furigana"]
            if m["notes"]:
                rec["manabi_notes"] = m["notes"]
        else:
            j_rank = jiten.get((expr, kata_to_hira(m["primary_reading"])))
            vocab_map[expr] = {
                "expr": expr,
                "primary_reading": m["primary_reading"],
                "readings": list(m["readings"]),
                "main_def": m["meaning"],
                "glossary": m["meaning"],
                "kanji": ks,
                "jiten_rank": j_rank,
                "eff_freq": j_rank or m["rank"] * 5,
                "tier": 0,
                "in_manabi": True,
                "manabi_rank": m["rank"],
                "is_uk": False,
                "is_bad_misc": False,
                "pos": [],
                "manabi_furigana": m["furigana"],
                "manabi_notes": m["notes"],
            }

    # A verb's potential form isn't a word of its own: 言える is 言う. 切れる is, as it doesn't only mean “can cut”.
    for expr in [
        e for e, rec in vocab_map.items()
        if not rec["in_manabi"] and (e in (LEFT_OUT if left_out is None else left_out) or is_potential_form(e, rec, vocab_map))
    ]:
        del vocab_map[expr]

    return vocab_map

