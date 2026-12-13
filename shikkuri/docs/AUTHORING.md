# Writing Shikkuri content

Content is YAML under `content/`. The build reads every `*.yaml` there and in `local/` (personal builds only). Each file can hold `points:` and `sets:`.

In `local/`, a file can also hold `extend:`, which adds Catch sentences from the commercial sources to a public point:

```yaml
extend:
  - point: te-aru
    catch:
      - {ja: ..., hl: ..., en: ..., src: dojg, q: ..., ok: ..., no: [...]}
```

`python build.py --personal readings` and `--personal words` write furigana and word lookups to `local/readings.json` and `local/words.json`, never to `content/`. Most sources give no furigana, so their sentences need `readings` too. The check refuses sentences the dictionary marks as AI-generated.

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
      english: although; even though   # the rough English glosses
      misleads: Optional. Where the English gloss leads learners wrong.
      examples:                    # 2 or more sentences of its own, shown with translations.
        - ja: …                     # Never reuse one of these in catch: Catch would then test
          hl: …                     # a sentence the learner has already seen translated.
          en: …
          src: ninjal
    catch:                         # 6 at least, 8 or more wanted
      - ja: ヒロ君は今日うちに遊びに来るって言ったのに、来なかった。
        hl: 言ったのに               # the grammar, as it appears in the sentence (highlighted on the back)
        en: Hiro said he'd come over to play today, but he didn't.
        src: ninjal                # ninjal (quoted exactly) | deck (written for the deck)
        q: What is the speaker's tone?   # English only: never quote or name the form
        ok: Let down, a bit hurt
        no:                        # 2 or 3 wrong options: "text | twin point id or trap | why it's wrong"
          - Calmly reporting it | to-cond | …
          - Worried it might happen | temo | のに reports something real.
    build:                         # 3 or more; they rotate like catch sentences
      - cue: Although I bought a new car, I'm too scared to drive it.
        before: 新しい車を買った
        answers: [のに]             # the form this card is about (first one is shown in the sentence)
        also: [けど, が, ものの]     # every other natural answer with the same meaning: these count as right
        close:                     # natural, but it means something else than the cue: shown, graded Hard
          - ても | ても is even if; it can't report something that really happened.
        after: 、事故が怖くて運転していない。
        why: Shown on the back.
        note: Shown when someone types an `also` form, e.g. which register it is.
    status: draft                  # draft | audited
```

### Rules that make a Catch card work

`make check` enforces the ones it can; the rest are for the author.

1. **The question must need the grammar.** Cover the highlighted part, or swap in its twin: if the right answer would still be obvious, rewrite. Good questions ask who did it, whether it happened, how sure the speaker is, which came first, or what the speaker feels.
2. **No giveaway words.** If a word elsewhere in the sentence decides the answer (たいてい for a habit, 今 for "right now", もし for a what-if, いくら for ても, によると for hearsay, 危ないから for a ban), either pick another sentence or ask about something that word doesn't settle.
3. **Don't let another part answer it.** If the answer comes from a reply (Mum's だめ) or another clause (今はすっかり慣れた), the card tests that, not the point.
4. **Ask in English, about meaning.** The question never quotes Japanese or names the form (checked).
5. **Every wrong option is a real misreading** (checked): what the sentence would mean with a twin form, tagged with that twin's id, or `trap` for a known misreading that isn't a point (安い "cheap" for やすい; "the た means past" for たほうがいい). Never a plain opposite of the content ("They bought nothing") that vocabulary alone rules out. Every wrong option has a `why`, shown when someone picks it.
6. **Length is no clue** (checked). The right option is never much longer than the others, and is the longest in at most 40% of a point's sentences. Write the wrong options as fully as the right one.
7. **Vary the sentences.** Different verbs, persons, tenses, spoken and written, and every use of the point (ている's ongoing *and* result-state readings). The point is to learn the grammar, not eight sentences.
8. **NINJAL sentences are quoted exactly.** `make check` looks each one up in the corpus. `python tools/sentences.py --point te-iru` lists every NINJAL sentence for a point and which are already used.

### Build cards: accept what a native speaker would accept

Never mark a natural answer wrong. List in `also` every form that fits the cue and the sentence with the same meaning: casual and polite forms, contractions (なきゃ, ちゃう, とく), and synonyms (けど/が/ものの). Use `note` to say how they differ (register, strength). A form that is natural Japanese but says something else than the cue (でしょう "probably" for a cue that says "might") goes in `close` with a line on how it differs: the card tells the learner, and asks them to press Hard. The grader ignores spacing, punctuation and katakana/hiragana differences. A learner who types something natural that isn't listed is told to press Good and report it. Add it when they do.

Write cues that pin the meaning down (who, when, how sure), and vary the sentences the same way as Catch.

### Read points: straight from the dictionary

`kind: read` marks a point built only from the dictionary's own text: real sentences, their
real translations and the dictionary's explanation. Its `catch` sentences carry `ja`, `hl`, `en`
and `src`, and nothing else: the card shows the sentence with the grammar marked and asks what
it says; the back shows the translation and the explanation. A read point needs at least 2 of
them, and Build is optional. Nothing on it is written by the deck, so nothing needs checking.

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

Every option must make a whole sentence that is clearly wrong or clearly different from the English, not just less likely. If two forms both fit, leave one out. A set needs 5 items or more, and every wrong option needs a `why`. Give three options where a third real look-alike fits (開いている beside 開けてある and 開けている); a two-way choice is a coin flip. Each review shows two items, so a set needs enough of them to keep pairs fresh. Decide items by meaning, never by punctuation. The card appears a few points after its last member; sets that would land past the end follow one a day.

### Sets from a comparison dictionary

A set with `source: <dictionary>` quotes that dictionary's own ○ (right) and × (wrong) sentence
pairs: the right form is `ok`, the wrong one is in `no` with the dictionary's reason as its `why`.
Such a set needs only 2 items and 1 member, since the forms it contrasts needn't all be points.
A commercial source keeps it in local/.

## Furigana

NINJAL sentences carry their own readings. For deck-written sentences, run `make readings`. It tags each new sentence once with UniDic and stores the result in `content/readings.json` (one sentence per line, so diffs are readable). It never overwrites an entry, so **check new lines by eye** and fix any wrong reading in place. `READING_FIXES` in `shikkuri/furigana.py` sets the learner-friendly reading for words the tagger reads formally (私 → わたし, 日本 → にほん, 明日 → あした).

Tapping a word on a card shows its JMdict entry. `make words` finds the words in each new sentence and stores them in `content/words.json` (it downloads JMdict to `data/` the first time). Like readings, it never overwrites an entry, so check new lines and fix or delete a wrong match. Grammar words are left out on purpose.

## Checklist

```sh
make readings   # if you wrote new deck sentences
make words      # the same, for tap-to-look-up
make check      # every error names the file, point and item
make test
make deck       # optional: build and re-import
```

Leave `status: draft` until someone other than the author has done every card in Anki. Then change it to `audited`.

Before a release, run `make native-check` and send `reports/native-check.csv` to a native speaker. It lists every deck-written sentence, and every answer a Build card accepts spelled out as a whole sentence, with columns for a verdict and a comment.
