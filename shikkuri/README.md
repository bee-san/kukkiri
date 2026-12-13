# Shikkuri (しっくり)

A Japanese grammar deck for Anki, in the Kukkiri family. *Shikkuri* is the feeling of something fitting just right. It is what a grammar point should feel like when you meet it in a sentence.

Kukkiri teaches kanji and words. Shikkuri teaches the grammar that holds them together. It is built on [Bee's Ultimate Grammar Dictionary](https://github.com/bee-san/bees-ultimate-grammar-dictionary), and every card links to that dictionary's full explanation.

> **Status: pilot.** 38 grammar points (39 notes: そうだ is split into "looks" and "I hear"), 7 tell-apart sets and 93 cards. Every card is marked *draft* until someone checks it by hand.

## Why another grammar deck

Most grammar decks are one sentence per card, with English on the front. You end up remembering the sentence, not the grammar. Shikkuri changes four things:

| | Usual grammar deck | Shikkuri |
|---|---|---|
| Card | One sentence | One grammar point; a **different sentence every review** |
| Question | Translate, or fill the gap from an English hint | **Catch**: a question only that grammar can answer. The wrong answers are the readings learners actually mix up. |
| Look-alikes | Separate cards that never meet | **Tell apart** cards for twins (ことにする/ことになる, たら/と/なら, そうだ/そうだ…) a few days after you've met both |
| Typing | One "right" answer; other natural answers bounce | **Build** is optional, and **any natural answer counts**. The back tells you which register each answer is in. |

The research behind each choice is in [docs/DESIGN.md](docs/DESIGN.md).

## The cards

- **Meet** (once): two sentences of its own and a guess about what the marked part does. Then the idea in one line, the shape, and where English misleads.
- **Catch** (the main card): one of eight or more real sentences, a question, 3–4 choices. The grammar is not marked on the front, so you have to find it, as you would in the wild. The back shows the grammar, the translation, and, if you picked a twin's reading, what that twin means.
- **Tell apart**: two sentences from the set, each with a gap and two or three look-alike forms. Pick the one that fits each; the back shows every version with ○/× and why. Good only if both were right.
- **Build** (optional, one per point): an English cue and a gap, from three or more rotating sentences. Type any natural way to fill it. If what you type is natural but says something else than the cue, the card tells you how it differs. It comes ten points after the point's Catch, so you recognise a form before you produce it. With the [Kukkiri Gate](../README.md#kukkiri-gate-optional-add-on) add-on it waits until that Catch card reaches a 21-day interval.

## Install

Download `Shikkuri.apkg` from the latest `shikkuri-v*` release and open it in Anki.

Recommended deck options (Anki can't ship these inside a deck):

- New card gather order: **Ascending position**. The deck's order is the curriculum.
- Bury new siblings and Bury review siblings: **on**. Meet and Catch of the same point then land on different days.
- New cards/day: **6** is plenty; grammar takes longer to settle than vocabulary.
- Not interested in production? With Kukkiri Gate, use **Tools → Kukkiri Gate → Toggle Shikkuri Build Cards**; the same item turns them back on. Without it, search `deck:Shikkuri card:Build` in the browser, select all and suspend.
- Want Build cards as soon as the deck order brings them, without the 21-day wait? **Toggle Shikkuri Build Lock**.

## Build it yourself

```sh
cd shikkuri
make install   # anki, PyYAML, fugashi + unidic-lite, pytest
make fetch     # pinned dictionary corpus, SHA-256 checked
make check     # validate content
make test
make deck      # dist/Shikkuri.apkg, then re-imported into an empty collection to verify it
```

`--corpus PATH` (on `build.py`) reads a local clone of the dictionary instead of `data/`.

Audio (optional, uses your ElevenLabs credits; the key is read from `ELEVENLABS_API_KEY` or Kukkiri's `.env`):

```sh
pip install elevenlabs python-dotenv
python tools/tts_audio.py --dry-run          # how many recordings are missing
python tools/tts_audio.py                    # record them into data/audio/
python build.py build --audio data/audio     # a ▶ button on every sentence with a recording
```

## Licences: what can be published

The dictionary gathers explanations and example sentences from 17 sources. Only two kinds of text may ship in the public deck:

- sentences from **NINJAL 日本語文型データベース** (CC BY 4.0, credited on each card), and
- text written for this deck (`src: deck`).

The other sources are commercial books and sites. `make check` refuses them in the public build. If you want them in your own copy, put them under `local/` (git-ignored) and run `make personal`. **Never share a personal build.** This is the same rule as Kukkiri's LICENSE for anime sentences.

## Adding grammar

See [docs/AUTHORING.md](docs/AUTHORING.md). In short: one YAML entry per point in `content/points/`, at least four Catch sentences, each wrong option tied to the twin it comes from, then `make readings words check test`.

`make candidates` writes `reports/candidates.csv`: every headword in the dictionary, with JLPT tags, source counts, NINJAL sentence counts, and whether the deck teaches it yet. `tools/count_frequency.py` counts grammar hits in subtitle files you have. The plan is about 1,000 senses, ordered by how often they appear.
