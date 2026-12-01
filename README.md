<div align="center">

<p>
  <img src="docs/images/hero-banner.jpg" alt="Kukkiri (くっきり) — Standing out in sharp visual relief" width="100%">
</p>

<p>
  <a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/bee-san/kukkiri?color=d82b73&label=release&style=flat-square" alt="Latest Release"></a>
  <img src="https://img.shields.io/badge/kanji-2%2C227%20(All%20J%C5%8Dy%C5%8D%20%2B%2091)-e94b89?style=flat-square" alt="2,227 Kanji">
  <img src="https://img.shields.io/badge/vocab-6%2C943%20(i%2B1%20locked)-1f8a78?style=flat-square" alt="6,943 Vocab">
  <img src="https://img.shields.io/badge/levels-60%20(L01%20%E2%86%92%20L60)-6d4ec4?style=flat-square" alt="60 Levels">
  <img src="https://img.shields.io/badge/twin%20spacing-99.5%25%2B%20%E2%89%A5%2025%20kanji-e09f1f?style=flat-square" alt="Visual Twin Spacing">
  <img src="https://img.shields.io/badge/notetype-kiku__typed%20compatible-4a2335?style=flat-square" alt="kiku_typed compatible">
</p>

<p>
  <a href="#quick-start">Quick Start</a> ·
  <a href="#how-it-works">How It Works &amp; Screenshots</a> ·
  <a href="#curing-kanji-blindness">Anti-Kanji-Blindness</a> ·
  <a href="#vision-realms">Levels &amp; Anime Coverage (L01→L60)</a> ·
  <a href="#kukkiri-gate">Kukkiri Gate Add-on</a> ·
  <a href="#the-science">The Science</a> ·
  <a href="#i1-sentences">i+1 Sentences</a> ·
  <a href="#build-from-source">Build from Source</a>
</p>

</div>

---

## Why Kukkiri?

Most Japanese learners hit the same three walls:

1. **Kanji blindness:** Characters sharing components — `待` / `持` / `時` / `特`, `清` / `晴` / `精` / `情` / `静`, `未` / `末`, `牛` / `午` — blur into indistinguishable smudges when studied via passive recognition or crammed into the same study session.
2. **Slow payoff from school-grade order:** Traditional curricula spend months on low-frequency school characters while ignoring everyday anime, manga, and visual novel kanji like `嘘`, `嬉`, `噂`, `覗`, `繋`, `喋`, and `騙` simply because they aren't on the government Jōyō list.
3. **Isolated kanji vs. unreadable vocab:** Pure kanji decks teach abstract keywords detached from real words, while pure vocab decks throw unknown kanji at you before you know what their parts mean.

<p align="center">
  <img src="docs/images/visual-kanji-blindness.png" alt="From Blurry Holistic Smudges to Razor-Sharp Radical Contrast" width="96%">
</p>

**Kukkiri (くっきり — *"standing out in sharp visual relief"*)** solves all three inside Anki (Desktop + AnkiDroid):

