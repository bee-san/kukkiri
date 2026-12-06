<div align="center">

<img src="docs/images/hero-banner.jpg" alt="Kukkiri (くっきり)" width="100%">

<p>
  <a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/bee-san/kukkiri?color=d82b73&label=download&style=flat-square" alt="Latest Release"></a>
  <img src="https://img.shields.io/badge/kanji-2%2C227-e94b89?style=flat-square" alt="2,227 Kanji">
  <img src="https://img.shields.io/badge/vocab-6%2C970-1f8a78?style=flat-square" alt="6,970 Vocab">
  <img src="https://img.shields.io/badge/levels-60-6d4ec4?style=flat-square" alt="60 Levels">
</p>

<p>
  <a href="#why-this-exists">Why This Exists</a> ·
  <a href="#how-it-feels-to-study">How It Works</a> ·
  <a href="#fighting-kanji-blindness">Kanji Blindness</a> ·
  <a href="#what-you-can-read-by-level">Levels &amp; Anime Coverage</a> ·
  <a href="#how-words-are-chosen">How Words Are Chosen</a> ·
  <a href="#kukkiri-gate-optional-add-on">Kukkiri Gate</a> ·
  <a href="#setup--recommended-settings">Setup</a> ·
  <a href="#research-behind-the-choices">Research</a>
</p>

</div>

**Kukkiri** (*くっきり* — standing out in sharp visual relief) is a WaniKani-style Kanji + Vocabulary deck for Anki, built for typed recall and designed specifically for learners who struggle with kanji blindness.

It covers all **2,136 Jōyō kanji** plus **91 common non-Jōyō kanji** that constantly show up in anime, manga, and visual novels (`嘘`, `嬉`, `噂`, `覗`, `繋`, `喋`, `騙`), paired with **6,970 vocabulary words** across 60 levels.

---

<a id="why-this-exists"></a>
## Why This Exists

If you've tried learning Japanese for a while, you've probably bounced between a few options that each get one thing right and break something else:

- **WaniKani** gets the core loop right. Having to learn a kanji, *type* its meaning and reading, and immediately learn real words that use it forces genuine recall. Typing stops you from hitting "Good" on cards you half-recognized. The downsides: it's a subscription outside Anki, you're stuck with its fixed SRS intervals instead of FSRS/RWKV, its level order isn't based on media frequency, and it doesn't do much when two kanji look almost identical.
- **Pure vocab decks (Kaishi, Core 2k/6k)** get you into real words quickly, which works well unless you have **kanji blindness**. When you learn whole words without explicitly learning the kanji inside them, your brain guesses from rough silhouettes and context. You can read `時間` only because `間` is sitting next to `時`, and you spend months mixing up `待`, `持`, `時`, and `特`.
- **Isolated kanji decks (RTK, kanji-only lists)** teach you to tell characters apart, but grinding 2,200 English keywords with no readings and no real Japanese words feels disconnected from actually reading anything.
- **School-grade order** waits years to introduce words you hear in the first episode of almost any anime, and skips everyday non-Jōyō kanji completely.

Kukkiri exists to put the good parts in one Anki deck:

