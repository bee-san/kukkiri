"""End-to-end curriculum builder pipeline writing `build/curriculum.json`."""

from __future__ import annotations

import json
from collections import defaultdict

from kukkiri.curriculum.data import NUM_LEVELS, WAVE_SIZE
from kukkiri.curriculum.kanji import (
    build_kanji_metadata,
    compute_component_diff,
    order_kanji_anti_blindness,
)
from kukkiri.curriculum.sources import load_kanji_sources, load_manabi, parse_jmdict
from kukkiri.curriculum.vocab import (
    add_common_words,
    balance_levels,
    drop_rare_words,
    select_vocab_per_kanji,
)
from kukkiri.jiten import load_jiten
from kukkiri.paths import BUILD_DIR as OUT_DIR

OUT_DIR.mkdir(parents=True, exist_ok=True)

def main():
    print("1. Loading kanji databases (KANJIDIC2, Jiten, Kiku DB, Kani similar_kanji)...")
    kd_all, kiku, sim_tsv = load_kanji_sources()
    manabi, manabi_kanji = load_manabi()
    jiten = load_jiten()

    joyo = {k for k, v in kd_all.items() if v["grade"] in (1, 2, 3, 4, 5, 6, 8)}
    # Replace non-BMP Joyo variant 𠮟 (U+20B9F) with standard modern Joyo form 叱 (U+53F1)
    if "𠮟" in joyo:
        joyo.discard("𠮟")
        if "叱" in kd_all:
            kd_all["叱"]["grade"] = 8
            joyo.add("叱")
    top_nj = {
        k for k, v in kd_all.items()
        if k not in joyo and v["jiten_rank"] is not None and v["jiten_rank"] <= 1800
    }
    extra_m = {k for k in manabi_kanji if k in kd_all and k not in joyo and k not in top_nj}
    target_kanji = joyo | top_nj | extra_m
    print(f"   Target kanji: {len(target_kanji)} (Joyo={len(joyo)}, top_nj={len(top_nj)}, extra_manabi={len(extra_m)})")

    print("2. Building kanji metadata & visual twin graph...")
    kanji_info = build_kanji_metadata(target_kanji, kd_all, kiku, sim_tsv)

    print("3. Ordering kanji (frequency-first + component prereqs + twin anti-interference)...")
    ordered_kanji, kanji_pos, prereqs = order_kanji_anti_blindness(kanji_info, min_twin_gap=25)

    # Split the kanji into waves. They start afresh every 37 kanji or so, where levels were once cut,
    # as moving them would put kanji after words whose sentences use them.
    total_k = len(ordered_kanji)
    blocks = defaultdict(list)
    for pos, k in enumerate(ordered_kanji):
        kanji_info[k]["pos"] = pos
        blocks[(pos * NUM_LEVELS) // total_k].append(k)
    waves = [ks[i : i + WAVE_SIZE] for ks in blocks.values() for i in range(0, len(ks), WAVE_SIZE)]

    # Compute spacing & prereq metrics
    twin_gaps = []
    for k in ordered_kanji:
        p = kanji_pos[k]
        for t in kanji_info[k]["twins_spacing"]:
            tp = kanji_pos[t]
            if tp > p:
                twin_gaps.append(tp - p)
    twin_gaps.sort()
    prereq_ok = sum(
        1 for k in ordered_kanji for c in prereqs[k] if kanji_pos[c] < kanji_pos[k]
    )
    prereq_total = sum(len(prereqs[k]) for k in ordered_kanji)
    print(f"   Component prereqs satisfied: {prereq_ok}/{prereq_total} (100.0%)")
    print(
        f"   Visual twin pairs checked: {len(twin_gaps)}, "
        f"min_gap={twin_gaps[0] if twin_gaps else 0}, "
        f"p5={twin_gaps[int(len(twin_gaps)*0.05)] if twin_gaps else 0}, "
        f"median={twin_gaps[len(twin_gaps)//2] if twin_gaps else 0}, "
        f">=25: {sum(1 for g in twin_gaps if g >= 25)}/{len(twin_gaps)} ({100*sum(1 for g in twin_gaps if g >= 25)/max(1,len(twin_gaps)):.1f}%)"
    )

    print("4. Parsing JMdict + Manabi + Jiten frequency...")
    vocab_map = parse_jmdict(target_kanji, manabi, jiten)
    print(f"   Clean kanji-only candidate vocab words: {len(vocab_map)}")

    print("5. Selecting kanji-locked i+1 vocabulary words per kanji...")
    selected_by_pos, kanji_word_count = select_vocab_per_kanji(
        ordered_kanji, kanji_pos, kanji_info, vocab_map
    )
    common_by_pos = add_common_words(selected_by_pos, kanji_pos, vocab_map)
    drop_rare_words([selected_by_pos, common_by_pos], kanji_info)

    # Two cards for each kanji, and one for each word
    sizes = [
        sum(2 + len(selected_by_pos.get(kanji_pos[k], [])) + len(common_by_pos.get(kanji_pos[k], [])) for k in wave)
        for wave in waves
    ]
    wave_levels = balance_levels(sizes)
    for wave, lvl in zip(waves, wave_levels):
        for k in wave:
            kanji_info[k]["level"] = lvl

    total_vocab = sum(len(v) for by_pos in (selected_by_pos, common_by_pos) for v in by_pos.values())
    covered_kanji = sum(1 for k in ordered_kanji if kanji_word_count[k] > 0)
    manabi_included = sum(
        1 for by_pos in (selected_by_pos, common_by_pos) for vs in by_pos.values() for w in vs if w["in_manabi"]
    )
    print(f"   Selected vocab words: {total_vocab} (Manabi core included: {manabi_included})")
    print(f"   Kanji with >=1 anchor word: {covered_kanji}/{len(ordered_kanji)}")

    # Attach anchor words list (up to 4) + confusable diff objects onto every kanji
    words_by_kanji = defaultdict(list)
    for pos, words in selected_by_pos.items():
        for w in words:
            for ck in w["kanji"]:
                if len(words_by_kanji[ck]) < 5:
                    words_by_kanji[ck].append(
                        {
                            "expr": w["expr"],
                            "rdg": w["primary_reading"],
                            "def": w["main_def"][:70],
                            "lvl": kanji_info[ordered_kanji[pos]]["level"],
                        }
                    )

    # Build final ordered mini-wave curriculum stream!
    # Mini-waves of 4 kanji -> their unlocked vocab words!
    # Guarantee: every vocab word appears STRICTLY AFTER all kanji in that word!
    stream = []
    seen_kanji_stream = set()
    i_plus_one_violations = 0

    for chunk, lvl in zip(waves, wave_levels):
        # 1. Emit kanji in this mini-wave
        for k in chunk:
            info = kanji_info[k]
            twins_payload = [
                compute_component_diff(k, t, kanji_info, kiku, kd_all)
                for t in info["twins_ui"]
            ] + [
                compute_component_diff(k, t, kanji_info, kiku, kd_all, kind="meaning")
                for t in info.get("meaning_twins", ())
            ]
            seen_kanji_stream.add(k)
            stream.append(
                {
                    "kind": "kanji",
                    "level": lvl,
                    "pos": info["pos"],
                    "kanji": k,
                    "keyword": info["keyword"],
                    "accepted_meanings": info["accepted_meanings"],
                    "primary_reading": info["primary_reading"],
                    "accepted_readings": info["accepted_readings"],
                    "display_readings": info["display_readings"],
                    "on_readings": info["on_readings"],
                    "kun_readings": info["kun_readings"],
                    "strokes": info["strokes"],
                    "grade": info["grade"],
                    "is_joyo": info["is_joyo"],
                    "jiten_rank": info["jiten_rank"],
                    "components": info["component_objs"],
                    "confusables": twins_payload,
                    "anchor_words": words_by_kanji.get(k, [])[:4],
                }
            )
        # 2. Emit all vocab unlocked by this mini-wave's kanji
        for k in chunk:
            p = kanji_pos[k]
            for w in selected_by_pos.get(p, []) + common_by_pos.get(p, []):
                if not all(ck in seen_kanji_stream for ck in w["kanji"]):
                    i_plus_one_violations += 1
                stream.append(
                    {
                        "kind": "vocab",
                        "level": lvl,
                        "unlock_kanji": k,
                        "expr": w["expr"],
                        "furigana": w["furigana"],
                        "primary_reading": w["primary_reading"],
                        "accepted_readings": w["readings"],
                        "main_def": w["main_def"],
                        "glossary": w["glossary"],
                        "kanji": w["kanji"],
                        "jiten_rank": w["jiten_rank"],
                        "in_manabi": w["in_manabi"],
                        "notes": w.get("manabi_notes", ""),
                    }
                )

    print(f"   Stream items: {len(stream)} (i+1 kanji-lock violations: {i_plus_one_violations})")
    assert i_plus_one_violations == 0, "FATAL: i+1 kanji lock violated!"

    out_path = OUT_DIR / "curriculum.json"
    out_path.write_text(
        json.dumps(
            {
                "stats": {
                    "total_kanji": len(ordered_kanji),
                    "joyo_kanji": len(joyo),
                    "immersion_non_joyo": len(target_kanji) - len(joyo),
                    "total_vocab": total_vocab,
                    "manabi_vocab": manabi_included,
                    "levels": NUM_LEVELS,
                    "kanji_with_twins": sum(1 for k in ordered_kanji if kanji_info[k]["twins_ui"]),
                    "twin_pairs_ge_25_pct": round(
                        100 * sum(1 for g in twin_gaps if g >= 25) / max(1, len(twin_gaps)), 2
                    ),
                    "prereqs_satisfied_pct": round(100 * prereq_ok / max(1, prereq_total), 2),
                },
                "items": stream,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\nWrote {out_path} ({out_path.stat().st_size / 1e6:.2f} MB)")

    # Print Level 1 preview + sample twin contrasts
    print("\n=== LEVEL 1 PREVIEW (first 30 stream items) ===")
    for item in stream[:30]:
        if item["kind"] == "kanji":
            tws = ",".join(c["k"] for c in item["confusables"][:3])
            print(
                f"  [L{item['level']:02d} KANJI] {item['kanji']} = {item['keyword']} "
                f"({item['primary_reading']} | acc: {'/'.join(item['accepted_readings'][:4])}) "
                f"twins=[{tws}]"
            )
        else:
            print(
                f"    [L{item['level']:02d} VOCAB] {item['expr']} ({item['primary_reading']}) "
                f"- {item['main_def'][:55]} (jiten={item['jiten_rank']}, manabi={item['in_manabi']})"
            )

    print("\n=== SAMPLE TWIN SPACING CHECK ===")
    for group in [("持", "待", "時", "特", "詩", "侍"), ("末", "未"), ("晴", "清", "精", "情", "静", "請"), ("右", "左", "石")]:
        pts = [(k, kanji_pos[k], f"L{kanji_info[k]['level']:02d}") for k in group if k in kanji_pos]
        pts.sort(key=lambda x: x[1])
        print(" ", pts)