- **All 2,136 Jōyō kanji** (using modern standard `叱` instead of non-BMP `𠮟`) **+ 91 high-frequency immersion kanji** = **2,227 kanji** across **60 WaniKani-style levels**, ordered by real-world immersion frequency (Jiten + JPDB + Manabi).
- **6,943 modern vocabulary words** strictly **kanji-locked**: you *never* encounter a vocabulary card containing a kanji you haven't already studied (**0** leaks across all 6,943 words).
- **100% typed active recall** matching your exact [`kiku_typed`](https://github.com/youyoumu/kiku) notetype (merges cleanly on import with **zero** `kiku_typed+` duplicate notetypes).
- **Five layers of anti-kanji-blindness engineering** inspired by [Kani](https://github.com/bee-san/kanji_anki): component prerequisites, lookalike spacing, Lookalike-Trap grading, Component Diff + inline **⚡ Drill Twins**, and lapse-triggered **Twin Picker** SRS.
- **Built-in onboarding, goal planner & per-level checkpoints:** **4 intro cards** (including an interactive **Target Completion Date → New Cards/Day calculator**), **6 Japanese clarity stages (`ぼんやり → ばっちり`)**, **60 per-level completion cards (`L01–L60`)** that track how long each level took you and show real anime/manga/VN coverage as you climb.

---

<a id="quick-start"></a>
## ⚡ Quick Start

### 1. Recommended Anki Build: [`JSchoreels/anki`](https://github.com/JSchoreels/anki) + RWKV

Kukkiri works on standard Anki (Desktop + AnkiDroid), **and for the sharpest scheduling we recommend downloading [`JSchoreels/anki`](https://github.com/JSchoreels/anki)** (an Anki Desktop fork featuring the **RWKV** neural spaced-repetition scheduler alongside FSRS-7).

Download **[`Kukkiri.apkg`](../../releases/latest)** from [GitHub Releases](../../releases/latest) (or [`dist/Kukkiri.apkg`](dist/Kukkiri.apkg)) and double-click to import into Anki.

> [!TIP]
> **Recommended Deck Options for `Kukkiri` (with [`JSchoreels/anki`](https://github.com/JSchoreels/anki) + RWKV)**
>
> | Setting | Recommended Value | Why |
> | :--- | :--- | :--- |
> | **Scheduler → Review scheduler** | **`RWKV-Instant`** *(or `RWKV-Curve`)* | Pretrained neural sequence model that adapts its hidden state directly to your review history, answer timing, and sibling cards — no manual parameter optimization needed |
> | **Fallback : Due-Date Calculator** *(when using `RWKV-Instant`)* | **`Curve`** *(or `FSRS`)* | Writes day-based intervals/due dates used by AnkiDroid/mobile sync, statistics, **and Kukkiri Gate's `ivl ≥ 5d` Guru unlocks** |
> | **RWKV Model Size** | **`Small`** *(default)* or **`Tiny`** | `Small` gives top accuracy; `Tiny` replays ~40% faster within ~0.6% of Small's accuracy |
> | **New card gather order** | **`Ascending position`** | Preserves `Intro 1–4 → 4 Kanji → unlocked Vocab` mini-waves |
> | **Bury new & review siblings** | **`ON`** | Splits `Kanji Meaning` and `Kanji Reading` across consecutive days (RWKV respects sibling burying and uses sibling history as a feature) |
> | **New cards / day** | **Use Intro 1/4's Goal Calculator** *(typically `15–25`)* | Pick your target Level 60 finish date on Intro 1/4 to calculate the exact daily new-card pace needed (`11,397` total study cards) |
> | **New cards ignore minimum reviews** *(Daily Limits, if using `Minimum reviews per day`)* | **`ON`** | Prevents pulled-forward RWKV-Instant reviews from starving your daily new Kanji/Vocab waves |
> | **Study suspended cards under your new-card limit** *(`JSchoreels/anki`)* | **`OFF`** | **Important:** `Kukkiri Gate` locks unready vocab by suspending them (`kukkiri::locked`). Turning this ON would pull locked vocab ahead of their kanji! |
> | **Same-day reviews** *(optional)* | **Allow same-day `(re)learning` / Skip learning queues with FSRS/RWKV** | Lets RWKV/FSRS schedule sub-day relearning intervals automatically |
>
> *Using stock official Anki instead?* Turn **FSRS ON** and keep `Ascending position` + sibling burying `ON`.

> [!IMPORTANT]
> **Should I suspend cards in Kukkiri?**
> - **Intro & Level-Complete milestone cards:** **Yes — press Suspend (`@` / `Shift+2`)** (or Easy) once you've read them so they stay out of your daily review queue.
> - **Vocab words you already know effortlessly:** **Yes — suspend freely.** `Kukkiri Gate` only manages cards tagged `kukkiri::locked` and will **never** unsuspend a card you suspended manually.
> - **Kanji you already know well:** If using `Kukkiri Gate`, either let the kanji reach Guru (`ivl ≥ 5d`) before suspending it, or turn on `"count_mature_other_decks": true` in `Kukkiri Gate` config so vocab depending on that kanji still unlocks. Do **not** suspend unlearned kanji prematurely.
> - **`JSchoreels/anki` setting:** Keep **Study suspended cards under your new-card limit** set to **`OFF`** on the `Kukkiri` deck so manually suspended cards and `Kukkiri Gate`-locked vocab stay suspended.

The first 4 cards in the deck are onboarding slides — **Intro 1/4** lets you pick your target Level 60 finish date and immediately calculates how many new cards/day you need, then saves your goal so every per-level completion card tracks your pace!

### 2. Optional: Install `Kukkiri Gate` (Anki Desktop)

Kukkiri works **100% standalone** on Desktop and AnkiDroid out of the box via its mini-wave order.

If you want **true WaniKani Guru-gating** (keeping new vocab locked until all of its kanji reach a 5-day interval, plus automatic **Twin Picker** activation for kanji you keep lapsing):

1. Download **[`kukkiri_gate.ankiaddon`](../../releases/latest)** from [GitHub Releases](../../releases/latest) (or [`dist/kukkiri_gate.ankiaddon`](dist/kukkiri_gate.ankiaddon)).
2. Double-click to install in Anki Desktop and restart Anki.
3. Manage it anytime from **Tools → Kukkiri Gate** (and customize thresholds in **Tools → Add-ons → Kukkiri Gate → Config**).

---

<a id="how-it-works"></a>
## 🔄 How It Works

### The Mini-Wave Learning Loop

Every level introduces kanji in tight **mini-waves of 4 kanji** followed immediately by the real Japanese vocabulary words those kanji unlock (2–4 anchor words per kanji covering its most common real-world readings).

```mermaid
flowchart LR
    A["Intro 1–4<br/>Setup & Roadmap"] --> B["Mini-Wave: 4 Kanji<br/>Kanji Meaning (EN)<br/>Kanji Reading (かな)"]
    B --> C{"Kukkiri Gate<br/>Installed?"}
    C -- "No (Standalone)" --> D["Unlocked Vocab<br/>kiku_typed Reading<br/>(0 unknown kanji)"]
    C -- "Yes (Desktop Add-on)" --> E["Wait for Kanji Guru<br/>(ivl ≥ 5 days)"]
    E --> D
    B -. "Lapsed ≥ 2×<br/>(has visual twins)" .-> F["⚡ Auto-Spawn<br/>Twin Picker SRS"]
    F -. "Re-trains radical<br/>discrimination" .-> B
    D --> G["After Every Level (L01–L59)<br/>Congrats + Level Time + Coverage"]
    G --> H["Level 60 Complete<br/>Total Time & Reading List"]
```

### Real Card Screenshots (Light & Dark Mode)

Every screenshot below is rendered straight from `dist/Kukkiri.apkg` — zero mockups.

<table>
  <tr>
    <td align="center" width="50%">
      <strong>1. Typed Kanji Meaning Front (<code>待</code>)</strong><br>
      <sub>Stage pill · <code>⚠ twins</code> warning · live typed prompt</sub><br><br>
      <img src="docs/images/card-meaning-front.png" alt="Kanji Meaning Front — 待 with twins alert and typed input" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>2. Native <code>kiku_typed</code> Vocab Back (<code>時間</code>)</strong><br>
      <sub>Reuses your exact <code>kiku_typed</code> Valentine theme — zero duplicates</sub><br><br>
      <img src="docs/images/card-vocab-kiku.png" alt="Native kiku_typed Vocab Card Back — 時間" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>3. ⚡ Lookalike Trap Caught Red-Handed!</strong><br>
      <sub>Typed <code>have</code> on <code>待</code> → instantly catches <code>持</code> confusion + radical diff</sub><br><br>
      <img src="docs/images/card-lookalike-trap.png" alt="Lookalike Trap Alert on 待 vs 持 with Visual Twins and Anchor Words" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>4. Dark Mode Reading + Inline <code>⚡ Drill Twins</code> (<code>晴</code>)</strong><br>
      <sub>ON/KUN usage <code>%</code> pills + 1-click active twin quiz right on the back</sub><br><br>
      <img src="docs/images/card-drill-twins-dark.png" alt="Dark Mode Kanji Reading Back on 晴 with Inline Drill Twins Quiz Open" width="100%">
    </td>
  </tr>
</table>

### The 4 Card Types

| Card Type | Notetype | Prompt & Input | What It Tests |
| :--- | :--- | :--- | :--- |
| **Kanji Meaning** | `kukkiri_kanji` | Big serif kanji → type English meaning | Primary keyword + accepted synonyms + WaniKani-style Damerau-Levenshtein typo tolerance |
| **Kanji Reading** | `kukkiri_kanji` | Big serif kanji → type romaji or kana (live `__tmwKana` auto-conversion) | Any major real-world ON or KUN reading; card back displays corpus usage `%` badges |
| **Typed Vocab** | `kiku_typed` *(exact)* | Japanese word → type kana/romaji reading | Locks kanji readings into real modern vocabulary (Manabi v1.9.1 + JMdict + JPDB v2.2) |
| **Twin Picker** *(adaptive)* | `kukkiri_kanji` | Keyword + reading → pick the exact kanji from 4–6 lookalike twins | Opt-in via `EnableTwinPicker` (empty by default so it never bloats your queue; auto-enabled on ≥ 2 lapses by Kukkiri Gate) |

### Smart Grading Priority (Kanji Cards)

When you submit a typed answer on a `kukkiri_kanji` card, the JavaScript grader runs a strict priority pipeline:

1. **Exact Match** → Green `✓` (press **Good**).
2. **⚡ Lookalike Trap Check *(runs BEFORE typo tolerance!)*** → Checks whether your answer matches a visually similar twin's meaning or reading. If you see `待` and type `have` or `も` (belonging to `持`), Kukkiri refuses to forgive it, flashes an amber **⚡ Lookalike Trap** banner, floats `持` to the top of the Visual Twins section, and highlights the exact radical diff (`待 = 彳 step + 寺` vs `持 = 扌 hand + 寺`).
3. **Typo Forgiveness** → Damerau-Levenshtein edit distance tolerance (1 typo for ≥ 4 chars, 2 typos for ≥ 8 chars) for honest spelling slips.
4. **Wrong-Mode Notice** → Typed kana on a Meaning card (or English on a Reading card)? Shows a purple info banner instead of punishing you blindly.
5. **Miss** → Red `✗` with full component breakdown, real-world reading `%` pills, anchor words, and a 1-click **⚡ Drill Twins** micro-quiz.

> [!NOTE]
> **Zero Notetype Clutter on Import:** `Kukkiri.apkg` preserves the exact `kiku_typed` notetype ID (`1793694075827`) and all 24 fields (`Expression` … `AcceptedReadings`). Importing into an existing `kiku_typed` collection merges all 6,943 vocab cards directly into `kiku_typed` with zero `kiku_typed+` duplicates, adding only two clean Valentine-pink sibling notetypes: `kukkiri_kanji` and `kukkiri_intro`.

---

<a id="curing-kanji-blindness"></a>
## 🎯 Curing Kanji Blindness

Inspired directly by [Kani](https://github.com/bee-san/kanji_anki), Kukkiri treats kanji blindness as a **perceptual discrimination problem**, not a willpower problem, using five interlocking defenses:

| Layer | Mechanism | Deck Coverage / Metric |
| :--- | :--- | :--- |
| **1. Smart Component Prerequisites** | Building-block kanji (`目→見`, `口→言`, `心+田→思`, `門+日→間`, `寺→時/持/待/特`) are taught before their compounds, bounded by frequency so rare filler never clogs Level 1. | **100.0%** (2,251 / 2,251 smart component dependencies satisfied) |
| **2. Visual-Twin Spacing** | Lookalike pairs from Kani + WaniKani similarity sets (`時/持/待/特`, `未/末`, `清/晴/精/情/静`, `土/士`, `牛/午`) are pushed apart during initial scheduling so you solidify one before its twin arrives. | **99.57%** of core scheduled pairs (**99.50%** across all 4,028 card-back twin pairs) separated by **≥ 25 kanji**; median separation: **583 kanji** |
| **3. ⚡ Lookalike-Trap Grading** | Checks visual twin meanings and readings *before* fuzzy typo forgiveness, calling out the exact twin you confused the instant you flip the card. | Active on all **1,907 kanji** (85.6%) that have visual twins |
| **4. Component Diff + ⚡ Drill Twins** | Every card back decomposes radicals, contrasts twins side-by-side (isolating shared vs. differing components plus curated notes for atomic pairs like `未`/`末`), and offers a 1-click 2-round visual quiz right on the card back. | Built into every `kukkiri_kanji` template (Desktop & AnkiDroid) |
| **5. Adaptive `Twin Picker` SRS** | Kanji you keep lapsing automatically unlock a dedicated multiple-choice `Twin Picker` card that forces rapid visual discrimination among lookalikes without bloating cards you already know well. | Zero queue bloat by default; auto-spawns at `lapses ≥ 2` via Kukkiri Gate |

<p align="center">
  <img src="docs/images/chart-twin-spacing.png" alt="Visual-Twin Anti-Interference Separation Histogram across 4,028 distinct lookalike pairs" width="96%">
</p>

<p align="center">
  <strong>Adaptive <code>Twin Picker</code> SRS Card (auto-spawned only when a kanji lapses ≥ 2×):</strong><br><br>
  <img src="docs/images/card-twin-picker.png" alt="Adaptive Twin Picker SRS Card for 待 with radical confirmation" width="66%">
</p>

---

<a id="vision-realms"></a>
## 📈 Levels & What You Can Understand (`L01 → Level 60`)

Kukkiri's 60 levels are grouped into six clean Japanese clarity stages (`ぼんやり → うっすら → すっきり → はっきり → くっきり → ばっちり`) with **real-media progress checkpoints** showing what percentage of anime, manga, and visual novel kanji you can now recognize:

<p align="center">
  <img src="docs/images/chart-vision-realms.png" alt="Kukkiri Progression and Real Anime and Visual Novel Kanji Coverage across Levels 1 to 60" width="98%">
</p>

| Checkpoint | Stage | Cumulative | Estimated Kanji Coverage & What Opens Up |
| :---: | :--- | :---: | :--- |
| **After L01** | **ぼんやり** | 38 kanji · 138 words | **~20–25% of kanji occurrences** in everyday anime subtitles (*Naruto*, *K-On!*, *Spy × Family*) — core words like 人, 見る, 言う, 時間, 自分, 大切. |
| **After L05** | **ぼんやり** | 186 kanji · 677 words | **~45–50%** in slice-of-life (*Yotsuba&!*, *Chi's Sweet Home*, *K-On!*) and **~40%** in shōnen (*Naruto*, *Chainsaw Man*). |
| **After L10** | **ぼんやり** *(L01–10)* | 372 kanji · 1,316 words | **~65%** in slice-of-life (*Yotsuba&!*, *K-On!*, *Shirokuma Cafe*) and **~55–60%** in *Naruto* & *Spy × Family* — great time to start watching slice-of-life with JP subtitles. |
| **After L20** | **うっすら** *(L11–20)* | 743 kanji · 2,496 words | **~80–85%** in casual & school anime (*K-On!* S1: 860 unique kanji; *Chainsaw Man*: 951; *Bocchi the Rock!*: 1,094) and **~75–80%** in *Naruto* & *Spy × Family*. |
| **After L30** | **すっきり** *(L21–30)* | 1,114 kanji · 3,612 words | **~88–92%** across mainstream anime (*Naruto*, *Spy × Family*, *Toradora!*, *Attack on Titan*, *Clannad*) and **~75%** in visual novels — comfortable subtitle reading with light lookups. |
| **After L40** | **はっきり** *(L31–40)* | 1,485 kanji · 4,725 words | **~94–96%** in anime & **~85%** in VNs/light novels — passing the unique kanji totals of *Death Note* (1,387), *Frieren* (1,361), *Jujutsu Kaisen* (1,411), and *Re:Zero* S1 (1,467), plus common non-Jōyō kanji (`嘘・嬉・噂・覗・繋・喋`). |
| **After L50** | **くっきり** *(L41–50)* | 1,856 kanji · 5,836 words | **~97–98%** in anime, manga & JRPGs and **~92%+** in dense visual novels (*Clannad*, *Steins;Gate*, *Persona*). |
| **After L60** | **ばっちり** *(L51–60)* | **2,227 kanji · 6,943 words** | **100% of Jōyō kanji + ~98–99%+ anime coverage & ~95–98%+ VN/LN coverage** — ready for *Death Note*, *Frieren*, *Attack on Titan*, *Clannad* VN (2,222 unique kanji), *Steins;Gate* VN (2,116), *Bakemonogatari* (1,969), novels, and news. |

### Per-Level Completion Cards, Goal Pace & Level 60 Summary

- **Interactive Goal Date Calculator (Intro 1/4):** Pick a preset (`1 yr`, `1.5 yrs`, `2 yrs`, `3 yrs`) or any custom date and Kukkiri immediately tells you **"You will need to do X new cards / day"** (with kanji/vocab split and days-per-level) and saves your goal.
- **Per-Level Celebration Cards (`L01–L59`):** After **every single level**, a clean completion card congratulates you, displays **"It took you X to complete Level NN!"** (plus average pace, projected Level 60 finish date, and required daily pace for your saved goal), shows a visual progress bar, updated anime kanji coverage %, and highlight kanji from the level you just finished.
- **Clean Stage Pills:** Every kanji card subtly tints its level pill across the six stages (`L01 · ぼんやり` → `L41 · くっきり` → `L60 · ばっちり ★`).
- **Level 60 Completion Card (`卒業証書`):** Waits at the very end of the deck with your total journey time, final totals, crimson `くっきり済` seal, gentle sakura celebration button, and full list of anime, visual novels, and light novels you can now read comfortably.

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Intro 1/4: Goal Date → New Cards/Day Calculator</strong><br>
      <sub>Pick a target finish date + suspended-cards &amp; RWKV setup guide</sub><br><br>
      <img src="docs/images/card-intro-goal.png" alt="Intro 1/4 — Deck Options and Target Completion Date Calculator" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>After Every Level: Level 01 Complete Card</strong><br>
      <sub>Live elapsed level time · goal pace · progress bar · anime coverage</sub><br><br>
      <img src="docs/images/card-level01-complete.png" alt="Level 01 Complete card showing elapsed time, Naruto and K-On coverage, and highlight kanji" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Intro 4/4: Level 1 → Level 60 Media Coverage</strong><br>
      <sub>Real anime, manga &amp; VN milestones across all 6 stages</sub><br><br>
      <img src="docs/images/card-intro-realms.png" alt="Intro 4/4 — What You Will Understand Level 1 to Level 60" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>Level 60 Kanji Card (<code>璽</code> · Imperial Seal)</strong><br>
      <sub>Refined golden badge <code>L60 · ばっちり ★</code> in Dark Mode</sub><br><br>
      <img src="docs/images/card-level60-kanji.png" alt="Level 60 Kanji Card 璽 with golden stage badge" width="100%">
    </td>
  </tr>
</table>

<p align="center">
  <strong>Level 60 Completion Card (very last card in the deck):</strong><br><br>
  <img src="docs/images/card-level60-finale.png" alt="Level 60 Completion Card showing total journey time and anime, visual novel, and light novel coverage" width="76%">
</p>

---

<a id="kukkiri-gate"></a>
## 🔐 Kukkiri Gate Add-on

**Kukkiri Gate** (`addon/kukkiri_gate/`, packaged as `dist/kukkiri_gate.ankiaddon`) is an optional, lightweight Anki Desktop add-on that adds true WaniKani progression logic on top of Anki's scheduler — and because its unlocks are plain Anki card states/tags, **everything syncs seamlessly to AnkiDroid and AnkiMobile via AnkiWeb**.

### Standalone vs. With Kukkiri Gate

| Capability | Standalone Deck (No Add-on) | With `Kukkiri Gate` (Desktop + Sync) |
| :--- | :---: | :---: |
| Works on Anki Desktop, AnkiDroid & AnkiMobile | ✅ | ✅ *(Desktop gates, mobile syncs unlocks)* |
| Strict Kanji-before-Vocab ordering (`due` mini-waves) | ✅ | ✅ |
| Typed Meaning/Reading + Lookalike Traps + inline `⚡ Drill Twins` | ✅ | ✅ |
| True WaniKani Guru-gating (locks New vocab until kanji `ivl ≥ 5d`) | — | ✅ |
| Auto-spawns `Twin Picker` SRS cards after `≥ 2` lapses | Manual (`EnableTwinPicker = 1`) | ✅ Automatic |
| Live stage tooltips, synced `revlog` Level Pace & ETA dialog, and Level 60 popup | — | ✅ |
| Optional credit for mature kanji already known in other decks | — | ✅ (`count_mature_other_decks`) |

### Safety Guarantees

- **Zero collateral damage:** Kukkiri Gate *only* suspends untouched **New** (`type == 0`) `kukkiri::vocab` cards, marking every card it locks with the dedicated tag `kukkiri::locked`.
- **Respects your manual suspends:** It *only* unsuspends cards carrying `kukkiri::locked`. Cards you suspended manually stay suspended forever.
- **Never locks non-vocab cards:** `kukkiri::intro`, `kukkiri::milestone`, `kukkiri::finale`, and `kukkiri::kanji` cards are never locked.
- **One-click reversible:** **Tools → Kukkiri Gate → Toggle Vocab Auto-Lock (On/Off)** immediately releases every `kukkiri::locked` card and cleanly returns you to standalone mini-wave order.

<details>
<summary><strong>⚙️ Full Kukkiri Gate Configuration Reference (<code>config.json</code>)</strong></summary>

| Key | Default | Description |
| :--- | :--- | :--- |
| `deck_name` | `"Kukkiri"` | Target deck name managed by Kukkiri Gate. |
| `wk_lock_enabled` | `true` | Keep untouched New `kukkiri::vocab` cards suspended (`kukkiri::locked`) until all their constituent kanji reach Guru. |
| `guru_interval_days` | `5` | Minimum scheduled interval (days) on Kanji cards to count as Guru. |
| `require_both_meaning_and_reading` | `true` | Require *both* `Kanji Meaning` and `Kanji Reading` to reach Guru before unlocking dependent vocab. |
| `count_mature_other_decks` | `false` | If `true`, kanji appearing in mature cards (`ivl >= other_deck_mature_days`) in your *other* decks also count as Guru. |
| `other_deck_mature_days` | `21` | Interval threshold (days) when `count_mature_other_decks` is enabled. |
| `auto_enable_twin_picker_on_lapses` | `true` | Automatically set `EnableTwinPicker = 1` (and tag `kukkiri::twin_remediation`) when a kanji with visual twins hits the lapse threshold. |
| `twin_picker_lapse_threshold` | `2` | Lapses on Meaning or Reading before automatically spawning that kanji's `Twin Picker` card at the front of the new queue. |
| `auto_sync_on_review_end` | `true` | Automatically run unlock checks when opening your profile, finishing sync, or ending a review session. |
| `level60_celebrated` | `false` | Automatically flips to `true` after showing the one-time Level 60 completion popup. |

</details>

---

<a id="the-science"></a>
## 🧠 The Science Behind Kukkiri

Every major design choice in Kukkiri maps directly to established findings in cognitive psychology, psycholinguistics, and second-language acquisition (SLA):

### 1. Why Kanji Blur Together — and Why Radicals Must Come First
Alphabetic-L1 learners (like English speakers) naturally start reading logographic characters **holistically** — treating each kanji as an unanalyzed visual silhouette rather than a structured assembly of sub-character components (**Koda, 2005**; **Toyoda, 2009**). Because thousands of kanji share dense perceptual neighborhoods (`待/持/時/特`, `清/晴/精/情/静`), holistic guessing inevitably causes high-frequency substitution errors ("kanji blindness").

In a classic experiment with novice character learners, **Taft & Chung (1999)** tested *when* learners should be shown component radicals. Learners who had sub-character radicals highlighted from the **very first encounter** (*Radicals Early*) significantly outperformed both controls and learners shown radicals later — because early component attention turns complex stroke tangles into structured, chunkable memory units.

> **In Kukkiri:** **100%** of smart component prerequisites are scheduled before compounds, and color-coded radical decomposition chips appear on every single card back from Level 01.

---

### 2. Solving the Similarity Paradox: Space First, Contrast Second
Lookalike characters pose a famous pedagogical paradox:
- **Introducing confusable items together hurts initial learning.** Landmark interference studies by **Tinkham (1993)** and **Waring (1997)** demonstrated that presenting tightly similar items simultaneously triggers severe encoding and retrieval competition — making closely related sets **nearly twice as hard to learn** as unrelated items.
- **Yet perceptual expertise requires direct visual contrast.** Perceptual learning research by **Gibson (1969)**, **Birnbaum, Kornell, Bjork & Bjork (2013)** (*discriminative-contrast hypothesis*), and **Kellman & Massey (2013)** (*Perceptual Learning Modules*) shows that the visual system sharpens discrimination specifically when confusable categories are juxtaposed so learners extract the exact invariant features separating them.

**Kukkiri resolves the paradox with a two-phase strategy:**
1. **Phase 1 — Prevent Initial Interference:** Separate **99.5%+** of visual twin pairs by **≥ 25 kanji** (median separation: **583 kanji**) so you establish a rock-solid trace for `時` long before `持` or `待` enters your queue.
2. **Phase 2 — Surgical Discriminative Contrast:** Once lookalikes compete in your memory, Kukkiri explicitly juxtaposes them via side-by-side **Component Diff** cards, the 1-click **⚡ Drill Twins** active quiz, and lapse-triggered **Twin Picker** cards functioning as lightweight Perceptual Learning Modules (PLMs).

---

### 3. Why Lookalike-Trap Alerts Beat Blind Typo Forgiveness
Conventional flashcards treat every miss identically ("wrong — try again"). Yet **Metcalfe's (2017)** review of errorful learning shows that generating an error followed immediately by **specific, diagnostic corrective feedback** produces stronger memory reconsolidation than errorless restudy — especially for *high-confidence errors* (**the hypercorrection effect**), where discovering *why* you were fooled locks in the correction.

> **In Kukkiri:** Lookalike-Trap detection runs **before** Damerau-Levenshtein typo tolerance. When you confidently type `have` or `も` for `待`, Kukkiri immediately catches the exact twin confusion (`持`) and highlights `彳 step` vs. `扌 hand` at the exact moment of peak surprise and attention.

---

### 4. Why Typed Recall + Kanji→Vocab Locking Beats Passive Flipping
- **Active Retrieval (Testing Effect):** **Roediger & Karpicke (2006)** showed that actively retrieving an item from memory slows long-term forgetting dramatically compared to repeated passive restudy. Typing forces genuine production and eliminates the "oh yeah, I *knew* that" illusion of familiarity.
- **Binding Orthography, Phonology & Semantics:** Under the **Lexical Constituency Model** (**Perfetti, Liu & Tan, 2005**), fluent character recognition requires tightly coupling three constituents: **graphic form**, **pronunciation**, and **meaning**. Studying isolated kanji keywords leaves phonology weakly bound; studying vocab without kanji structure leaves orthography blurry.

> **In Kukkiri:** Every kanji is actively typed for both Meaning and Reading, then immediately anchored in **2–4 real modern vocabulary words** via `kiku_typed`, binding all three lexical constituents together.

---

### 5. Why Frequency-First Zipf Ordering + RWKV / FSRS Accelerates Real Media Reading
- **The 98% Coverage Threshold:** Corpus research by **Nation (2006)** found that comfortable unassisted comprehension (and guessing unknown words from context) occurs around **98% lexical coverage** — roughly **6,000–7,000 word families** for spoken media (movies/dialogue) and **8,000–9,000** for novels. Because natural language follows a steep Zipfian curve, ordering kanji and words by real anime/VN/fiction frequency (Jiten + JPDB + Manabi) front-loads massive real-world reading gains into Levels 1–30 rather than burying everyday words behind school-grade bureaucracy.
- **Optimal Spacing (RWKV & FSRS):** Across 317 experiments, **Cepeda et al. (2006)** established that spacing study intervals according to target retention massively outperforms massed practice. Modern memory-state schedulers like **FSRS** (**Ye, Su & Cao, 2022**) and neural sequence schedulers like **RWKV** in [`JSchoreels/anki`](https://github.com/JSchoreels/anki) (which condition recall predictions on full collection review history, answer duration, and sibling-card context) minimize total daily review workload for your chosen retention target.

<details>
<summary><strong>📚 Full Verified Bibliography (14 Peer-Reviewed Sources)</strong></summary>

1. **Birnbaum, M. S., Kornell, N., Bjork, E. L., & Bjork, R. A. (2013).** Why interleaving enhances inductive learning: The roles of discrimination and retrieval. *Memory & Cognition*, 41(3), 392–402.
2. **Cepeda, N. J., Pashler, H., Vul, E., Wixted, J. T., & Rohrer, D. (2006).** Distributed practice in verbal recall tasks: A review and quantitative synthesis. *Psychological Bulletin*, 132(3), 354–380. `https://doi.org/10.1037/0033-2909.132.3.354`
3. **Gibson, E. J. (1969).** *Principles of Perceptual Learning and Development*. Appleton-Century-Crofts.
4. **Kellman, P. J., & Massey, C. M. (2013).** Perceptual learning, cognition, and expertise. In *The Psychology of Learning and Motivation* (Vol. 58, pp. 117–165). Academic Press.
5. **Koda, K. (2005).** *Insights into Second Language Reading: A Cross-Linguistic Approach*. Cambridge University Press.
6. **Metcalfe, J. (2017).** Learning from errors. *Annual Review of Psychology*, 68, 465–489. `https://doi.org/10.1146/annurev-psych-010416-044022`
7. **Nation, I. S. P. (2006).** How large a vocabulary is needed for reading and listening? *The Canadian Modern Language Review*, 63(1), 59–82.
8. **Perfetti, C. A., Liu, Y., & Tan, L. H. (2005).** The lexical constituency model: Some implications of research on Chinese for general theories of reading. *Psychological Review*, 112(1), 43–59.
9. **Roediger, H. L., & Karpicke, J. D. (2006).** Test-enhanced learning: Taking memory tests improves long-term retention. *Psychological Science*, 17(3), 249–255.
10. **Taft, M., & Chung, K. K. H. (1999).** Using radicals in teaching Chinese characters to second language learners. *Psychologia*, 42(4), 243–251.
11. **Tinkham, T. (1993).** The effect of semantic clustering on the learning of second language vocabulary. *System*, 21(3), 371–380.
12. **Toyoda, E. (2009).** An analysis of L2 readers' comments on kanji recognition. *Electronic Journal of Foreign Language Teaching*, 6(1), 5–20.
13. **Waring, R. (1997).** The negative effects of learning words in semantic sets: A replication. *System*, 25(2), 261–274.
14. **Ye, J., Su, J., & Cao, Y. (2022).** A stochastic shortest path algorithm for optimizing spaced repetition scheduling. *Proceedings of the 28th ACM SIGKDD Conference on Knowledge Discovery and Data Mining (KDD '22)*.

</details>

---

<a id="i1-sentences"></a>
## 🎬 Adding `i+1` Anime Sentences, Audio & GIFs

Kukkiri ships deliberately clean right now (no bundled bloat from third-party media), while keeping all standard `kiku_typed` media fields (`Sentence`, `SentenceFurigana`, `SentenceAudio`, `ExpressionAudio`, `Picture`, `SentenceTranslation`) ready to populate.

Because true **`i+1` sentences** depend on which kanji and words you have *already learned* at any point in the deck, Kukkiri includes **[`tools/apply_i1_sentences.py`](tools/apply_i1_sentences.py)**:

- **Mode 1 — Match best `i+1` sentence to existing order (`--no-reorder`):** Preserves your exact card order (ideal if you already started studying) and selects the candidate anime sentence for each word with the fewest unknown kanji/words at that card's exact slot.
- **Mode 2 — Constrained `i+1` sentence-aware reordering *(default)*:** Greedily sequences unlocked vocabulary across waves to maximize strict `i+1` sentence coverage **without ever violating** Kanji-before-Vocab locks or visual-twin spacing, then rebuilds `Kukkiri.apkg` with all media fields populated.

```bash
# 1. Attach & optimize i+1 candidate sentences (JSON or JSONL, e.g. exported from Telly / subtitle mining)
python3 tools/apply_i1_sentences.py \
  --curriculum build/curriculum.json \
  --sentences path/to/anime_candidates.jsonl \
  --out build/curriculum_i1.json

# 2. Rebuild Kukkiri.apkg with populated sentences, audio, and GIFs/AVIFs
python3 build_apkg.py --curriculum build/curriculum_i1.json --out dist/Kukkiri.apkg
```

<details>
<summary><strong>📄 Expected Candidate JSONL Format</strong></summary>

```json
{
  "Expression": "見る",
  "Sentence": "あの<b>人</b>を<b>見る</b>",
  "SentenceFurigana": "あの<b>人[ひと]</b>を<b>見[み]る</b>",
  "SentenceAudio": "[sound:clip.opus]",
  "ExpressionAudio": "[sound:word.ogg]",
  "Picture": "<img src=\"clip.avif\">",
  "SentenceTranslation": "Look at that person.",
  "Words": ["あの人", "見る"]
}
```

</details>

---

<a id="build-from-source"></a>
## 🛠️ Rebuilding from Source

### Repository Layout

```text
.
├── fetch_datasets.py            # Downloads JMdict, Manabi v1.9.1 & JPDB v2.2 frequency lists
├── build_curriculum.py          # Builds the 2,227-kanji / 6,943-vocab anti-blindness curriculum
├── templates.py                 # kukkiri_kanji & kukkiri_intro HTML/CSS/JS, Milestones & Finale
├── test_templates.py            # Node.js unit + syntax tests for all 7 template scripts
├── build_apkg.py                # Native Anki builder + end-to-end import & add-on verification
├── kiku_typed_model.json        # Exact kiku_typed (mid=1793694075827) schema snapshot
├── tools/
│   └── apply_i1_sentences.py    # i+1 anime sentence matcher & constrained wave reorderer
├── docs/images/                 # Retina card screenshots, hero banner & curriculum data charts
├── addon/kukkiri_gate/          # Kukkiri Gate Anki Desktop add-on source
│   ├── __init__.py
│   ├── gate_engine.py
│   ├── config.json
│   ├── config.md
│   └── manifest.json
└── dist/
    ├── Kukkiri.apkg             # Ready-to-import Anki deck package
    └── kukkiri_gate.ankiaddon   # Ready-to-install optional Desktop add-on
```

### Build & Verify Pipeline

Requires Python 3.10+ with the official `anki` package installed (and `node` for template JS unit tests):

```bash
# 1. Fetch open dictionary & frequency datasets into data/
python3 fetch_datasets.py

# 2. Generate the anti-blindness curriculum (build/curriculum.json)
python3 build_curriculum.py

# 3. Run Node.js unit + syntax tests (romaji, Lookalike Traps, typo tolerance, stages)
python3 test_templates.py

# 4. Package dist/Kukkiri.apkg + dist/kukkiri_gate.ankiaddon and run full verification
python3 build_apkg.py
```

---

## 🙏 Credits & Data Sources

- **KANJIDIC2 & JMdict:** Electronic Dictionary Research and Development Group (EDRDG), CC BY-SA 4.0
- **Manabi v1.9.1:** [fafner8/Manabi](https://github.com/fafner8/Manabi)
- **JPDB v2.2 Word Frequency:** [MarvNC/jpdb-freq-list](https://github.com/MarvNC/jpdb-freq-list)
- **Kiku Note Type & Compact Kanji DB:** [youyoumu/kiku](https://github.com/youyoumu/kiku)
- **Anti-Kanji-Blindness Architecture & Jiten Kanji Ranks:** [bee-san/kanji_anki (Kani)](https://github.com/bee-san/kanji_anki)
- **Curriculum & Level Progression Inspiration:** WaniKani, [Portego-00/Kakehashi](https://github.com/Portego-00/Kakehashi), Kaishi 1.5k
