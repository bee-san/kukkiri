# Kukkiri Gate Configuration

- **`deck_name`**: Name of your Kukkiri deck (`"Kukkiri"`).
- **`wk_lock_enabled`**: Keep new vocab cards suspended (`kukkiri::locked`) until all their constituent kanji reach Guru.
- **`guru_interval_days`**: Minimum review interval in days for a kanji card to count as Guru (default `5`).
- **`require_both_meaning_and_reading`**: Require both Kanji Meaning and Kanji Reading cards to reach Guru before unlocking vocab.
- **`treat_suspended_kanji_as_known`**: Treat manually suspended kanji cards as already known so skipping familiar kanji doesn't lock dependent vocab (default `true`).
- **`count_mature_other_decks`**: Give automatic Guru credit for kanji already mature in your other Anki decks (default `false`).
- **`other_deck_mature_days`**: Interval threshold in days for other-deck kanji credit (default `21`).
- **`auto_enable_twin_picker_on_lapses`**: Automatically activate a kanji's Twin Picker visual discrimination card when it lapses or fails repeatedly.
- **`twin_picker_lapse_threshold`**: Number of review lapses needed to activate Twin Picker (default `2`).
- **`twin_picker_again_threshold`**: Number of total `Again` answers (including during Learning, before a card graduates) needed to activate Twin Picker (default `3`; set `0` to disable).
- **`auto_retire_twin_picker`**: Automatically suspend activated Twin Picker cards once they reach maturity (default `true`).
- **`twin_picker_retire_days`**: Maturity interval in days at which Twin Picker cards are retired (default `21`).
- **`font_randomization_enabled`**: Default state for anti-kanji-blindness Japanese font randomization across Kanji, Twin Picker, and Vocab cards (default `true`; uses local real game/VN WOFF2/OTF fonts in `user_files/fonts/` plus system fonts).
- **`protect_personal_notes`**: Automatically back up and restore user-written `PersonalNotes` across deck `.apkg` re-imports, and enables the inline `+ Note` / `✎ Edit` editor right on the card back (default `true`).
- **`auto_sync_on_review_end`**: Automatically run Kukkiri Gate on profile open, after AnkiWeb sync, and when leaving a review session.
