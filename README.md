# Kukkiri (くっきり)

> *くっきり — "standing out in sharp visual relief."*

A **WaniKani-style, frequency-first Japanese Kanji + Vocabulary Anki deck** built for [`kiku_typed`](https://github.com/youyoumu/kiku) and engineered around the anti-kanji-blindness principles from [Kani](https://github.com/bee-san/kanji_anki), paired with the optional **Kukkiri Gate** Anki Desktop add-on.

## What's Inside

- **4 Onboarding Intro Cards (`kukkiri_intro`)** at the very front of the deck introducing the structure, how to grade, anti-kanji-blindness tools, and the **6 Vision Realms** from Level 01 to Level 60.
- **6 Vision Realms + 5 Rank-Up Checkpoints + Level 60 Graduation Finale**:
  - Every 10 levels upgrades your "kanji vision resolution" using authentic `〜り` adverbs matching **くっきり**:
    1. **L01–10 · ぼんやり (`240p`)** — 372 kanji · 1,316 words *(slice-of-life awakening)*
    2. **L11–20 · うっすら (`480p`)** — 743 kanji · 2,496 words *(reading episode titles without pausing)*
    3. **L21–30 · すっきり (`720p HD`)** — 1,114 kanji · 3,612 words *(mainstream anime, JRPGs & VNs)*
    4. **L31–40 · はっきり (`1080p FHD`)** — 1,485 kanji · 4,725 words *(light novels + spicy non-Jōyō immersion kanji)*
    5. **L41–50 · くっきり (`4K HDR`)** — 1,856 kanji · 5,836 words *(Twin-Slayer mode — `待/持/時` can't touch you)*
    6. **L51–60 · ばっちり (`★ 8K RAW`)** — 2,227 kanji · 6,943 words *(100% Jōyō + Imperial Seal `璽`, Edicts `詔`, Royal "We" `朕`)*
  - Clearing Levels 10, 20, 30, 40, and 50 pops a festive **Rank-Up Card**, and conquering Level 60 unlocks an interactive **Graduation Certificate (卒業証書)** at the end of the deck with sakura/gold confetti and an **👑 Issue Imperial Edict (詔)** button!
  - Kanji cards dynamically style their level pill by Vision Realm (with a golden shimmer crown `★ L60 · ばっちり MAX ★` on Level 60), and **Kukkiri Gate** tracks your Vision Rank + celebrates your Level 60 completion.
- **2,227 Kanji** across **60 WaniKani-style Levels**:
  - All **2,136 Jōyō kanji** (using modern standard `叱` instead of non-BMP `𠮟`)
  - Plus **91 high-frequency immersion non-Jōyō kanji** from Jiten top 1,800 & Manabi (e.g. `嘘`, `嬉`, `噂`, `叩`, `揃`, `繋`, `覗`, `濡`, `喋`, `騙`)
- **~6,940 Kanji-Locked Modern Vocabulary Words**:
  - Layered from **Manabi v1.9.1** (~2,280 core words included), **JMdict**, and **JPDB v2.2** immersion frequency
  - **Zero unlearned kanji leaks**: every vocab card is unlocked *strictly after* all of its constituent kanji have been introduced
  - **2–4 anchor words per kanji** covering major real-world readings
- **Typed Answers Matching `kiku_typed`**:
  - Vocab cards reuse your **exact `kiku_typed` notetype** (merges cleanly on import with zero `kiku_typed+` duplicates)
  - Kanji cards use a matching **`kukkiri_kanji`** sibling notetype (same Valentine/pink aesthetic, fonts, dark mode, and live `__tmwKana` romaji-to-hiragana typer):
    - **Card 1 — `Kanji Meaning`**: typed English with WaniKani-style typo forgiveness + synonym pills
    - **Card 2 — `Kanji Reading`**: typed romaji/kana accepting all major real-world readings with `ON`/`KUN` corpus `%` badges
    - **Card 3 — `Twin Picker` (opt-in)**: gated on `EnableTwinPicker` so it never bloats your queue out of the box, and auto-activates for trouble kanji via **Kukkiri Gate**

## Anti-Kanji-Blindness Design (Inspired by Kani)

1. **Component Prerequisite Ordering**: Common building blocks (`目`→`見`, `口`→`言`, `心`+`田`→`思`, `門`+`日`→`間`, `寺`→`時`/`持`/`待`/`特`, `青`→`情`/`静`/`精`/`晴`/`清`) come first without dragging rare filler kanji into Level 1.
2. **Visual-Twin Anti-Interference Spacing**: **99.6%** of visual twin pairs are spaced **≥ 25 kanji apart** (median separation: 500+ kanji) so lookalikes (`時`/`持`/`待`/`特`, `未`/`末`, `清`/`晴`/`精`/`情`/`静`) never collide in the same wave.
3. **⚡ Lookalike-Trap Grading**: Checked *before* typo forgiveness! If you see `待` and type `have` or `も` (belonging to `持`), the back immediately flashes a **⚡ Lookalike Trap** alert showing the exact radical difference (`待 = 彳 step + 寺 temple` vs `持 = 扌 hand + 寺 temple`).
4. **Component Diff Grid & Inline "⚡ Drill Twins"**: Every kanji card with lookalikes shows side-by-side twin comparisons highlighting shared vs. differentiating radicals (plus curated visual-diff notes for atomic pairs like `末`/`未`, `土`/`士`, `牛`/`午`, `人`/`入`) and a 1-click inline mini-quiz right on the back.
5. **Adaptive `Twin Picker` Remediation**: With **Kukkiri Gate** enabled (or manually setting `EnableTwinPicker = 1`), kanji that lapse twice automatically spawn a dedicated multiple-choice `Twin Picker` SRS card right at the front of your queue.

## Quick Start

### 1. Import the Deck
Download `Kukkiri.apkg` from [GitHub Releases](../../releases) (or `dist/Kukkiri.apkg`) and double-click to import into Anki.

**Recommended Deck Options for `Kukkiri`:**
- **New card gather order**: `Ascending position` (preserves Intro → 4 Kanji → unlocked Vocab mini-waves)
- **Bury new siblings**: `ON` (separates `Kanji Meaning` and `Kanji Reading` across consecutive days)
- **Bury review siblings**: `ON`
- **FSRS**: `ON`

### 2. Optional Add-on: Kukkiri Gate (`kukkiri_gate.ankiaddon`)
Without any add-on, **Kukkiri** works 100% standalone on Desktop and AnkiDroid via its mini-wave order.

For **true WaniKani Guru-gating** on Anki Desktop (keeping new vocab suspended until all constituent kanji reach `ivl >= 5 days`, plus automatic `Twin Picker` spawning after 2 lapses):
1. Download `kukkiri_gate.ankiaddon` from [GitHub Releases](../../releases) (or `dist/kukkiri_gate.ankiaddon`) and double-click to install in Anki.
2. Restart Anki, then control it via **Tools → Kukkiri Gate** or **Tools → Add-ons → Config**.
3. Safely reversible: **Tools → Kukkiri Gate → Toggle Vocab Auto-Lock** releases all add-on-locked (`kukkiri::locked`) cards without touching manual suspends or intro cards.

## Adding i+1 Anime Sentences, Audio & GIFs Later

Because **true `i+1` sentences** depend on which words and kanji you've already learned before each card, Kukkiri ships with **`tools/apply_i1_sentences.py`**:

- **Option 1 — Match best `i+1` sentence to existing order (`--no-reorder`)**: Keeps your exact card order (great if you already started studying!) and picks the candidate anime sentence for each word with the fewest unknown kanji/words at that card's exact position.
- **Option 2 — Constrained `i+1` sentence-aware reordering (default)**: Re-sequences vocab across unlocked waves to maximize strict `i+1` sentence coverage **without ever breaking** Kanji-before-Vocab locks or visual-twin spacing, then rebuilds `Kukkiri.apkg` with `Sentence`, `SentenceFurigana`, `SentenceAudio`, `ExpressionAudio`, `Picture`, and `SentenceTranslation` populated!

```bash
python3 tools/apply_i1_sentences.py \
  --curriculum build/curriculum.json \
  --sentences path/to/telly_candidates.jsonl \
  --out build/curriculum_i1.json

python3 build_apkg.py --curriculum build/curriculum_i1.json --out dist/Kukkiri.apkg
```

## Rebuilding from Source

```bash
# 1. Download JMdict, Manabi v1.9.1, and JPDB v2.2 word frequency
python3 fetch_datasets.py

# 2. Build anti-blindness curriculum
python3 build_curriculum.py

# 3. Run JS grader & lookalike-trap unit tests
python3 test_templates.py

# 4. Build dist/Kukkiri.apkg + dist/kukkiri_gate.ankiaddon and run full verification
python3 build_apkg.py
```

## Credits & Data Sources

- **KANJIDIC2 & JMdict**: Electronic Dictionary Research and Development Group (EDRDG), CC BY-SA 4.0
- **Manabi v1.9.1**: [fafner8/Manabi](https://github.com/fafner8/Manabi)
- **JPDB v2.2 Word Frequency**: [MarvNC/jpdb-freq-list](https://github.com/MarvNC/jpdb-freq-list)
- **Kiku Note Type & Compact Kanji DB**: [youyoumu/kiku](https://github.com/youyoumu/kiku)
- **Anti-Kanji-Blindness Design & Jiten Kanji Ranks**: [bee-san/kanji_anki (Kani)](https://github.com/bee-san/kanji_anki)
