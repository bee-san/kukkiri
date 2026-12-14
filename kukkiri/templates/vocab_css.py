"""Stylesheet for the `kukkiri_vocab` note type."""

from __future__ import annotations

from kukkiri.templates.shared import SHARED_FONT_FACES_CSS

KUKKIRI_VOCAB_CSS = SHARED_FONT_FACES_CSS + r""":root {
  --kv-bg: #f7f7f9;
  --kv-surface: #ffffff;
  --kv-surface-soft: #f0f1f5;
  --kv-border: rgba(20, 24, 34, 0.08);
  --kv-border-strong: rgba(20, 24, 34, 0.15);
  --kv-ink: #191b20;
  --kv-muted: #666c79;
  --kv-faint: #979da9;
  --kv-accent: #3b63d6;
  --kv-accent-soft: rgba(59, 99, 214, 0.09);
  --kv-good: #217a4a;
  --kv-bad: #c43c35;
  --kv-pitch-heiban: #3b63d6;
  --kv-pitch-atamadaka: #cf4545;
  --kv-pitch-nakadaka: #c7761b;
  --kv-pitch-odaka: #248258;
  --kv-diff-a: #3b63d6;
  --kv-diff-a-bg: rgba(59, 99, 214, 0.09);
  --kv-diff-b: #bf493c;
  --kv-diff-b-bg: rgba(191, 73, 60, 0.09);
  --kv-gram-line: rgba(59, 99, 214, 0.42);
  --kv-gram-active: rgba(59, 99, 214, 0.11);
  --kv-shadow: 0 12px 32px rgba(15, 18, 28, 0.14);
  --kv-font-sans: -apple-system, BlinkMacSystemFont, "Inter", "Hiragino Kaku Gothic ProN", "Noto Sans CJK JP", "Noto Sans JP", "Yu Gothic", sans-serif;
  --kv-font-jp: "Hiragino Mincho ProN", "Yu Mincho", "Noto Serif CJK JP", "Noto Serif JP", Georgia, serif;
}

.nightMode, .night_mode {
  color-scheme: dark;
  --kv-bg: #18191d;
  --kv-surface: #202228;
  --kv-surface-soft: #262931;
  --kv-border: rgba(255, 255, 255, 0.07);
  --kv-border-strong: rgba(255, 255, 255, 0.14);
  --kv-ink: #e8eaef;
  --kv-muted: #9399a6;
  --kv-faint: #676d7a;
  --kv-accent: #7da0fa;
  --kv-accent-soft: rgba(125, 160, 250, 0.13);
  --kv-good: #52c484;
  --kv-bad: #f06d66;
  --kv-pitch-heiban: #7da0fa;
  --kv-pitch-atamadaka: #f07575;
  --kv-pitch-nakadaka: #e8a75d;
  --kv-pitch-odaka: #5bc78e;
  --kv-diff-a: #7da0fa;
  --kv-diff-a-bg: rgba(125, 160, 250, 0.14);
  --kv-diff-b: #f08878;
  --kv-diff-b-bg: rgba(240, 136, 120, 0.14);
  --kv-gram-line: rgba(125, 160, 250, 0.5);
  --kv-gram-active: rgba(125, 160, 250, 0.16);
  --kv-shadow: 0 16px 40px rgba(0, 0, 0, 0.52);
}

* { box-sizing: border-box; }

body, .card {
  margin: 0;
  padding: 0;
  background: var(--kv-bg) !important;
  color: var(--kv-ink);
  font-family: var(--kv-font-sans);
  line-height: 1.55;
  text-align: left;
}

.kv-canvas {
  max-width: 44rem;
  margin: 0 auto;
  padding: 18px 20px 32px;
}

/* Quiet top corner metadata + preferences gear */
.kv-meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: var(--kv-muted);
  margin-bottom: 14px;
  padding: 5px 12px;
  border-radius: 999px;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  position: relative;
}
.kv-meta-right {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}
.kv-freq {
  font-variant-numeric: tabular-nums;
  color: var(--kv-muted);
  opacity: 0.78;
}
.card .kv-icon-btn {
  width: 34px;
  height: 34px;
  padding: 0; /* Anki pads every button 10 px a side, which squeezed the icon to a dot */
  border-radius: 8px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--kv-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
.card .kv-icon-btn:hover, .card .kv-icon-btn.is-open {
  background: var(--kv-surface);
  border-color: var(--kv-border-strong);
  color: var(--kv-ink);
}
.kv-prefs-pop {
  position: absolute;
  top: 32px;
  right: 0;
  width: 15.5rem;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border-strong);
  border-radius: 11px;
  box-shadow: var(--kv-shadow);
  padding: 10px 12px;
  z-index: 30;
  flex-direction: column;
  gap: 8px;
}
.kv-pref-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 12px;
  color: var(--kv-ink);
}
/* Anki's reviewer gives every button "margin: 1em .5em", and its ".fancy button" a drop shadow that draws
   arcs through borderless buttons; ".card " lifts the rules below above its ".isWin button" (12 px) and
   "button:hover" (grey) rules */
.card button, .card button:hover { margin: 0; box-shadow: none; }
.card .kv-pref-seg {
  display: inline-flex;
  background: var(--kv-surface-soft);
  border-radius: 6px;
  padding: 2px;
  gap: 2px;
}
.card .kv-pref-seg button {
  border: none;
  background: transparent;
  color: var(--kv-muted);
  font-size: 12px;
  padding: 2px 7px;
  border-radius: 4px;
  cursor: pointer;
}
.card .kv-pref-seg button.is-on {
  background: var(--kv-surface);
  color: var(--kv-ink);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
}

/* Front */
.kv-front-center {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border-strong);
  border-radius: 16px;
  box-shadow: 0 8px 28px rgba(15, 18, 28, 0.10);
  padding: 36px 24px 32px;
  gap: 24px;
}
.kv-front-word {
  font-family: var(--kv-font-jp);
  font-size: clamp(3.5rem, 12vw, 5.2rem);
  font-weight: 500;
  line-height: 1.15;
  letter-spacing: 0.03em;
  color: var(--kv-ink);
  text-align: center;
}
.kv-front-sent {
  margin-top: -12px;
  max-width: 34rem;
  font-family: var(--kv-font-jp);
  font-size: clamp(1.2rem, 4vw, 1.5rem);
  line-height: 1.7;
  color: var(--kv-ink);
  text-align: center;
}
.kv-front-sent b { color: var(--kv-accent); font-weight: 600; }
.kv-type-wrap { width: 100%; text-align: center; }
.kv-front-verdict { text-align: center; margin-top: 10px; }
.kv-type-hidden { display: none; }
#typeans {
  width: min(92%, 18.5rem);
  padding: 10px 14px;
  font-size: 20px;
  text-align: center;
  color: var(--kv-ink);
  background: var(--kv-surface);
  border: 1px solid var(--kv-border-strong);
  border-radius: 10px;
  outline: none;
  font-family: var(--kv-font-sans);
}
#typeans::placeholder { color: var(--kv-faint); font-size: 15px; }
#typeans:focus {
  border-color: var(--kv-accent);
  box-shadow: 0 0 0 3px var(--kv-accent-soft);
}

/* Kiku Hero Split: Expression Tile + Scene Image Tile */
.kv-hero-row {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
  align-items: stretch;
  margin-bottom: 16px;
}
@media (min-width: 580px) {
  .kv-hero-row.has-pic { grid-template-columns: 1.05fr 1fr; }
}
.kv-word-tile {
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  border-radius: 12px;
  padding: 24px 20px 20px;
  min-height: 11.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}
.kv-word-tile.is-good {
  border: 2px solid var(--kv-good);
  background: linear-gradient(rgba(22, 163, 74, 0.10), rgba(22, 163, 74, 0.10)), var(--kv-surface);
  box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.12);
}
.kv-word-tile.is-bad {
  border: 2px solid var(--kv-bad);
  background: linear-gradient(rgba(220, 38, 38, 0.10), rgba(220, 38, 38, 0.10)), var(--kv-surface);
  box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.12);
}
.nightMode .kv-word-tile.is-good, .night_mode .kv-word-tile.is-good {
  background: linear-gradient(rgba(74, 222, 128, 0.11), rgba(74, 222, 128, 0.11)), var(--kv-surface);
  box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.14);
}
.nightMode .kv-word-tile.is-bad, .night_mode .kv-word-tile.is-bad {
  background: linear-gradient(rgba(248, 113, 113, 0.12), rgba(248, 113, 113, 0.12)), var(--kv-surface);
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.14);
}
.kv-pic-tile {
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--kv-border);
  background: var(--kv-surface-soft);
  min-height: 11.5rem;
  aspect-ratio: 16 / 9;
  cursor: zoom-in;
  display: flex;
  align-items: center;
  justify-content: center;
}
@media (min-width: 580px) {
  .kv-pic-tile { aspect-ratio: auto; height: 100%; }
}
.kv-pic-tile img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.kv-word-line {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}
.kv-back-word {
  font-family: var(--kv-font-jp);
  font-size: clamp(2.1rem, 6vw, 3.1rem);
  font-weight: 500;
  line-height: 1.25;
  letter-spacing: 0.02em;
  white-space: nowrap;
  color: var(--kv-ink);
}
.kv-back-word.pitch-heiban    { color: var(--kv-pitch-heiban); }
.kv-back-word.pitch-atamadaka { color: var(--kv-pitch-atamadaka); }
.kv-back-word.pitch-nakadaka  { color: var(--kv-pitch-nakadaka); }
.kv-back-word.pitch-odaka     { color: var(--kv-pitch-odaka); }
.kv-back-word ruby rt {
  font-family: var(--kv-font-sans);
  font-size: 0.34em;
  font-weight: 500;
  color: var(--kv-muted);
}

/* Native Anki Audio Replay Button styled cleanly */
.kv-audio-slot {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.kv-audio-slot .replay-button {
  width: 30px;
  height: 30px;
  border-radius: 999px;
  border: 1px solid var(--kv-border-strong);
  background: var(--kv-surface-soft);
  color: var(--kv-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  margin: 0;
  padding: 0;
}
.kv-audio-slot.kv-audio-sm .replay-button {
  width: 26px;
  height: 26px;
}
.kv-audio-slot .replay-button:hover {
  border-color: var(--kv-accent);
  color: var(--kv-accent);
}
.kv-audio-slot .replay-button svg {
  width: 15px;
  height: 15px;
}
.kv-audio-slot .replay-button svg circle { fill: transparent; stroke: none; }
.kv-audio-slot .replay-button svg path   { fill: currentColor; }

/* Sub-row: Verdict + Pure-CSS Pitch Accent Graph */
.kv-sub-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 9px;
  margin-top: 10px;
  font-size: 14px;
}
.kv-verdict { display: inline-flex; align-items: center; gap: 5px; font-weight: 700; }
.kv-verdict.is-good {
  color: #fff;
  background: #2e8b57;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 13px;
}
.kv-verdict.is-bad {
  color: #fff;
  background: #c0392b;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 13px;
}
.kv-verdict.is-bad .kv-arrow { color: rgba(255, 255, 255, 0.78); }
.kv-verdict.is-bad .kv-correct-rdg { color: #fff; }
.kv-verdict.is-info { color: var(--kv-accent); }
.kv-verdict.is-none { color: var(--kv-muted); font-weight: 600; }
.kv-verdict s { opacity: 0.72; text-decoration-thickness: 1.5px; }
.kv-arrow { color: var(--kv-faint); font-weight: 400; }
.kv-correct-rdg { color: var(--kv-ink); font-weight: 600; }
.kv-dot-sep { color: var(--kv-faint); }
.kv-alt-rdg { font-size: 12px; color: var(--kv-muted); }

.kv-pitch-graph {
  display: inline-flex;
  align-items: baseline;
  font-size: 14px;
  letter-spacing: 0.02em;
  color: var(--kv-muted);
}
.kv-mora {
  display: inline-block;
  padding: 1px 0.5px 0;
  line-height: 1.25;
  border-top: 1.5px solid transparent;
}
.kv-mora.is-high { border-top-color: currentColor; }
.kv-mora.is-drop {
  border-top-color: currentColor;
  border-right: 1.5px solid currentColor;
  padding-right: 2px;
  margin-right: 1px;
}
.kv-pitch-heiban    { color: var(--kv-pitch-heiban); }
.kv-pitch-atamadaka { color: var(--kv-pitch-atamadaka); }
.kv-pitch-nakadaka  { color: var(--kv-pitch-nakadaka); }
.kv-pitch-odaka     { color: var(--kv-pitch-odaka); }
.kv-pitch-num { font-size: 12px; font-variant-numeric: tabular-nums; color: var(--kv-faint); margin-left: 4px; }

/* Kiku-style Hoverable Kanji & Floating Popover */
.kv-khover {
  cursor: pointer;
  border-radius: 5px;
  transition: background-color 0.12s ease;
}
.kv-khover:hover, .kv-khover.is-hovered {
  background: var(--kv-accent-soft);
}
.kv-float-kpop {
  position: fixed;
  z-index: 50;
  width: min(90vw, 22rem);
  background: var(--kv-surface);
  border: 1px solid var(--kv-border-strong);
  border-radius: 12px;
  box-shadow: var(--kv-shadow);
  padding: 13px 15px;
  text-align: left;
}
.kv-fk-head { display: flex; align-items: center; gap: 13px; }
.kv-fk-char { font-family: var(--kv-font-jp); font-size: 44px; line-height: 1; color: var(--kv-ink); flex-shrink: 0; }
.kv-fk-kw { font-size: 16px; font-weight: 700; color: var(--kv-ink); display: flex; align-items: baseline; gap: 7px; flex-wrap: wrap; }
.kv-fk-lvl { font-size: 12px; font-weight: 500; color: var(--kv-faint); }
.kv-fk-rdgs { font-size: 12px; color: var(--kv-muted); margin-top: 2px; }
.kv-fk-parts { margin-top: 9px; padding-top: 8px; border-top: 1px solid var(--kv-border); font-size: 13px; color: var(--kv-ink); }
.kv-fk-diff { margin-top: 7px; padding: 7px 9px; border-radius: 7px; background: var(--kv-surface-soft); font-size: 13px; color: var(--kv-ink); line-height: 1.45; }
.kv-fk-words { margin-top: 9px; padding-top: 8px; border-top: 1px solid var(--kv-border); display: flex; flex-wrap: wrap; gap: 6px; }
.kv-fk-word { display: inline-flex; align-items: baseline; gap: 5px; padding: 2px 8px; border-radius: 6px; background: var(--kv-surface-soft); font-size: 12px; color: var(--kv-ink); }
.kv-fk-word-jp { font-family: var(--kv-font-jp); font-size: 13px; font-weight: 600; }
.kv-fk-word-rdg { color: var(--kv-muted); }

/* Large Confused-Kanji Contrast */
.kv-contrast {
  margin-bottom: 16px;
  padding: 18px 20px;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border-strong);
  border-radius: 12px;
}
.kv-contrast-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
  font-size: 13px;
  color: var(--kv-muted);
}
.kv-contrast-pair {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
}
@media (max-width: 480px) {
  .kv-contrast-pair { grid-template-columns: 1fr; gap: 10px; }
  .kv-vs { display: none; }
}
.kv-contrast-side {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--kv-surface-soft);
}
.kv-contrast-kanji { font-family: var(--kv-font-jp); font-size: 54px; line-height: 1; font-weight: 500; color: var(--kv-ink); flex-shrink: 0; }
.kv-contrast-kanji.is-wide { font-size: 36px; }
.kv-contrast-acts { display: inline-flex; align-items: center; gap: 10px; flex-shrink: 0; }
.kv-contrast-word { font-size: 16px; font-weight: 700; color: var(--kv-ink); }
.kv-contrast-rdg  { font-weight: 500; color: var(--kv-muted); margin-left: 4px; font-size: 14px; }
.kv-contrast-def  { font-size: 13px; color: var(--kv-muted); margin-top: 1px; }
.kv-rad-callout { display: inline-flex; align-items: baseline; gap: 5px; margin-top: 6px; padding: 3px 9px; border-radius: 6px; font-size: 14px; font-weight: 600; }
.kv-rad-a { background: var(--kv-diff-a-bg); color: var(--kv-diff-a); }
.kv-rad-b { background: var(--kv-diff-b-bg); color: var(--kv-diff-b); }
.kv-rad-glyph { font-family: var(--kv-font-jp); font-size: 20px; font-weight: 700; line-height: 1; }
.kv-vs { font-size: 12px; font-weight: 600; color: var(--kv-faint); }
.kv-diff-sentence {
  font-size: 18px;
  line-height: 1.55;
  color: var(--kv-ink);
  text-align: center;
  padding-top: 13px;
  border-top: 1px solid var(--kv-border);
}
.kv-diff-sentence .k-big { font-family: var(--kv-font-jp); font-size: 24px; font-weight: 600; vertical-align: -1px; }
.kv-diff-sentence .r-a { color: var(--kv-diff-a); font-weight: 700; }
.kv-diff-sentence .r-b { color: var(--kv-diff-b); font-weight: 700; }
.card .kv-link-btn { font-size: 12px; font-weight: 600; color: var(--kv-accent); background: transparent; border: none; padding: 0; cursor: pointer; }
.card .kv-link-btn:hover { text-decoration: underline; }
.kv-quiz-row {
  margin-top: 13px;
  padding-top: 13px;
  border-top: 1px solid var(--kv-border);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 14px;
}
.card .kv-quiz-btn {
  font-family: var(--kv-font-jp);
  font-size: 22px;
  padding: 6px 16px;
  border-radius: 8px;
  border: 1px solid var(--kv-border-strong);
  background: var(--kv-surface-soft);
  color: var(--kv-ink);
  cursor: pointer;
}
.card .kv-quiz-btn.is-ok { border-color: var(--kv-good); color: var(--kv-good); }
.card .kv-quiz-btn.is-err { border-color: var(--kv-bad); color: var(--kv-bad); opacity: 0.65; }

/* Full-width Sentence + Inline Grammar */
.kv-sent-block {
  margin: 0 0 16px;
  padding: 14px 18px;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  border-radius: 12px;
  text-align: center;
}
.kv-sent-line {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
}
.kv-sent-jp {
  font-family: var(--kv-font-jp);
  font-size: clamp(1.35rem, 4.2vw, 1.65rem);
  line-height: 1.95;
  color: var(--kv-ink);
}
.kv-sent-jp b { color: var(--kv-accent); font-weight: 600; }
.kv-sent-jp ruby rt,
.kv-sent-jp .kv-rword-rt {
  font-family: var(--kv-font-sans);
  font-size: 0.48em;
  font-weight: 400;
  color: var(--kv-muted);
  transition: opacity 0.15s ease;
}
/* In "Always" mode, native <ruby> renders untouched and the combined word overlay stays hidden */
.kv-sent-jp .kv-rword-rt { display: none; }
/* Hover mode: readings take zero horizontal room, and compounds (e.g. 一生懸命) reveal one
   centered reading over the whole word when any kanji in it is hovered or tapped */
.kv-sent-jp.furi-hover .kv-rword { display: inline-block; position: relative; line-height: 1; cursor: pointer; }
.kv-sent-jp.furi-hover ruby { display: inline-block; position: relative; line-height: 1; cursor: pointer; }
.kv-sent-jp.furi-hover ruby rt,
.kv-sent-jp.furi-hover .kv-rword.is-multi .kv-rword-rt {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  white-space: nowrap;
  line-height: 1;
  opacity: 0;
  pointer-events: none;
}
.kv-sent-jp.furi-hover .kv-rword.is-multi .kv-rword-rt { display: block; }
/* Suppress per-kanji <rt> inside multi-kanji compounds in hover mode so combined reading never collides */
.kv-sent-jp.furi-hover .kv-rword.is-multi ruby rt { display: none; }
@media (hover: hover) {
  .kv-sent-jp.furi-hover .kv-rword:not(.is-multi):hover ruby rt,
  .kv-sent-jp.furi-hover .kv-rword.is-multi:hover .kv-rword-rt,
  .kv-sent-jp.furi-hover ruby:hover rt { opacity: 1; z-index: 4; }
}
.kv-sent-jp.furi-hover .kv-rword:not(.is-multi).is-furi-open ruby rt,
.kv-sent-jp.furi-hover .kv-rword.is-multi.is-furi-open .kv-rword-rt { opacity: 1; z-index: 4; }
.kv-gspan {
  border-bottom: 1.5px solid var(--kv-gram-line);
  padding-bottom: 1px;
  cursor: pointer;
  border-radius: 2px;
  transition: background-color 0.15s ease;
}
.kv-gspan:hover, .kv-gspan.is-active {
  background: var(--kv-gram-active);
  border-bottom-color: var(--kv-accent);
}
.kv-sent-jp.hide-gram .kv-gspan {
  border-bottom-color: transparent !important;
  background: transparent !important;
}
.kv-sent-en { margin-top: 4px; font-size: 14px; color: var(--kv-muted); cursor: pointer; }
.kv-sent-en.is-hidden { filter: blur(5px); user-select: none; transition: filter 0.15s; }
/* Only where there's a real pointer: on a phone a tap clears it, and a sticky hover would fight that tap */
@media (hover: hover) { .kv-sent-en.is-hidden:hover { filter: none; } }

.kv-new-words {
  margin: 10px auto 0;
  max-width: 34rem;
  text-align: left;
}
.kv-new-word {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 3px 9px;
  font-size: 13px;
}

.kv-gram-notes {
  margin: 10px auto 0;
  max-width: 34rem;
  flex-direction: column;
  gap: 3px;
  text-align: left;
}
.kv-gram-item {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 5px 9px;
  border-radius: 7px;
  font-size: 13px;
  cursor: pointer;
}
.kv-gram-item:hover, .kv-gram-item.is-active { background: var(--kv-gram-active); }
.kv-gram-form  { font-family: var(--kv-font-jp); font-size: 14px; font-weight: 600; color: var(--kv-ink); white-space: nowrap; }
.kv-gram-lv    { font-size: 12px; font-weight: 600; color: var(--kv-muted); white-space: nowrap; }
.kv-gram-gloss { color: var(--kv-muted); flex: 1; }
.kv-gram-ext   { font-size: 12px; color: var(--kv-faint); text-decoration: none; white-space: nowrap; }
.kv-gram-ext:hover { color: var(--kv-accent); }

/* Full-width Definition Box (Kiku Left-Accent + Lapis 1/2 Cycle) */
.kv-def-wrap {
  margin-bottom: 16px;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  border-left: 3px solid var(--kv-accent);
  border-radius: 12px;
  padding: 12px 18px 16px;
}
.kv-def-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 0 8px;
  margin-bottom: 8px;
  border-bottom: 1px solid var(--kv-border);
  font-size: 12px;
  color: var(--kv-muted);
}
.card .kv-def-pager {
  color: var(--kv-muted);
  cursor: pointer;
  background: transparent;
  border: none;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  padding: 0;
}
.card .kv-def-pager:hover { color: var(--kv-accent); }
.kv-def-box {
  background: transparent;
  border: none;
  border-radius: 0;
  padding: 0;
  text-align: left;
}
.kv-def-primary { font-size: 19px; font-weight: 600; color: var(--kv-ink); line-height: 1.4; }
.kv-def-glossary { font-size: 14px; color: var(--kv-ink); line-height: 1.65; }

/* Senren / Kiku / Lapis Multi-Dictionary Nuance Section */
.kv-dict-sec {
  margin-top: 13px;
  padding-top: 11px;
  border-top: 1px solid var(--kv-border);
}
.kv-dict-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}
.kv-dict-pills {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}
.card .kv-dict-pill {
  border: 1px solid var(--kv-border);
  background: var(--kv-surface-soft);
  color: var(--kv-muted);
  font-size: 11.5px;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 999px;
  cursor: pointer;
  transition: background-color 0.14s ease, color 0.14s ease, border-color 0.14s ease;
}
.card .kv-dict-pill:hover { color: var(--kv-ink); border-color: var(--kv-border-strong); }
.card .kv-dict-pill.is-on {
  background: var(--kv-accent-soft);
  border-color: var(--kv-accent);
  color: var(--kv-accent);
}
.card .kv-dlang-btn {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--kv-border);
  background: transparent;
  color: var(--kv-muted);
  font-size: 11px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 6px;
  cursor: pointer;
}
.card .kv-dlang-btn:hover { color: var(--kv-ink); border-color: var(--kv-border-strong); }
.kv-dict-panes {
  max-height: 19rem;
  overflow-y: auto;
  padding-right: 6px;
  scrollbar-width: thin;
  scrollbar-color: var(--kv-border-strong) transparent;
}
.kv-dict-panes::-webkit-scrollbar { width: 6px; }
.kv-dict-panes::-webkit-scrollbar-track { background: transparent; }
.kv-dict-panes::-webkit-scrollbar-thumb { background: var(--kv-border-strong); border-radius: 999px; }
.kv-de-entry + .kv-de-entry {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--kv-border);
}
.kv-de-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
}
.kv-de-badge {
  font-size: 10.5px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 4px;
  letter-spacing: 0.02em;
}
.kv-de-badge.is-core { background: var(--kv-accent-soft); color: var(--kv-accent); }
.kv-de-badge.is-key  { background: var(--kv-surface-soft); color: var(--kv-muted); border: 1px solid var(--kv-border); }
.kv-de-pos {
  font-size: 11px;
  color: var(--kv-muted);
  background: var(--kv-surface-soft);
  padding: 1px 6px;
  border-radius: 4px;
}
.kv-de-acc {
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  color: var(--kv-faint);
}
.kv-de-sense {
  display: flex;
  align-items: baseline;
  gap: 7px;
  margin-bottom: 7px;
  line-height: 1.5;
}
.kv-de-sense:last-child { margin-bottom: 0; }
.kv-de-num {
  font-size: 13px;
  font-weight: 700;
  color: var(--kv-accent);
  flex-shrink: 0;
}
.kv-de-body { min-width: 0; flex: 1; }
.kv-de-en, .kv-de-both {
  display: block;
  font-size: 13.5px;
  color: var(--kv-ink);
}
.kv-de-jp {
  display: block;
  font-size: 12.5px;
  color: var(--kv-muted);
  margin-top: 1px;
}
.kv-dict-panes[data-dlang="en"] .kv-de-jp { display: none; }
.kv-dict-panes[data-dlang="jp"] .kv-de-en { display: none; }
.kv-dict-panes[data-dlang="jp"] .kv-de-jp { font-size: 13.5px; color: var(--kv-ink); margin-top: 0; }
.kv-de-rel {
  display: inline-block;
  font-size: 11.5px;
  color: var(--kv-faint);
  margin-top: 2px;
}
.kv-de-exs {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 8px;
  margin-top: 4px;
}
.kv-de-ex {
  font-size: 12px;
  color: var(--kv-muted);
  background: var(--kv-surface-soft);
  padding: 1px 7px;
  border-radius: 5px;
}
.kv-de-hw { color: var(--kv-accent); font-weight: 600; }
.kv-de-more { font-size: 11.5px; color: var(--kv-faint); margin-top: 4px; }

/* Font pill & Inline Personal Note editor */
.kv-font-pill {
  font-size: 11px;
  font-weight: 600;
  color: var(--kv-muted);
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  border-radius: 999px;
  padding: 1px 8px;
  align-items: center;
}
.kv-pnote {
  margin-bottom: 16px;
  padding: 11px 14px;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  border-left: 3px solid var(--kv-good);
  border-radius: 10px;
  text-align: left;
}
.kv-pnote-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}
.kv-pnote-lbl {
  display: block;
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--kv-good);
}
.card .kv-pnote-btn {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  font-weight: 600;
  padding: 1px 7px;
  border-radius: 999px;
  border: 1px solid var(--kv-border-strong);
  background: var(--kv-surface-soft);
  color: var(--kv-muted);
  cursor: pointer;
}
.card .kv-pnote-btn:hover { border-color: var(--kv-accent); color: var(--kv-accent); }
.kv-pnote-body { font-size: 13.5px; line-height: 1.55; color: var(--kv-ink); white-space: pre-wrap; }
.kv-pnote-editor { margin-top: 4px; }
.kv-pnote-ta {
  width: 100%;
  border-radius: 8px;
  border: 1px solid var(--kv-border-strong);
  background: var(--kv-surface-soft);
  color: var(--kv-ink);
  padding: 8px 10px;
  font-family: var(--kv-font-sans);
  font-size: 13.5px;
  line-height: 1.5;
  resize: vertical;
  outline: none;
}
.kv-pnote-ta:focus { border-color: var(--kv-accent); box-shadow: 0 0 0 2px var(--kv-accent-soft); }
.kv-pnote-acts {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 7px;
  flex-wrap: wrap;
}
.kv-pnote-hint { font-size: 11px; color: var(--kv-faint); }
.kv-pnote-btns { display: inline-flex; gap: 6px; }
.card .kv-pnote-cancel, .card .kv-pnote-save {
  font-size: 12px;
  font-weight: 600;
  padding: 4px 11px;
  border-radius: 7px;
  cursor: pointer;
}
.card .kv-pnote-cancel { border: 1px solid var(--kv-border-strong); background: transparent; color: var(--kv-muted); }
.card .kv-pnote-save { border: 1px solid var(--kv-good); background: var(--kv-good); color: #fff; }
.kv-def-gram {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--kv-border);
  font-size: 13px;
  color: var(--kv-muted);
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 6px;
}
.kv-def-gram a { color: var(--kv-accent); text-decoration: none; font-weight: 600; font-size: 12px; }
.kv-def-gram a:hover { text-decoration: underline; }

/* Quiet Footer */
.kv-foot {
  padding: 7px 14px;
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  border-radius: 999px;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 8px 14px;
  font-size: 12px;
  color: var(--kv-faint);
}
.kv-foot-sep { opacity: 0.45; }
.card .kv-foot-btn { background: transparent; border: none; color: var(--kv-muted); font-size: 12px; cursor: pointer; padding: 0; }
.card .kv-foot-btn:hover { color: var(--kv-accent); }

/* Lightbox */
.kv-lightbox {
  position: fixed;
  inset: 0;
  background: rgba(10, 12, 18, 0.85);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  z-index: 60;
  cursor: zoom-out;
}
.kv-lightbox img {
  max-width: min(92vw, 56rem);
  max-height: 88vh;
  border-radius: 10px;
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.6);
}
"""
