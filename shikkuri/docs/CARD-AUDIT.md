# Card audit

## After the rewrite

Everything below "Before" was fixed in the rewrite that followed this audit:

| | Before | After |
|---|---|---|
| Catch sentences | 156 (4 per point) | 319 (8–10 per point; 254 NINJAL) |
| Meet sentences | 2 per point, reused by Catch | 2 per point of its own (78) |
| Build | 8 points, 1 fixed sentence each | all 39 points, 3 rotating sentences each (117), 81 "close" forms |
| Right option strictly longest | 53% | 14%, and `make check` caps it at 40% per point |
| Wrong options with no twin or `trap` | 39% | 0 (`make check` refuses them) |
| Questions quoting Japanese | 6 | 0 (refused) |
| Tell-apart items | 21, 4 of 7 sets on the last two days | 37, one set per slot |

- **Concept bugs fixed.** ないで now teaches both "please don't" and "without doing", and ずに is the written form of the second. ている has result-state sentences. The "might rain" Build puts でしょう and 降りそう in `close`. もらう is no longer glossed "asked to". ている/てある has a 開いている item. The のに/ても punctuation item is gone.
- **Giveaway words.** A scan for the cues named below finds only mild ones (全部 with てしまう, どうやら with らしい, one stated cause with ことになる, where the question asks something the cue doesn't settle).
- **Still needs a person:** a native speaker's read of the deck-written sentences (65 Catch, 117 Build, all Tell-apart), and a check on real AnkiMobile and AnkiDroid.

## Before (the audit of the first draft: 39 point notes, 93 cards)

Each Catch sentence was read against one question: **can someone who doesn't know the target grammar still pick the right answer?** If they can, the card checks reading skill, not grammar.

| Mark | Meaning | Count |
|---|---|---|
| ✅ | Only knowing the grammar gets you there | 121 |
| ⚠ cue | Another word in the sentence gives the answer away (たいてい, 一晩中, もし, いくら, によると, 危ないから…) | 25 |
| ✖ off | The answer depends on a different word or a reply, not the target | 4 |
| Ⓜ meta | The question names the form ("What is 寝ちゃう?"), which goes against "grammar unmarked on the front" | 6 |

That is 35 of 156 (about 22%) that don't really test the point. These are my judgements, not measured results.

Measured across all items:
- The right option is the strictly longest of the three in **82 of 156** items (53%; chance would be about 33%). A learner who always picks the longest answer scores better than chance.
- **123 of 312** wrong options (39%) aren't a twin reading. Many are just the opposite meaning ("They bought nothing", "Run faster", "The dog said so"), which a vocabulary-only reader can rule out.

## Per card

### ている (pos 1)
1. 飛んでいます ⚠ cue: 今 decides it. A wrong option that is the *result* reading ("has landed") would work better.
2. 行っている ⚠ cue: たいてい marks the habit.
3. している ✅ Good: an ongoing job, not a current action.
4. 降っていました ⚠ cue: 一晩中.
- **Gap:** no sentence tests the result reading (結婚している, 来ている, 知っている). That is the classic learner error, and it is only mentioned in the Meet notes.

### てある (pos 8)
1–4 ✅ The strongest point in the deck. Every wrong option is a real twin reading.

### てしまう (pos 2)
1. こぼしてしまった ⚠ Spilling on a new shirt is obviously regret.
2. 出してしまおう ✅ Good: the completion reading.
3. 寝ちゃう Ⓜ "What is 寝ちゃう?" names the form. Turn it into a comprehension question.
4. 飲んじゃった ✅ (全部 helps, but ちゃった still matters).

### ておく (pos 3)
1. 買っておきましょう ⚠ "The staff will come back tired" gives the purpose.
2. ✅ 3. つけとく ✅ Good: leave as is, on purpose.
4. 寝させておこう ✅ It also needs causative させる, which hasn't been taught. It's harder than its position suggests.

### てみる (pos 4)
1. 履いてみて ⚠ サイズが合うかどうか states the purpose.
2. ✅ 3. ✅ (the "watch for days" wrong option is weak)
4. 書いてみました ✅ Good: modest framing.

### たい (pos 5)
1–3 ✅ (3 is a good inference)
4. 習いたがっている ✅ 娘が gives most of it, but たがる vs たい is the right contrast.

### なければならない (pos 6)
1 ✅ 2. 帰らなきゃ Ⓜ "What does 帰らなきゃ mean?" 3 ✅ 4 ✅

### てもいい (pos 7)
1 ✅ 2 ✅
3. 食べてもいい？ ✖ off: the answer comes from Mum's だめ, not from てもいい.
4. 狭くてもいい ✅ Good: concession.

### てはいけない (pos 12)
1 ✅
2. 飲んではいけません ✖ off: the answer is the doctor's てもいい, the *twin*.
3 ✅
4. 入ってはいけません ⚠ 危ないから.

### ほうがいい (pos 9)
1–4 ✅ Excellent. Items 1 and 3 target "the た isn't past".

### ないで (pos 13)
1. ⚠ "That's my cake". 2. ⚠ 危ないから. 3 ✅ 4. ⚠ 無理しないで reads as a stock phrase.
- **Concept bug:** this point teaches only "please don't". ずに (pos 20) is then defined as "the formal form of ないで", but it replaces the *other* ないで (without doing: 閉めないで出かけた), which is never taught. Two wrong options already hint at that use.

### すぎる (pos 10)
1. ⚠ おなかが痛い. 2. ⚠ "buy a smaller one". 3. 気にしすぎない ✅ good nuance. 4. ⚠ 後悔.
- All four wrong options are just opposites ("didn't eat enough", "too small", "bought nothing"). This is the weakest point.

### やすい (pos 11)
1–4 ✅ The 安い (cheap) trap in item 1 is excellent.

### にくい (pos 16)
1 ✅ 2 ✅
3. 使いにくかった ✖ off: the answer comes from 今はすっかり慣れた.
4 ✅

### ながら (pos 14)
1. 見ながら ✅ Good: tests that the main action comes second.
2. ⚠ 3. ✅ 4. ⚠
- Most wrong options are just "not at the same time". Nothing tests the same-person rule or the main-action rule after item 1.

### まま (pos 19)
1–4 ✅ (2 is slightly cued by 冷めると)

### ずに (pos 20)
1–4 ✅ But see the ないで concept bug above.

### てあげる / てくれる / てもらう (pos 15, 17, 18)
All 12 ✅ Who-did-what-for-whom is exactly the right question.
- **Accuracy:** two wrong options gloss もらった as "asked to" (くれる 1, あげる 1). もらう doesn't imply asking. Reword.

### たら (pos 21)
1 ✅ 2. 当たったら ⚠ もし. 3. 飲んだら？ ✅ good suggestion reading. 4 ✅

### と (pos 26)
1 ✅ (the "if someone wants it" option is weak) 2 ✅ 3 ✅ 4 ✅

### なら (pos 31)
1. 留学するなら ✅ Excellent: the order of events.
2 ✅ 3 ✅
4. ✅ ("Always | と" is a weak wrong option)

### ても (pos 27)
1. 待っても ⚠ いくら. 2 ✅
3. 泣いても笑っても Ⓜ It's a set phrase, not the core meaning, and the question names it. Replace.
4 ✅

### のに (pos 32)
1 ✅ 2 ✅ 3. 新しいのに ⚠ The content alone gives the mismatch. 4 ✅

### かもしれない (pos 22)
1 ✅ 2 ✅ 3. Ⓜ-ish (names the form, but the pragmatic modesty use is worth teaching) 4 ✅
- **Build contradicts the deck:** "It might rain" accepts でしょう, だろう and 降りそう as fully right ("All are natural here"). But でしょう's own Catch card says it is *stronger* than かもしれない. Accepting them undoes the certainty scale.

### に違いない (pos 28)
1–4 ✅ Good evidence-source wrong options.

### はずだ (pos 23)
1–4 ✅ (3, はずだった, is a good one)

### そうだ looks (pos 24)
1–4 ✅ Excellent.

### そうだ hear (pos 29)
1. ⚠ によると. 2. ⚠ さっき連絡がありました. 3 ✅ good. 4 ✅

### らしい (pos 34)
1. ⚠ 道が濡れている. 2 ✅ 3 ✅ 4. ⚠ "The dog said so" is a throwaway option.
- The らしい vs そうだ (hear) line is still fuzzy. The twin note says only "sounds less sure".

### でしょう (pos 25)
1 ✅ 2 ✅ good (the rising-tone "right?" use).
3. 届いたでしょう ✖ off: もし…ていたら decides it.
4. ⚠ "A wish for heat" is a throwaway option.

### ことにする (pos 30)
1–4 ✅

### ことになる (pos 35)
1 ✅ 2 ✅ 3. ⚠ 雨のため. 4. ⚠ 父の病気で. (These are all deck-written: NINJAL has 0 sentences for this point.)

### ようにする / ようになる / ように (pos 33, 38, 39)
All ✅. ように 4 (食べやすいように) recycles やすい nicely. ようにする 2 has a clumsy wrong option.

### っけ (pos 36)
1–3 ✅ 4. Ⓜ "Why the past tense?" It's a good point, but it's a grammar question, not comprehension.

### のだ (pos 37)
1 ✅ 2. Ⓜ "Why the のです?" 3 ✅ 4 ✅

## Contrast sets (7 cards, 21 items)
- **They bunch up at the end.** Four of the seven land at positions 37.5–39.5 (two are clamped to the same final slot), so they all show up in the last two days.
- Each set has a fixed 3 items, and 15 of the 21 items have only two options (a 50% guess).
- ている/てある contrasts 開けている with 開けてある. The confusion learners actually have is 開いている (intransitive) vs 開けてある, which the Meet notes raise but no card tests.
- のに/ても item 2 (せっかく作…) is decided by the final 。, a punctuation trick, not by meaning.
- たら/と/なら, the giving trio, and ことにする/なる are solid.

## Build (8 cards)
- Only 8 of 38 points have one, and each has a **single fixed sentence**. After two reviews it is recall of one memorised string, not producing the grammar.

## Meet
- It shows Catch sentences 1 and 2 with translations. Those same two sentences are half of the Catch pool, so half of all Catch reviews reuse a sentence the learner has already seen translated.
- The "Where English misleads" box just shows the English glosses. Either rename it or write real warnings in it (e.g. "has done" ≠ てしまう).
