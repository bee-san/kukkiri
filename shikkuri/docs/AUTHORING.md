# Writing Shikkuri content

Content is YAML under `content/`. The build reads every `*.yaml` there and in `local/` (personal builds only). Each file can hold `points:` and `sets:`.

## A grammar point

```yaml
points:
  - id: noni                       # lowercase-with-hyphens; part of the note's GUID: never rename
    title: のに (although)          # shown on the card
    expression: のに                # must be a headword in the dictionary (the card links to it)
    jlpt: N4                       # N5..N1 or empty
    stage: 2                       # coarse ordering: 1 basics, 2 next, …
    register: neutral              # neutral | casual | formal
    requires: [temo]               # points that must come earlier
    twins:                         # look-alikes, and the one-line difference
      temo: ても is even if … のに is although, about something real …
    meet:
      idea: One sentence: what it does.
      shape: Plain form ＋ のに
      notes: Optional extra line.
      english: although; even though   # the English it maps to (and where that misleads)
      examples: [0, 1]             # which catch sentences the Meet card shows (default 0 and 1)
    catch:                         # 4 or more; 2 is the minimum
      - ja: ヒロ君は今日うちに遊びに来るって言ったのに、来なかった。
        hl: 言ったのに               # the grammar, as it appears in the sentence (highlighted on the back)
        en: Hiro said he'd come over to play today, but he didn't.
        src: ninjal                # ninjal (quoted exactly) | deck (written for the deck)
        q: What is the speaker's tone?
        ok: Let down, a bit hurt
        no:                        # 1-3 wrong options: "text | twin point id | why it's wrong"
          - Neutral reporting | | のに adds disappointment.
          - Worried it might happen | temo | のに reports something real.
    build:                         # optional typed production
      - cue: Although I bought a new car, I'm too scared to drive it.
        before: 新しい車を買った
        answers: [のに]             # the form this card is about (first one is shown in the sentence)
        also: [けど, が, ものの]     # every other natural answer: these count as right
        after: 、事故が怖くて運転していない。
        why: Shown on the back.
        note: Shown when someone types an `also` form, e.g. which register it is.
    status: draft                  # draft | audited
```

### Rules that make a Catch card work

1. **The question must need the grammar.** If you could answer it from the vocabulary or the translation, rewrite it. Good questions ask who did it, whether it happened, how sure the speaker is, which came first, or what the speaker feels.
2. **Wrong options are real misreadings.** Each wrong option should be what the sentence would mean with a twin form, and should name that twin. That turns a miss into a lesson: the back shows what the twin means.
3. **No giveaways.** Keep options about the same length. Don't make only the right one mention the grammar's English gloss.
4. **Vary the sentences.** Different verbs, persons, tenses, and spoken versus written. The point is to learn the grammar, not four sentences.
5. **NINJAL sentences are quoted exactly.** `make check` looks each one up in the corpus, so copy it from the dictionary page, including full-width numbers and 「」.

### Build cards: accept what a native speaker would accept

Never mark a natural answer wrong. List in `also` every form that fits the cue and the sentence: casual and polite forms, contractions (なきゃ, ちゃう, とく), and synonyms (けど/が/ものの). Use `note` to say how they differ (register, strength, nuance). The grader ignores spacing, punctuation and katakana/hiragana differences. A learner who types something natural that isn't listed is told to press Good and report it. Add it to `also` when they do.

## A tell-apart set

```yaml
sets:
  - id: tara-to-nara
    title: たら, と or なら
    members: [tara, to-cond, nara]   # point ids
    rule: One or two lines that decide every item.
    items:
      - before: 駅に
        ok: 着いたら | tara | First you arrive, then you call.
        no:
          - 着くと | to-cond | と can't be followed by a request.
          - 着くなら | nara | なら would mean call before you arrive.
        after: 、電話してください。
        en: Please call me when you get to the station.
```

Every option must make a whole sentence that is clearly wrong or clearly different from the English, not just less likely. If two forms both fit, leave one out. The card appears a few points after its last member.

## Furigana

NINJAL sentences carry their own readings. For deck-written sentences, run `make readings`. It tags each new sentence once with UniDic and stores the result in `content/readings.json` (one sentence per line, so diffs are readable). It never overwrites an entry, so **check new lines by eye** and fix any wrong reading in place. `READING_FIXES` in `shikkuri/furigana.py` sets the learner-friendly reading for words the tagger reads formally (私 → わたし, 日本 → にほん, 明日 → あした).

## Checklist

```sh
make readings   # if you wrote new deck sentences
make check      # every error names the file, point and item
make test
make deck       # optional: build and re-import
```

Leave `status: draft` until someone other than the author has done every card in Anki. Then change it to `audited`.