1. **Kanji first, then words that only use kanji you know.** You never hit a vocab card containing an unknown kanji.
2. **Typed recall for everything.** Meaning in English, reading in kana/romaji, and self-contained vocab cards (`kukkiri_vocab`) with Jiten global frequency, pitch accent, hover-over-kanji popovers, and vocab lookalike contrast.
3. **Ordered by what actually appears in anime, manga, and visual novels**, not elementary school grades.
4. **Built around curing kanji blindness**, carrying over the ideas from [Kani](https://github.com/bee-san/kanji_anki) into Anki.
5. **Lives in Anki**, so you own your deck and can schedule it with **RWKV** or **FSRS**.

<p align="center">
  <img src="docs/images/visual-kanji-blindness.png" alt="Holistic guessing vs radical contrast for 時, 持, 待, 特" width="96%">
</p>

---

<a id="how-it-feels-to-study"></a>
## How It Works

Each level moves in small waves: you learn **4 new kanji** (typed meaning + typed reading), and then immediately study the real words unlocked by those kanji.

```mermaid
flowchart LR
    A["4 Intro Cards<br/>Goal Date & Setup"] --> B["4 New Kanji<br/>Type Meaning (EN)<br/>Type Reading (かな)"]
    B --> C{"Using<br/>Kukkiri Gate?"}
    C -- "No" --> D["Unlocked Vocab<br/>Type Word Reading"]
    C -- "Yes" --> E["Wait Until Kanji Stick<br/>(5+ day interval)"]
    E --> D
    B -. "Keep missing a kanji<br/>with lookalikes?" .-> F["Auto-Add Twin Picker<br/>Multiple-Choice Drill"]
    F -.-> B
    D --> G["End of Every Level<br/>Elapsed Time & Media Coverage"]
    G --> H["Level 60 Complete"]
```

When you miss a kanji, Kukkiri doesn't just mark you wrong. Before checking for typos, it checks whether you typed the meaning or reading of one of that kanji's **visual lookalikes**. If you see `待` (*wait*) and type `have` (the meaning of `持`), it catches the exact mix-up and shows the single radical that separates them (`彳` vs `扌`).

Some kanji share an English keyword: `思` and `考` both mean *think*. The back of their Meaning
cards has a **Nuance** box that says how they differ.

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Kanji Meaning (Front)</strong><br>
      <sub>Shows a <code>⚠ twins</code> heads-up when a kanji has lookalikes</sub><br><br>
      <img src="docs/images/card-meaning-front.png" alt="Kanji Meaning prompt for 待" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>Vocab Card (Back)</strong><br>
      <sub>Self-contained <code>kukkiri_vocab</code> card with Jiten frequency, pitch accent &amp; kanji hover</sub><br><br>
      <img src="docs/images/card-vocab-kiku.png" alt="Vocab card back for 時間" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Lookalike Trap Caught</strong><br>
      <sub>Typing <code>have</code> on <code>待</code> flags <code>持</code> and highlights the radical diff</sub><br><br>
      <img src="docs/images/card-lookalike-trap.png" alt="Lookalike Trap banner comparing 待 and 持" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>Dark Mode + Inline Drill Twins</strong><br>
      <sub>Real-world ON/KUN usage percentages + quick twin quiz on the back</sub><br><br>
      <img src="docs/images/card-drill-twins-dark.png" alt="Dark mode reading back for 晴 with Drill Twins quiz open" width="100%">
    </td>
  </tr>
</table>

A few small details that make daily reviews nicer:

- **Honest typo tolerance, strict on lookalikes:** Small spelling mistakes on English meanings are forgiven, unless what you typed actually belongs to a lookalike twin.
- **Wrong-mode catch:** If you accidentally type kana on a Meaning card (or English on a Reading card), it tells you instead of grading it as a real miss.
- **Real reading frequencies:** Reading cards accept any common reading and show how often each ON/KUN reading actually occurs in Japanese text, so you know which readings matter.

---

<a id="fighting-kanji-blindness"></a>
## Fighting Kanji Blindness

With kanji blindness, your eyes scan the overall outline of a character instead of the one component that makes it different. Kukkiri attacks this from two directions: keeping lookalikes apart while you first learn them, and forcing direct comparison once they start colliding.

1. **Pieces before compounds:** Common building-block kanji (`目` before `見`, `口` before `言`) come first where they can, without dragging obscure filler characters into Level 1. When the deck teaches both, the component comes first 87% of the time.
2. **Lookalikes are spaced far apart:** Over **99.5%** of visually similar pairs are separated by at least **25 kanji** (median gap: **583 kanji**). You get comfortable with `時` in Level 2 before `持` shows up in Level 3 and `待` in Level 4.
3. **Lookalike-Trap feedback:** Confusing a twin triggers a specific alert naming the other kanji and isolating the differing component.
4. **Component Diff & inline Drill Twins:** Every kanji with lookalikes shows its twins side-by-side on the back, with a 1-click **Drill Twins** mini-quiz whenever you want to sharpen the difference right after a miss.
5. **Twin Picker cards only when you need them:** You don't get flooded with extra multiple-choice cards for kanji you already know. If a kanji with lookalikes keeps lapsing, a dedicated **Twin Picker** card spawns just for that kanji.
6. **Randomised Japanese fonts (including real game & VN typefaces):** Reading every card in one font trains silhouette memorisation; shuffling typefaces forces your brain to recognise structural components. Toggle **Aa** on Kanji / Twin Picker fronts or **Font shuffle** in Vocab Settings to randomise the typeface on every review (never repeating the same font twice in a row) and see `Font: <name>` on the back. Out of the box it cycles across cross-platform system typefaces (`UD Digi Kyokasho`, `BIZ UDGothic / Noto Sans`, Mincho, and Round Gothic). With **Kukkiri Gate**, you can drop your own local `.woff2` / `.otf` game or VN fonts into `user_files/fonts/` — the private build pairs two system fonts with five subsetted PlayStation Vita / visual-novel fonts (0 missing kanji across all 2,227 kanji):
   - **Tsukushi Mincho** (`FOT-TsukuMin Pr5N B`) — *7'scarlet* (PS Vita)
   - **Tsukushi Round** (`FOT-TsukuARdGothicStd-D`) — *Ayakashi Gohan ~Oomori!~* (*あやかしごはん ～おおもりっ！～*, PS Vita)
   - **FOT-Anito** (`FOT-AnitoStd-M`) — *Goes!* (PS Vita)
   - **SCE Matisse** (`SCE Matisse JPN Regular`) — PlayStation Vita system font
   - **SCE Rodin** (`SCE Rodin Cattleya JPN Regular`) — PlayStation Vita system font

<p align="center">
  <img src="docs/images/chart-twin-spacing.png" alt="Histogram of spacing between visually similar kanji in Kukkiri" width="96%">
</p>

<p align="center">
  <img src="docs/images/card-twin-picker.png" alt="Twin Picker card for 待" width="64%">
</p>

---

<a id="what-you-can-read-by-level"></a>
## Levels & What You Can Read

The deck is ordered by how often kanji and words come up, not by school grade, so you start recognising a useful share of real subtitles early on.

| Checkpoint | Stage | Totals | Kanji known | Most shows | Words known | |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **After L01** | **ぼんやり** | 24 kanji · 145 words | **18%** | 14–22% | 14% | 人, 見る, 言う, 何, 思う, 行く |
| **After L05** | **ぼんやり** | 132 kanji · 693 words | **46%** | 41–51% | 37% |  |
| **After L10** | **ぼんやり** | 284 kanji · 1,341 words | **64%** | 58–69% | 52% | A good point to try slice-of-life with Japanese subtitles |
| **After L15** | **うっすら** | 458 kanji · 1,941 words | **74%** | 68–79% | 61% |  |
| **After L20** | **うっすら** | 635 kanji · 2,533 words | **82%** | 76–85% | 67% |  |
| **After L30** | **すっきり** | 1,015 kanji · 3,686 words | **91%** | 87–94% | 75% | More kanji than *K-On!* S1 (860) or *Chainsaw Man* (951) uses |
| **After L40** | **はっきり** | 1,398 kanji · 4,815 words | **96%** | 94–98% | 80% | More kanji than *Frieren* (1,361) or *Death Note* (1,387) uses |
| **After L50** | **くっきり** | 1,794 kanji · 5,937 words | **98%** | 96–99% | 83% | More kanji than *Jujutsu Kaisen* (1,411) or *Re:Zero* S1 (1,467) uses |
| **After L60** | **ばっちり** | 2,227 kanji · 6,970 words | **99%** | 97–100% | 83% | All the Jōyō kanji, and more kanji than the *Steins;Gate* (2,116) or *Clannad* (2,222) visual novels use |

These figures are measured, not estimated, using the Japanese subtitles of 3,047 episodes from 134 anime (2.6 million kanji):

- **Kanji known** is the share of all the kanji in those subtitles that you've been taught.
- **Most shows** is the same for the middle 80% of the 73 shows with at least 5,000 kanji.
- **Words known** is the share of the words written with kanji that you've been taught, from a sample of 300,000 lines. It leaves out names, numbers and endings.

Word coverage levels off near 83%. Visual novels, light novels and news haven't been measured.

<a id="how-words-are-chosen"></a>
### How Words, Readings & Levels Are Chosen

- **Ranks and readings come from Jiten alone.** Its list ranks each spelling with each of its readings, so a rare reading can't borrow a common one's rank: 翻す is ひるがえす, not こぼす. Manabi's words keep Manabi's readings and short meanings.
- **Common words always get a card.** Each kanji brings 3 or 4 words, which used to leave out everyday words such as 何, 時, 気 and 思い出す. Now every word in Manabi and Jiten's top 4,000 is included, except other spellings of a word with a card, and phrases made from words taught separately. That added 380 words and **4.4 points** of word coverage.
- **Very rare words are left out.** This dropped 353 words outside Jiten's top 40,000, for about **0.02 points** of word coverage. These always stay: Manabi's words, words JMdict marks as common, each kanji's most common word, the only word with a reading its kanji has at least 10% of the time, and at least two words for every kanji that loses one.
- **Meanings fit the spelling and reading.** JMdict limits some meanings to certain spellings or readings, so 篤い (あつい) isn't “thick”, as 厚い is. Archaic meanings after the first are left out.
- **Every word was read by hand.** Other forms of taught words (静かに), “can do” verbs (言える), company names and numbers in digits are left out. A few words show a different JMdict meaning first: 兼ねる starts with “to serve two or more roles”, not “to be unable to”.
- **Levels have similar workloads.** They're split by number of cards (two for each kanji, one for each word), so each has 173 to 207. Early levels have fewer kanji and more words (24 kanji in Level 1), and later ones have more kanji (up to 49).
- **11,424 cards** take about 19 months at 20 new cards a day.

### Goal Planner & Per-Level Progress

The first card in the deck asks **when you want to finish Level 60** and calculates how many new cards per day you need. After every level (L01 through L60), a short completion card tells you **how long that level took**, compares your pace against your goal date, and shows what you can understand now.

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Intro 1/4: Goal Date Calculator</strong><br>
      <sub>Pick a target finish date to get your daily new-card pace</sub><br><br>
      <img src="docs/images/card-intro-goal.png" alt="Intro 1/4 deck options and Goal Date calculator" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>After Every Level: Level Complete Card</strong><br>
      <sub>Tracks time per level, ETA, anime coverage, and kanji highlights</sub><br><br>
      <img src="docs/images/card-level01-complete.png" alt="Level 01 Complete card with elapsed time and anime coverage" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Intro 4/4: Full Roadmap</strong><br>
      <sub>Overview of all 6 stages before you start Level 01</sub><br><br>
      <img src="docs/images/card-intro-realms.png" alt="Intro 4/4 coverage overview" width="100%">
    </td>
    <td align="center" width="50%">
      <strong>Level 60 Kanji Card</strong><br>
      <sub>Subtle stage badge evolution all the way to Level 60</sub><br><br>
      <img src="docs/images/card-level60-kanji.png" alt="Level 60 kanji card 璽 in dark mode" width="100%">
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/card-level60-finale.png" alt="Level 60 Completion card with total journey time and media reading list" width="74%">
</p>

---

<a id="kukkiri-gate-optional-add-on"></a>
## Kukkiri Gate (Optional Add-on)

Without any add-on, Kukkiri works on Desktop and AnkiDroid just by following the deck's card order: you learn 4 kanji, then immediately see their words.

Why install the optional **Kukkiri Gate** Desktop add-on? In WaniKani, vocab doesn't unlock the same day you first see a kanji; it waits until the kanji has actually stuck for a few days ("Guru"). **Kukkiri Gate** adds that behavior to Anki:

- **Kanji-to-vocab gating:** Keeps unseen vocab suspended until all of its kanji reach a 5-day interval (configurable). Because unlocks are ordinary Anki card states, they sync to AnkiDroid and AnkiMobile automatically through AnkiWeb.
- **Automatic Twin Picker drills:** When a kanji with lookalikes lapses twice, Kukkiri Gate activates its **Twin Picker** card and puts it near the front of your queue.
- **Anti-blindness font shuffling & mobile sync:** Randomises Japanese typefaces across Kanji, Twin Picker, and Vocab cards (**Tools → Kukkiri Gate → Toggle Font Randomization**). Automatically loads any local `.woff2` / `.otf` fonts placed in `addons21/kukkiri_gate/user_files/fonts/` (`kukkiri_tsukumin`, `kukkiri_matisse`, `kukkiri_rodin`, `kukkiri_tsukurd`, `kukkiri_anito`) and syncs them to AnkiDroid / AnkiMobile via **Tools → Kukkiri Gate → Sync Fonts to Mobile Media…** (no commercial fonts are bundled in the repo or `.ankiaddon`).
- **Progress & finish date:** Shows at the foot of the deck list how far through the deck you are, how many kanji you know, how many of them in the level you are on, how many new cards are left and the day you will finish. The finish date goes by the new cards you started over the last 14 days, from your synced review history. **Tools → Kukkiri Gate → View Level Pace & ETA** has the detail for each level.
- **Optional credit for kanji you already know:** If you already have mature Japanese cards in other decks, you can enable `count_mature_other_decks` so you don't have to wait to unlock vocab for kanji you already know.
- **Safe & reversible:** It never touches your manual suspends, never locks intro or level-complete cards, and can be switched off in one click (**Tools → Kukkiri Gate → Toggle Vocab Auto-Lock**).

---

<a id="setup--recommended-settings"></a>
## Setup & Recommended Settings

### 1. Choose Your Anki Build

Kukkiri works on standard Anki, **but we recommend [`JSchoreels/anki`](https://github.com/JSchoreels/anki) with RWKV**. Unlike formula-based schedulers, RWKV is a pretrained neural scheduler that adapts directly to your full review history, answer times, and sibling cards without needing manual parameter tuning.

### 2. Import the Deck (and Optional Add-on)

1. Download **`Kukkiri.apkg`** from [Releases](../../releases/latest) and double-click to import into Anki.
2. *(Optional, Desktop)* Download **`kukkiri_gate.ankiaddon`** from [Releases](../../releases/latest), double-click to install, and restart Anki.

### 3. Deck Options

| Setting | Recommended | Why |
| :--- | :--- | :--- |
| **Scheduler** *(`JSchoreels/anki`)* | **`RWKV-Instant`** *(or `RWKV-Curve`)* | Neural scheduling adapted to your review history, answer times, and siblings |
| **Fallback : Due-Date Calculator** *(with `RWKV-Instant`)* | **`Curve`** *(or `FSRS`)* | Keeps day-based intervals working for mobile sync, stats, and Kukkiri Gate's 5-day Guru threshold |
| **RWKV Model Size** | **`Small`** *(or `Tiny`)* | `Small` is most accurate; `Tiny` replays ~40% faster at nearly the same accuracy |
| **New card gather order** | **`Ascending position`** | Keeps Kanji strictly before the vocab they unlock |
| **Bury new siblings** | **`OFF`** | Introduces Kanji Meaning and Reading in the same session (matching WaniKani) so fast learners can unlock vocab right away on Day 1 |
| **Bury review siblings** | **`ON`** | Keeps review Meaning and Reading cards on separate days so one doesn't prime the other during actual SRS reviews |
| **New cards / day** | **Use Intro 1/4's Goal Calculator** | Typically `15–25/day` depending on when you want to reach Level 60 |
| **New cards ignore minimum reviews** *(`JSchoreels/anki`, if using a review minimum)* | **`ON`** | Stops pulled-forward reviews from blocking your daily new cards |
| **Study suspended cards under new-card limit** *(`JSchoreels/anki`)* | **`OFF`** | Prevents Anki from pulling Kukkiri Gate's locked vocab ahead of their kanji |

*On official Anki instead of `JSchoreels/anki`?* Turn **FSRS ON** and keep `Ascending position`, `Bury new siblings` **OFF**, and `Bury review siblings` **ON**.

### Should You Suspend Cards?

- **Intro & Level-Complete cards:** **Yes.** Press Suspend (`@` / `Shift+2`) or Easy once you've read them so they don't come back as reviews.
- **Vocab you already know cold:** **Yes, suspend freely.** Kukkiri Gate tracks its own locked cards separately and will never unsuspend something you suspended manually.
- **Kanji you already know:** With Kukkiri Gate (`treat_suspended_kanji_as_known` is ON by default), you can suspend kanji you already know cold — or use **Tools → Kukkiri Gate → Mark Levels 1–N Known…** — and dependent vocab will still unlock automatically.
- **In `JSchoreels/anki`:** Keep **Study suspended cards under your new-card limit** turned **OFF** on this deck.

---

<a id="research-behind-the-choices"></a>
## Research Behind the Choices

The deck's structure targets five specific bottlenecks in learning to read kanji:

- **Components before whole shapes:** Learners coming from an alphabet naturally read kanji as rough whole shapes at first, which is why visually similar characters blur together (*Koda, 2005*; *Toyoda, 2009*). In experiments with complete beginners, **Taft & Chung (1999)** found that pointing out internal radicals on the *very first encounter* significantly improved character retention over learning whole shapes first or introducing radicals later.
- **Space lookalikes first, contrast them later:** Studying confusable items at the same time causes severe encoding interference. In **Tinkham (1993)** and **Waring (1997)**, tightly similar sets took nearly twice as much effort to learn as unrelated items. At the same time, perceptual learning research (**Gibson, 1969**; **Birnbaum et al., 2013**; **Kellman & Massey, 2013**) shows that fine visual discrimination develops through direct side-by-side contrast of confusable categories. Kukkiri separates lookalikes during initial learning (preventing interference), then contrasts them directly via Component Diff, Drill Twins, and lapse-triggered Twin Picker cards once both exist in your memory.
- **Specific feedback on lookalike mix-ups:** **Metcalfe (2017)** showed that errors followed immediately by specific diagnostic feedback strengthen memory reconsolidation, especially on high-confidence mistakes (*hypercorrection*). Calling out *"you typed `持`'s meaning on `待`"* fixes the exact confusion instead of just marking the card red.
- **Typed recall tied straight to real words:** Active retrieval outperforms passive review for long-term retention (**Roediger & Karpicke, 2006**), and fluent reading requires tightly linking form, sound, and meaning (**Perfetti, Liu & Tan, 2005**). Typing meanings and readings, then immediately practicing them in real words, builds all three links together.
- **Frequency order and modern SRS:** Comfortable unassisted reading starts around 98% text coverage: roughly 6,000–7,000 word families for spoken media and 8,000–9,000 for novels (**Nation, 2006**). Frequency ordering gets you up the steep part of that curve early, while modern spacing (**Cepeda et al., 2006**; **Ye, Su & Cao, 2022**; and RWKV in `JSchoreels/anki`) keeps daily review counts manageable.

<details>
<summary>References (14 papers)</summary>

1. Birnbaum, M. S., Kornell, N., Bjork, E. L., & Bjork, R. A. (2013). Why interleaving enhances inductive learning: The roles of discrimination and retrieval. *Memory & Cognition*, 41(3), 392–402.
2. Cepeda, N. J., Pashler, H., Vul, E., Wixted, J. T., & Rohrer, D. (2006). Distributed practice in verbal recall tasks: A review and quantitative synthesis. *Psychological Bulletin*, 132(3), 354–380.
3. Gibson, E. J. (1969). *Principles of Perceptual Learning and Development*. Appleton-Century-Crofts.
4. Kellman, P. J., & Massey, C. M. (2013). Perceptual learning, cognition, and expertise. *The Psychology of Learning and Motivation*, 58, 117–165.
5. Koda, K. (2005). *Insights into Second Language Reading: A Cross-Linguistic Approach*. Cambridge University Press.
6. Metcalfe, J. (2017). Learning from errors. *Annual Review of Psychology*, 68, 465–489.
7. Nation, I. S. P. (2006). How large a vocabulary is needed for reading and listening? *The Canadian Modern Language Review*, 63(1), 59–82.
8. Perfetti, C. A., Liu, Y., & Tan, L. H. (2005). The lexical constituency model: Some implications of research on Chinese for general theories of reading. *Psychological Review*, 112(1), 43–59.
9. Roediger, H. L., & Karpicke, J. D. (2006). Test-enhanced learning: Taking memory tests improves long-term retention. *Psychological Science*, 17(3), 249–255.
10. Taft, M., & Chung, K. K. H. (1999). Using radicals in teaching Chinese characters to second language learners. *Psychologia*, 42(4), 243–251.
11. Tinkham, T. (1993). The effect of semantic clustering on the learning of second language vocabulary. *System*, 21(3), 371–380.
12. Toyoda, E. (2009). An analysis of L2 readers' comments on kanji recognition. *Electronic Journal of Foreign Language Teaching*, 6(1), 5–20.
13. Waring, R. (1997). The negative effects of learning words in semantic sets: A replication. *System*, 25(2), 261–274.
14. Ye, J., Su, J., & Cao, Y. (2022). A stochastic shortest path algorithm for optimizing spaced repetition scheduling. *ACM SIGKDD '22*.

</details>

---

## Roadmap & Building From Source

- **Example sentences & audio (`i+1`):** The tools in [`tools/`](tools/) give each vocab card an `i+1` sentence and its audio from your own anime, through [Telly](https://github.com/bee-san/telly), without breaking kanji locks or lookalike spacing (steps below). Word audio comes from Anki's Local Audio Server add-on. A sentence is strict `i+1` for a word when every kanji in it has been taught and every other word it writes with kanji is one the deck has already taught. Numbers and people's names don't count. The tools read each sentence themselves to check this, as Telly keeps no headword for words such as 何. In the private build, all 6,970 words have a sentence, sentence audio and word audio: 6,799 sentences are strict `i+1`, and the other 171 explain every untaught word they use. The published deck stays without sentences: **a deck built with sentences or audio is for your own study and must not be published** (see [LICENSE](LICENSE)). Pictures and translations are still open in [Issue #1](../../issues/1).

<details>
<summary>Rebuilding from source & Kukkiri Gate config options</summary>

### Build Commands (Python 3.10+ with `anki`, plus `node` for JS tests)

```bash
# First put Jiten's global frequency list (frequency_list_global.csv) in data/
python3 fetch_datasets.py     # Fetch JMdict, Manabi v1.9.1, Kanjium pitch accents, Bee's Grammar Dictionary index
python3 build_curriculum.py   # Build curriculum JSON
python3 test_word_meanings.py # Run the tests of each word's reading and meaning, the words chosen and the levels
python3 test_templates.py     # Run template JS unit + syntax tests
python3 test_i1_sentences.py  # Run the i+1 sentence matcher's tests
python3 test_grammar_breakdown.py  # Run the sentence grammar breakdown tests
python3 test_sentence_overrides.py  # Run the hand-chosen sentences tool's tests
python3 test_kana_words.py    # Run the kana word explanations tool's tests
python3 test_word_audio.py    # Run the word audio tool's tests
python3 test_reimport.py      # Check a newer deck updates an older one's notes
python3 build_apkg.py         # Package dist/Kukkiri.apkg & dist/kukkiri_gate.ankiaddon
```

### Sentences, Grammar Breakdowns & Audio for Your Own Deck (also `fugashi`, `ipadic`, ffmpeg and whisper.cpp)

```bash
# 1. Candidate sentences from the lines Telly keeps of your library (your rips are only read)
python3 tools/telly_candidates.py --out data/i1_candidates.jsonl

# 2. Candidates from Nadeshiko for the words still without an i+1 sentence (one search each)
NADESHIKO_API_KEY=... python3 tools/nadeshiko_candidates.py \
  --have data/i1_candidates.jsonl --out data/i1_candidates_nadeshiko.jsonl

# 3. Give each word its best i+1 sentence (--no-reorder keeps the card order exactly).
#    When data/grammar_search_en.json is present, also prefers simpler JLPT grammar in early
#    levels and attaches per-sentence grammar breakdowns linking to Bee's Ultimate Grammar Dictionary.
python3 tools/apply_i1_sentences.py \
  --sentences data/i1_candidates.jsonl data/i1_candidates_nadeshiko.jsonl --out build/curriculum_i1.json

#    (Or annotate an existing curriculum JSON without re-running sentence selection:)
python3 tools/grammar_breakdown.py --curriculum build/curriculum_i1.json --out build/curriculum_i1.json

# 4. Cut the audio of the sentences it chose
python3 tools/sentence_audio.py \
  --sentences data/i1_candidates.jsonl data/i1_candidates_nadeshiko.jsonl --media-dir data/media

# 5. Listen for clips that aren't their sentence: a subtitle file never timed to your rip plays
#    another line. Then run steps 3 and 4 again with --reject data/i1_rejected.json, until none fail
python3 tools/check_audio.py --sentences data/i1_candidates.jsonl \
  --whisper path/to/whisper-cli --model path/to/ggml-small.bin

# 6. Put back the sentences, pictures and word explanations you chose by hand, if you have any.
#    It comes after step 5, as step 4 can't cut the audio of sentences that aren't candidates
python3 tools/sentence_overrides.py --overrides data/i1_overrides.json

# 7. Explain the kana words each sentence uses that the deck hasn't taught (それ, もう, する),
#    after the hand-written ones. Interjections, grammar and kana spellings of taught words are left out
python3 tools/kana_words.py

# 8. Give each word its recording from Anki's Local Audio Server add-on (its files are only read).
#    Forvo's are left out; --reject takes a JSON list of other recordings to leave out
python3 tools/word_audio.py --local-audio path/to/addons21/1045800357/user_files

# 9. Make the rest with ElevenLabs (needs `elevenlabs`, `python-dotenv` and ELEVENLABS_API_KEY in
#    .env, and uses your credits), then set all word audio to the same volume (needs `numpy`)
python3 tools/tts_audio.py
python3 tools/even_volume.py

# 10. Build your own deck into build/, which git ignores
python3 build_apkg.py --curriculum build/curriculum_i1.json --media-dir data/media --out build/Kukkiri-i1.apkg

# 11. Put a newer build into Anki, with Anki closed. Importing it in Anki itself takes off the
#     tags Kukkiri Gate set, and the words it had locked would stay locked
python3 tools/install_deck.py build/Kukkiri-i1.apkg
```

#### A strict i+1 deck that counts kana words

Here a sentence is i+1 only when every kana word in it is taught too (それ, もう, する), as in
Manabi. Loanwords and names in katakana aren't counted. Each sentence is read by Sudachi as well
as IPADIC, which misreads some kana words (すっげえ as する), so this needs `sudachipy` and
`sudachidict_core` too. A line where the card's kana word is part of another word (まず in マズい,
する in かまして) isn't one of it. A sentence where the card's word is only part of a set pattern
(ならない in しなきゃならない, "must") loses to one that shows what the word means. Import it into
its own Anki profile: it shares its note types with the deck above.

```bash
# 1. Add cards for the kana words said in at least 10 lines and in Jiten's top 10,000,
#    each after the deck words Jiten has as commoner
python3 tools/kana_cards.py --out build/curriculum_kana.json

# 2. Candidates and choice as in steps 1–3 above, with --count-kana. Hand-chosen sentences go in
#    as candidates first; --max-defer-levels holds a word back until its sentence is i+1
python3 tools/telly_candidates.py --count-kana --curriculum build/curriculum_kana.json --out data/i1_candidates_kana.jsonl
python3 tools/sentence_overrides.py --write-candidates data/i1_candidates_hand.jsonl \
  --overrides data/i1_overrides.json data/i1_overrides_kana.json \
  --sentences data/i1_candidates.jsonl data/i1_candidates_nadeshiko.jsonl data/i1_candidates_kana.jsonl
python3 tools/apply_i1_sentences.py --curriculum build/curriculum_kana.json --count-kana --max-defer-levels 10 \
  --sentences data/i1_candidates_hand.jsonl data/i1_candidates_kana.jsonl --out build/curriculum_i1_kana.json

# 3. Cut and check the audio as in steps 4–5. --openrouter hears the clips with a model on
#    OpenRouter (OPENROUTER_API_KEY) in place of whisper.cpp
python3 tools/check_audio.py --curriculum build/curriculum_i1_kana.json --sentences data/i1_candidates_kana.jsonl \
  --openrouter microsoft/mai-transcribe-2 --out data/i1_rejected_kana.json

#    Neither IPADIC nor Sudachi can tell which of the kana words that sound alike a line says
#    (ひく "run over", or the ひく of 風邪ひく), so a model on OpenRouter checks each kana card's line.
#    Run step 2 again with --reject-lines data/i1_rejected_lines.json, until none fail
python3 tools/check_sense.py --curriculum build/curriculum_i1_kana.json

# 4. Put back hand-chosen sentences and translations only on cards that kept them, then steps
#    7–10 with --curriculum build/curriculum_i1_kana.json. data/i1_overrides_kana.json holds this
#    deck's own, which take the place of the main deck's
python3 tools/sentence_overrides.py --curriculum build/curriculum_i1_kana.json --if-kept \
  --overrides data/i1_overrides.json data/i1_overrides_kana.json

# 5. Give every piece of grammar the word count leaves out (particles, endings, helper verbs,
#    prefixes and suffixes) a short note on the card, asked of a model on OpenRouter once and
#    kept in data/grammar_notes.json. It first rewrites the dictionary's notes for their sentence,
#    and drops a note on part of a word already taught (the から of これから)
python3 tools/grammar_notes.py --curriculum build/curriculum_i1_kana.json
```

> [!CAUTION]
> **Don't publish a deck built this way.** Its sentences and audio are lines from copyrighted shows, and Nadeshiko's terms forbid sharing what its API returns. The word recordings are copyrighted too. `data/` and `build/` are ignored by git, and `dist/Kukkiri.apkg` stays the deck without sentences or audio. See [LICENSE](LICENSE).

### Kukkiri Gate Options (`addon/kukkiri_gate/config.json`)

See [`addon/kukkiri_gate/config.md`](addon/kukkiri_gate/config.md) for all configurable options (`guru_interval_days`, `require_both_meaning_and_reading`, `count_mature_other_decks`, `twin_picker_lapse_threshold`, `font_randomization_enabled`, `protect_personal_notes`, etc.).

</details>

---

## Credits

- **KANJIDIC2 & JMdict:** EDRDG (CC BY-SA 4.0)
- **Manabi v1.9.1:** [fafner8/Manabi](https://github.com/fafner8/Manabi)
- **Jiten Global Frequency:** [jiten.moe](https://jiten.moe/) (CC BY-SA 4.0)
- **Pitch Accent:** [Kanjium](https://github.com/mifunetoshiro/kanjium) (CC BY-SA 4.0)
- **Kanji DB &amp; Card Design Inspiration:** [Kiku](https://github.com/youyoumu/kiku), [Lapis](https://github.com/donkuri/lapis), [Senren](https://github.com/BrenoAqua/Senren)
- **Kani (Anti-Kanji-Blindness &amp; Jiten Ranks):** [bee-san/kanji_anki](https://github.com/bee-san/kanji_anki)
- **Grammar Explanations & Deep Links:** [Bee’s Ultimate Grammar Dictionary](https://bee-san.github.io/bees-ultimate-grammar-dictionary/)
- **RWKV Anki Fork:** [JSchoreels/anki](https://github.com/JSchoreels/anki)
- **Inspiration:** WaniKani, [Portego-00/Kakehashi](https://github.com/Portego-00/Kakehashi), Kaishi 1.5k
