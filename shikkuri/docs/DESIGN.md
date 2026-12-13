# Shikkuri design notes

Why the deck works the way it does, and what it doesn't do yet. The full reasoning, with sources, is in the design page and slide deck made alongside this code.

## The problem

Grammar decks teach you to recognise a card, not a pattern. One fixed sentence per card means that after a few reviews you remember that sentence, and the grammar isn't tested at all. English on the front trains translation, not reading. Look-alike patterns are drilled apart and never compared, so they stay confused.

## Decisions, and the evidence for each

| Decision | Why |
|---|---|
| **The card is the grammar point; the sentence rotates.** A seeded pick by note key and study day, so the front and back agree. | Retrieval practice transfers to new items when the practice items vary (Butler 2010; Pan & Rickard 2018, meta-analysis). With one sentence, you are rehearsing that sentence. |
| **Catch is comprehension first.** The question needs the grammar; options are meanings, not forms. | Practice is skill-specific: comprehension practice builds comprehension and production practice builds production (DeKeyser 1997; Shintani 2015). Most learners need to read and listen first. Structured-input tasks, where the form carries the meaning, beat output drills for comprehension and are as good for production (VanPatten & Cadierno 1993; Marsden & Chen 2011). |
| **Wrong answers are twin readings.** | Multiple choice with competitive lures improves retention of both the right answer and the lures (Little et al. 2012). A miss shows you what the twin means. Lures that vocabulary alone rules out teach nothing, so `make check` refuses a wrong option that names no twin (or `trap`, for a known misreading), and refuses a right option that stands out by length. |
| **Enough sentences that you can't learn the card instead of the grammar.** Eight or more Catch sentences per point, and Meet shows two sentences of its own. | With four sentences, two of them shown translated on Meet, the answers to a card can be memorised within a few months. Varied practice items are what make retrieval transfer (see above). |
| **Tell-apart cards come after both twins are met.** | Interleaving helps tell similar categories apart, but only after a short blocked introduction (Pan et al. 2019; Nakata & Suzuki 2019, on L2 grammar). |
| **The grammar is unmarked on the Catch front.** | In the wild nothing is highlighted. Noticing the form is part of the skill. |
| **Every point has a Build card, optional, with rotating sentences, and it accepts every natural answer.** | Production is a separate skill, and producing a form does more for retention than recognising it. Rejecting valid answers ("synonym hell") teaches the wrong lesson and makes people give up. A natural answer that means something else than the cue (でしょう for "might") isn't marked wrong either: the card says how it differs and asks for Hard, so the certainty scale isn't undone. It comes after Catch: producing a form you can't yet recognise is guessing. |
| **Order follows frequency and prerequisites, with twins spaced apart.** | Frequency gives the most reading payoff per card. Spacing twins avoids learning two confusable things at once. |
| **Cards retire.** | Once you catch a point reliably in varied sentences, more reviews cost more than they give. Long-term reading should take over. |

### What the evidence does not show

Spaced repetition is well established for vocabulary. For grammar, there is little evidence over months. Studies are short and mostly lab-based. Shikkuri uses Anki's scheduler because it is what people have, not because it is proven optimal for grammar.

## How it is built

```
content/*.yaml ─┐
dictionary corpus (pinned commit, SHA-256) ─┼─ build.py check ─ curriculum.plan ─ render ─ package ─ dist/Shikkuri.apkg
content/readings.json ─┘                                                                         └─ verify (re-import)
```

- `shikkuri/source.py`: the dictionary pin, fetching and verifying the corpus, and article URLs.
- `shikkuri/corpus.py`: headwords and every source's example sentences, with ruby parsed into `[text, reading]` segments. It also defines which sources may ship publicly.
- `shikkuri/content.py`: the YAML format, and `validate()`, which catches anything that would make a broken or misleading card.
- `shikkuri/curriculum.py`: order by prerequisite and then stage, with twins kept at least four points apart, and contrast sets placed six points after their last member, one per slot, running on past the last point rather than piling up there.
- `shikkuri/audio.py` and `tools/tts_audio.py`: optional sentence recordings (see below).
- `shikkuri/render.py`: fields and templates. The templates hold no content; each note carries a JSON pool, and `templates/core.js` renders it.
- `shikkuri/package.py`: notetypes and note GUIDs with fixed IDs (Kukkiri's scheme, so re-importing updates notes in place), due positions, export, and the re-import check.

The template JavaScript uses `var` and no modern syntax, so it runs in every Anki client. The front passes the chosen option to the back through `sessionStorage`, with a fallback to a window variable. `pycmd("ans")` flips the card on desktop; on mobile you flip it yourself.

## Known limitations

- **Sentence choice ignores how well you know the point.** Rotation goes by study day, not by interval or past misses. Weighting by misses would need an add-on.
- **Build unlocks at three weeks only with Kukkiri Gate**, on desktop (the unlocks sync to phones). Without it, deck order puts each Build card ten points after its Catch, a few days rather than three weeks.
- **Audio needs your ElevenLabs key.** `tools/tts_audio.py` records every card sentence with the voice Kukkiri uses, sending the furigana in kana so no kanji is misread (pitch accent can still be off). `build.py build --audio data/audio` then adds a ▶ button to each sentence that has a recording. Recordings aren't in git; whether to put them in the public release is your call (ElevenLabs' terms on a paid plan allow it).
- **Pilot size.** 38 points of a planned ~1,000 senses. `tools/count_frequency.py` and `make candidates` are there to pick the next ones.
- **Some points lack NINJAL sentences** (ことになる, the giving trio, てある, ようになる, わけだ, passive and causative). Their sentences are written for the deck and need a native check. So do all Build and Tell-apart sentences.
- **Two-way Tell-apart items.** A set of two look-alikes often has no honest third choice. Each review shows two items and counts only if both are right, so a pure guess passes a quarter of the time, not half.
