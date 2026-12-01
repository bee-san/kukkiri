# Kukkiri Gate Configuration

- **`deck_name`**: Name of your Kukkiri deck (default: `"Kukkiri"`).
- **`wk_lock_enabled`**: When `true`, new `kukkiri::vocab` cards stay suspended (`kukkiri::locked`) until all their constituent kanji reach Guru.
- **`guru_interval_days`**: Minimum scheduled interval in days on Kanji cards to count as Guru (default: `5`).
- **`require_both_meaning_and_reading`**: Require both `Kanji Meaning` and `Kanji Reading` cards to reach Guru before unlocking vocab (default: `true`).
- **`count_mature_other_decks`**: If `true`, kanji already present in mature (`>= other_deck_mature_days`) cards in your other Japanese decks also count as unlocked.
- **`auto_enable_twin_picker_on_lapses`**: Automatically set `EnableTwinPicker = 1` on a kanji note if its Meaning or Reading card lapses `>= twin_picker_lapse_threshold` times (default: `true`, threshold `2`).
- **`auto_sync_on_review_end`**: Re-check unlocks automatically when finishing reviews, opening your profile, or syncing.
- **`level60_celebrated`**: Automatically set to `true` after showing your one-time Level 60 (`ばっちり 8K MAX`) completion popup.
