"""Stylesheet for the `kukkiri_kanji` note type."""

from __future__ import annotations

from kukkiri.templates.shared import SHARED_FONT_FACES_CSS

KIKU_TYPED_KANJI_CSS = SHARED_FONT_FACES_CSS + r"""
:root {
  --kwk-bg: oklch(97% 0.014 343.198);
  --kwk-surface: oklch(94.5% 0.022 343.2);
  --kwk-card: rgba(255, 255, 255, 0.82);
  --kwk-border: rgba(200, 30, 100, 0.22);
  --kwk-text: #4a2335;
  --kwk-muted: #7a4f63;
  --kwk-pink: #d82b73;
  --kwk-pink-soft: rgba(216, 43, 115, 0.12);
  --kwk-indigo: #5b3fa6;
  --kwk-indigo-soft: rgba(91, 63, 166, 0.12);
  --kwk-teal: #1d7a6c;
  --kwk-teal-soft: rgba(29, 122, 108, 0.12);
  --kwk-good: #2e8b57;
  --kwk-bad: #c0392b;
  --kwk-warn-bg: #fff3e6;
  --kwk-warn-border: #e67e22;
  --kwk-font-sans: "Inter", "SF Pro Display", "Hiragino Kaku Gothic ProN", "Noto Sans CJK JP", "Noto Sans JP", sans-serif;
  --kwk-font-serif: "Hiragino Mincho ProN", "Noto Serif CJK JP", "Noto Serif JP", "Yu Mincho", serif;
}

.nightMode, .night_mode {
  --kwk-bg: #1c1419;
  --kwk-surface: #271b23;
  --kwk-card: #2e2029;
  --kwk-border: rgba(244, 114, 182, 0.26);
  --kwk-text: #f9e6f0;
  --kwk-muted: #c8a2b6;
  --kwk-pink: #f472b6;
  --kwk-pink-soft: rgba(244, 114, 182, 0.18);
  --kwk-indigo: #a78bfa;
  --kwk-indigo-soft: rgba(167, 139, 250, 0.18);
  --kwk-teal: #5eead4;
  --kwk-teal-soft: rgba(94, 234, 212, 0.16);
  --kwk-good: #4ade80;
  --kwk-bad: #f87171;
  --kwk-warn-bg: #362218;
  --kwk-warn-border: #f59e0b;
}

* { box-sizing: border-box; }

body, .card {
  margin: 0;
  padding: 0;
  background: var(--kwk-bg) !important;
  color: var(--kwk-text);
  font-family: var(--kwk-font-sans);
  line-height: 1.45;
}

.kwk-wrap {
  max-width: 46rem;
  margin: 0 auto;
  padding: 18px 14px 36px;
}

.kwk-topbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-bottom: 14px;
}

.kwk-lvl {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.06em;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--kwk-surface);
  color: var(--kwk-muted);
  border: 1px solid var(--kwk-border);
}
.kwk-lvl-t2 { border-color: rgba(126, 87, 194, 0.45); color: var(--kwk-indigo); }
.kwk-lvl-t3 { border-color: rgba(38, 134, 155, 0.45); color: #1b6f82; }
.kwk-lvl-t4 { border-color: rgba(29, 138, 111, 0.48); color: var(--kwk-teal); }
.kwk-lvl-t5 { border-color: rgba(216, 43, 115, 0.5); color: var(--kwk-pink); background: var(--kwk-pink-soft); }
.kwk-lvl-t6 { border-color: rgba(224, 159, 31, 0.65); color: #9a6507; background: rgba(234, 179, 8, 0.14); }
.kwk-lvl-max {
  background: linear-gradient(135deg, #e09f1f, #e94b89);
  color: #fff !important;
  border-color: transparent;
  font-weight: 800;
  box-shadow: 0 0 12px rgba(234, 179, 8, 0.45);
}
.nightMode .kwk-lvl-t3, .night_mode .kwk-lvl-t3 { color: #67e8f9; }
.nightMode .kwk-lvl-t6, .night_mode .kwk-lvl-t6 { color: #fde047; background: rgba(251, 191, 36, 0.16); }

.kwk-badge {
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.09em;
  padding: 4px 12px;
  border-radius: 999px;
  color: #fff;
}
.kwk-badge-meaning { background: linear-gradient(135deg, #e94b89, #c81e64); }
.kwk-badge-reading { background: linear-gradient(135deg, #6d4ec4, #4c3399); }
.kwk-badge-twin    { background: linear-gradient(135deg, #1f8a78, #146658); }

.kwk-meta-top {
  font-size: 12px;
  color: var(--kwk-muted);
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  border-radius: 999px;
  padding: 2px 9px;
}

.kwk-hero {
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  border-radius: 16px;
  padding: 28px 16px;
  text-align: center;
  margin-bottom: 14px;
}

.kwk-hero-back {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 20px;
  padding: 18px 20px;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}
.kwk-hero-back.is-good {
  border: 2px solid var(--kwk-good);
  background: linear-gradient(rgba(46, 139, 87, 0.11), rgba(46, 139, 87, 0.11)), var(--kwk-surface);
  box-shadow: 0 0 0 3px rgba(46, 139, 87, 0.14);
}
.kwk-hero-back.is-bad {
  border: 2px solid var(--kwk-bad);
  background: linear-gradient(rgba(192, 57, 43, 0.11), rgba(192, 57, 43, 0.11)), var(--kwk-surface);
  box-shadow: 0 0 0 3px rgba(192, 57, 43, 0.14);
}
.nightMode .kwk-hero-back.is-good, .night_mode .kwk-hero-back.is-good {
  background: linear-gradient(rgba(74, 222, 128, 0.12), rgba(74, 222, 128, 0.12)), var(--kwk-surface);
  box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.16);
}
.nightMode .kwk-hero-back.is-bad, .night_mode .kwk-hero-back.is-bad {
  background: linear-gradient(rgba(248, 113, 113, 0.13), rgba(248, 113, 113, 0.13)), var(--kwk-surface);
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.16);
}

.kwk-kanji {
  font-family: var(--kwk-font-serif);
  font-size: clamp(5.2rem, 18vw, 7.5rem);
  line-height: 1.08;
  font-weight: 500;
  color: var(--kwk-text);
  user-select: text;
}
.kwk-kanji-sm {
  font-size: clamp(4.2rem, 14vw, 5.8rem);
}

.kwk-answer-col {
  text-align: center;
  min-width: 12rem;
}

.kwk-primary-ans {
  font-size: 28px;
  font-weight: 800;
  margin-top: 6px;
  color: var(--kwk-text);
}
.kwk-primary-rdg {
  font-family: var(--kwk-font-serif);
  font-size: 34px;
}
.kwk-kw-sub {
  margin-top: 6px;
  font-size: 16px;
  color: var(--kwk-muted);
}

/* Typed input matching kiku_typed */
.kwk-type-wrap {
  text-align: center;
  padding: 6px 0 12px;
}
.kwk-type-hidden { display: none; }
.kwk-front-verdict { text-align: center; }

#typeans {
  width: min(92%, 22rem);
  padding: 10px 14px;
  border: 2px solid rgba(200, 30, 100, 0.35);
  border-radius: 10px;
  font-size: 22px;
  text-align: center;
  color: #242523;
  background: rgba(255, 255, 255, 0.88);
  outline: none;
  font-family: var(--kwk-font-sans);
}
.kwk-mode-reading #typeans { border-color: rgba(91, 63, 166, 0.4); }
#typeans:focus { border-color: var(--kwk-pink); box-shadow: 0 0 0 3px var(--kwk-pink-soft); }
.kwk-mode-reading #typeans:focus { border-color: var(--kwk-indigo); box-shadow: 0 0 0 3px var(--kwk-indigo-soft); }
.nightMode #typeans, .night_mode #typeans { background: #181016; color: #f9e6f0; }

/* Verdicts matching kiku_typed */
.tmw-verdict {
  display: inline-block;
  margin: 2px auto 4px;
  padding: 7px 16px;
  border-radius: 10px;
  font-size: 20px;
  font-weight: 700;
}
.tmw-verdict.good { color: #fff; background: #2e8b57; }
.tmw-verdict.bad  { color: #fff; background: #c0392b; }
.tmw-verdict.bad s { text-decoration-thickness: 2px; }
.tmw-verdict.info { color: #fff; background: #5b3fa6; font-size: 15px; }
.tmw-verdict.none { opacity: 0.72; background: rgba(127, 127, 127, 0.16); font-size: 16px; }
.tmw-mark { margin-right: 8px; }
.kwk-v-sub { font-size: 13px; font-weight: 500; opacity: 0.9; }

.tmw-romaji {
  margin-top: 2px;
  font-family: ui-monospace, Consolas, monospace;
  font-size: 15px;
  opacity: 0.72;
}

.kwk-alts {
  margin-top: 8px;
  font-size: 14px;
  line-height: 2;
  text-align: center;
}
.tmw-alts-label { margin-right: 6px; opacity: 0.65; font-size: 12px; }
.tmw-alt {
  display: inline-block;
  margin: 0 3px;
  padding: 0 8px;
  border: 1px solid var(--kwk-border);
  border-radius: 6px;
  background: var(--kwk-card);
}
.tmw-hit { color: var(--kwk-good); font-weight: 700; border-color: var(--kwk-good); }

/* Lookalike Trap Alert Banner */
.kwk-trap-banner {
  background: var(--kwk-warn-bg);
  border: 2px solid var(--kwk-warn-border);
  border-radius: 14px;
  padding: 14px 16px;
  margin-bottom: 14px;
  text-align: left;
}
.kwk-trap-banner.is-meaning {
  background: linear-gradient(rgba(29, 122, 108, 0.11), rgba(29, 122, 108, 0.11)), var(--kwk-surface);
  border-color: var(--kwk-teal);
}
.kwk-trap-head {
  font-size: 15px;
  font-weight: 800;
  color: #b45309;
  margin-bottom: 4px;
}
.kwk-trap-banner.is-meaning .kwk-trap-head { color: var(--kwk-teal); }
.nightMode .kwk-trap-head, .night_mode .kwk-trap-head { color: #fbbf24; }
.nightMode .kwk-trap-banner.is-meaning .kwk-trap-head, .night_mode .kwk-trap-banner.is-meaning .kwk-trap-head { color: var(--kwk-teal); }
.kwk-trap-sub { font-size: 14px; margin-bottom: 8px; }
.kwk-trap-kanji {
  font-family: var(--kwk-font-serif);
  font-size: 22px;
  font-weight: 700;
  padding: 0 3px;
}
.kwk-trap-note {
  font-size: 14px;
  font-weight: 600;
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.55);
}
.nightMode .kwk-trap-note, .night_mode .kwk-trap-note { background: rgba(0, 0, 0, 0.28); }
.kwk-trap-diff {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 14px;
}

/* Section cards */
.kwk-card-sec {
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  border-radius: 14px;
  padding: 12px 14px;
  margin-bottom: 12px;
}

.kwk-sec-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.kwk-sec-title {
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--kwk-muted);
}

/* Component chips */
.kwk-comp-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}
.kwk-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 8px;
  background: var(--kwk-card);
  border: 1px solid var(--kwk-border);
  font-size: 14px;
}
.kwk-chip-sm { padding: 2px 7px; font-size: 12px; }
.kwk-chip-g { font-family: var(--kwk-font-serif); font-size: 1.25em; font-weight: 700; }
.kwk-chip-n { color: var(--kwk-muted); font-size: 0.9em; }
.kwk-chip-diff { border-color: var(--kwk-pink); background: var(--kwk-pink-soft); }
.kwk-chip-diff .kwk-chip-g { color: var(--kwk-pink); }
.kwk-chip-twin { border-color: var(--kwk-indigo); background: var(--kwk-indigo-soft); }
.kwk-chip-twin .kwk-chip-g { color: var(--kwk-indigo); }
.kwk-chip-shared { opacity: 0.72; }

/* Readings row */
.kwk-rdg-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}
.kwk-rdg-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 10px;
  background: var(--kwk-card);
  border: 1px solid var(--kwk-border);
}
.kwk-rdg-pill.is-hit { border: 2px solid var(--kwk-good); }
.kwk-rdg-kind {
  font-size: 10px;
  font-weight: 800;
  padding: 1px 5px;
  border-radius: 4px;
  color: #fff;
}
.kwk-rdg-on  .kwk-rdg-kind { background: var(--kwk-indigo); }
.kwk-rdg-kun .kwk-rdg-kind { background: var(--kwk-pink); }
.kwk-rdg-txt { font-family: var(--kwk-font-serif); font-size: 19px; font-weight: 600; }
.kwk-rdg-rom { font-family: ui-monospace, Consolas, monospace; font-size: 12px; color: var(--kwk-muted); }
.kwk-rdg-pct { font-size: 11px; font-weight: 700; color: var(--kwk-muted); background: var(--kwk-surface); padding: 1px 5px; border-radius: 999px; }

/* Visual Twin Grid */
.kwk-tw-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(13.5rem, 1fr));
  gap: 10px;
}
.kwk-tw-card {
  background: var(--kwk-card);
  border: 1px solid var(--kwk-border);
  border-radius: 12px;
  padding: 10px 12px;
  text-align: left;
}
.kwk-tw-card.is-trapped {
  border: 2px solid var(--kwk-warn-border);
  background: var(--kwk-warn-bg);
}
.kwk-tw-card.is-meaning.is-trapped {
  border-color: var(--kwk-teal);
  background: linear-gradient(rgba(29, 122, 108, 0.12), rgba(29, 122, 108, 0.12)), var(--kwk-surface);
}
.kwk-tw-kind-badge {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.03em;
  vertical-align: middle;
  color: var(--kwk-teal);
  background: var(--kwk-teal-soft);
  border: 1px solid rgba(29, 122, 108, 0.3);
}
.kwk-tw-top {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}
.kwk-tw-char {
  font-family: var(--kwk-font-serif);
  font-size: 36px;
  line-height: 1;
  font-weight: 500;
}
.kwk-tw-kw { font-size: 15px; font-weight: 700; }
.kwk-tw-rdg { font-size: 12px; color: var(--kwk-muted); }
.kwk-tw-note { font-size: 12px; color: var(--kwk-text); opacity: 0.9; line-height: 1.35; }
.kwk-tw-diffs { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; font-size: 12px; }

/* Inline Drill Twins */
/* Anki's reviewer gives every button "margin: 1em .5em", and its ".fancy button" a drop shadow that draws
   arcs through borderless buttons; ".card " lifts the rules below above its ".isWin button" (12 px) and
   "button:hover" (grey) rules */
.card button, .card button:hover { margin: 0; box-shadow: none; }
.card .kwk-drill-btn {
  border: 1px solid var(--kwk-pink);
  background: var(--kwk-pink-soft);
  color: var(--kwk-pink);
  font-weight: 700;
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 999px;
  cursor: pointer;
}
.kwk-drill-box {
  background: var(--kwk-card);
  border: 1px dashed var(--kwk-pink);
  border-radius: 12px;
  padding: 12px;
  margin-bottom: 10px;
  text-align: center;
}
.kwk-drill-prompt { font-size: 15px; margin-bottom: 10px; }
.kwk-drill-rdg { color: var(--kwk-muted); }
.kwk-pick-row { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; }
.card .kwk-pick-tile {
  font-family: var(--kwk-font-serif);
  font-size: 34px;
  width: 58px;
  height: 58px;
  border-radius: 12px;
  border: 2px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-text);
  cursor: pointer;
}
.card .kwk-pick-tile.is-correct {
  border-color: var(--kwk-good);
  background: linear-gradient(rgba(46, 139, 87, 0.20), rgba(46, 139, 87, 0.20)), var(--kwk-surface);
}
.card .kwk-pick-tile.is-wrong {
  border-color: var(--kwk-bad);
  background: linear-gradient(rgba(192, 57, 43, 0.16), rgba(192, 57, 43, 0.16)), var(--kwk-surface);
  color: var(--kwk-muted);
}
.kwk-drill-fb { margin-top: 8px; min-height: 20px; font-size: 13px; font-weight: 700; }
.kwk-fb-ok  { color: var(--kwk-good); }
.kwk-fb-bad { color: var(--kwk-bad); }
.kwk-drill-done { font-weight: 700; color: var(--kwk-good); }
.card .kwk-drill-again { margin-left: 8px; border: 1px solid var(--kwk-border); background: var(--kwk-surface); color: var(--kwk-text); border-radius: 6px; padding: 2px 8px; cursor: pointer; }

/* Card 3: Twin Picker Front */
.kwk-twin-prompt-card {
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  border-radius: 16px;
  padding: 20px 16px;
  text-align: center;
  margin-bottom: 16px;
}
.kwk-twin-prompt-label { font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--kwk-muted); }
.kwk-twin-prompt-kw { font-size: 32px; font-weight: 800; margin-top: 4px; }
.kwk-twin-prompt-rdg { font-family: var(--kwk-font-serif); font-size: 20px; color: var(--kwk-muted); margin-top: 2px; }

.kwk-picker-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(5.2rem, 1fr));
  gap: 12px;
  max-width: 22rem;
  margin: 0 auto 14px;
}
/* Grid-scoped so Anki's ".isWin button { font-size: 12px }" can't shrink the kanji */
.kwk-picker-grid .kwk-picker-btn {
  font-family: var(--kwk-font-serif);
  font-size: 52px;
  line-height: 1.2;
  margin: 0;
  padding: 14px 8px;
  border-radius: 14px;
  border: 2px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-text);
  cursor: pointer;
  position: relative;
}
.kwk-picker-grid .kwk-picker-num {
  position: absolute;
  top: 6px;
  left: 10px;
  font-family: system-ui, sans-serif;
  font-size: 14px;
  line-height: 1;
  color: var(--kwk-muted);
}
.kwk-picker-btn:hover { border-color: var(--kwk-teal); }
.kwk-picker-btn.is-correct {
  border-color: var(--kwk-good);
  background: linear-gradient(rgba(46, 139, 87, 0.20), rgba(46, 139, 87, 0.20)), var(--kwk-surface);
}
.kwk-picker-btn.is-wrong {
  border-color: var(--kwk-bad);
  background: linear-gradient(rgba(192, 57, 43, 0.16), rgba(192, 57, 43, 0.16)), var(--kwk-surface);
  color: var(--kwk-muted);
}
.kwk-picker-fb { text-align: center; min-height: 44px; }
.kwk-picker-fb:not(:empty) {
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  border-radius: 14px;
  padding: 12px 14px;
  max-width: 28rem;
  margin: 0 auto;
}
.kwk-picker-comps { margin-top: 8px; }
.kwk-picker-tip { margin-top: 6px; font-size: 13px; color: var(--kwk-text); line-height: 1.45; }

/* Anchor words */
.kwk-word-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.kwk-word-pill {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 10px;
  background: var(--kwk-card);
  border: 1px solid var(--kwk-border);
  text-align: left;
}
.kwk-word-pill.has-audio { cursor: pointer; transition: border-color 0.14s ease; }
.kwk-word-pill.has-audio:hover { border-color: var(--kwk-pink); }
.card .kwk-word-play {
  width: 24px;
  height: 24px;
  border-radius: 999px;
  border: 1px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-pink);
  font-size: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 0 0 1px;
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 0.14s ease, color 0.14s ease;
}
.card .kwk-word-play:hover, .card .kwk-word-play.is-playing {
  background: var(--kwk-pink);
  border-color: var(--kwk-pink);
  color: #fff;
}
.kwk-word-expr { font-family: var(--kwk-font-serif); font-size: 20px; font-weight: 700; }
.kwk-word-rdg  { font-size: 14px; color: var(--kwk-pink); font-weight: 600; }
.kwk-word-pitch { font-size: 11px; color: var(--kwk-muted); font-variant-numeric: tabular-nums; opacity: 0.78; }
.kwk-word-def  { font-size: 13px; color: var(--kwk-muted); }

/* Font shuffle button + badge + personal notes */
.card .kwk-font-btn {
  font-size: 11px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 999px;
  border: 1px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-muted);
  cursor: pointer;
}
.card .kwk-font-btn.is-on {
  border-color: var(--kwk-pink);
  background: var(--kwk-pink-soft);
  color: var(--kwk-pink);
}
.kwk-font-pill {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  color: var(--kwk-muted);
}
.kwk-pnote-sec { border-left: 3px solid var(--kwk-pink); text-align: left; }
.kwk-pnote-body { font-size: 14px; line-height: 1.55; color: var(--kwk-text); white-space: pre-wrap; }
.card .kwk-pnote-btn {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px;
  border: 1px solid var(--kwk-border); background: var(--kwk-card); color: var(--kwk-muted); cursor: pointer;
}
.card .kwk-pnote-btn:hover { border-color: var(--kwk-pink); color: var(--kwk-pink); }
.kwk-pnote-editor { margin-top: 4px; }
.kwk-pnote-ta {
  width: 100%; border-radius: 9px; border: 1.5px solid var(--kwk-border);
  background: var(--kwk-card); color: var(--kwk-text); padding: 8px 10px;
  font-family: var(--kwk-font-sans); font-size: 14px; line-height: 1.5; resize: vertical; outline: none;
}
.kwk-pnote-ta:focus { border-color: var(--kwk-pink); box-shadow: 0 0 0 2px var(--kwk-pink-soft); }
.kwk-pnote-acts { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 7px; flex-wrap: wrap; }
.kwk-pnote-hint { font-size: 11px; color: var(--kwk-muted); }
.kwk-pnote-btns { display: inline-flex; gap: 6px; }
.card .kwk-pnote-cancel, .card .kwk-pnote-save {
  font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 8px; cursor: pointer;
}
.card .kwk-pnote-cancel { border: 1px solid var(--kwk-border); background: var(--kwk-surface); color: var(--kwk-muted); }
.card .kwk-pnote-save { border: 1px solid var(--kwk-pink); background: var(--kwk-pink); color: #fff; }
.kwk-pnote-add-wrap { display: flex; justify-content: center; margin-top: 4px; }
.card .kwk-pnote-add-btn {
  border: 1px dashed var(--kwk-border); background: var(--kwk-surface); color: var(--kwk-muted);
  font-size: 12px; font-weight: 600; padding: 5px 13px; border-radius: 999px; cursor: pointer;
}
.card .kwk-pnote-add-btn:hover { border-color: var(--kwk-pink); color: var(--kwk-pink); background: var(--kwk-pink-soft); }

/* Keisei (形声) Phonetic Component Badges */
.kwk-chip-phonetic { border-color: var(--kwk-teal); background: var(--kwk-teal-soft); }
.kwk-chip-ph {
  font-size: 10.5px; font-weight: 800; padding: 1px 6px; border-radius: 999px;
  background: var(--kwk-teal); color: #fff; letter-spacing: 0.03em;
}
.kwk-chip-ph.is-exc { background: var(--kwk-warn-border); }
.kwk-keisei {
  margin-top: 9px; padding: 7px 11px; border-radius: 9px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 6px 8px;
  font-size: 13px; line-height: 1.4; text-align: center;
  background: var(--kwk-teal-soft); border: 1px solid rgba(29, 122, 108, 0.32); color: var(--kwk-text);
}
.kwk-keisei.is-exc {
  background: var(--kwk-warn-bg); border-color: var(--kwk-warn-border);
}
.kwk-keisei-tag {
  font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em;
  padding: 2px 6px; border-radius: 5px; background: var(--kwk-teal); color: #fff;
}
.kwk-keisei.is-exc .kwk-keisei-tag { background: var(--kwk-warn-border); }
.kwk-keisei-g { font-family: var(--kwk-font-serif); font-size: 16px; }
.kwk-keisei-rdg { font-family: var(--kwk-font-serif); color: var(--kwk-teal); font-size: 14px; }
.kwk-keisei.is-exc .kwk-keisei-rdg { color: #b45309; }
.nightMode .kwk-keisei.is-exc .kwk-keisei-rdg, .night_mode .kwk-keisei.is-exc .kwk-keisei-rdg { color: #fcd34d; }
.kwk-keisei-stat { font-size: 12px; color: var(--kwk-muted); }
.kwk-keisei-fam { font-family: var(--kwk-font-serif); font-size: 15px; letter-spacing: 0.04em; }
"""
