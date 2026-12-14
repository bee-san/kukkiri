#!/usr/bin/env python3
"""Unit tests for kiku_typed_kanji JS grading, romaji conversion, and lookalike trap detection."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import templates

TEST_JS = (
    """
globalThis.window = globalThis;
"""
    + templates.SHARED_KANA_JS
    + "\n"
    + templates.SHARED_FONT_JS
    + "\n"
    + templates.SHARED_KWK_CORE_JS
    + "\n"
    + templates.SHARED_VOCAB_JS
    + "\n"
    + templates.KUKKIRI_TRACKER_JS
    + r"""
const assert = require("assert");
const K = window.__kwk;

// 1. Romaji <-> Kana tests
assert.strictEqual(window.__tmwKana("matsu", true), "まつ");
assert.strictEqual(window.__tmwKana("choku", true), "ちょく");
assert.strictEqual(window.__tmwKana("shun", true), "しゅん");
assert.strictEqual(window.__tmwKana("gakkou", true), "がっこう");
assert.strictEqual(window.__tmwKana("dzu", true), "づ");
assert.strictEqual(window.__tmwKana("thi", true), "てぃ");
assert.strictEqual(window.__tmwKana("マ", true), "ま");
assert.strictEqual(window.__ktRomaji("しゅん"), "shun");
assert.strictEqual(window.__ktRomaji("ちょく"), "choku");
assert.strictEqual(window.__ktRomaji("がっこう"), "gakkou");

// Sample twin config for 待 (wait)
const waitTwins = [
  { k: "持", kw: "have", ms: ["have", "hold"], r: "も", rs: ["も", "じ", "もつ"], note: "待 has 彳 step; 持 has 扌 hand" },
  { k: "時", kw: "time", ms: ["time", "hour"], r: "じ", rs: ["じ", "とき"], note: "時 has 日 sun" },
  { k: "特", kw: "special", ms: ["special"], r: "とく", rs: ["とく"], note: "特 has 牜 cow" },
];
const waitMeanings = ["wait", "depend on", "expect"];
const waitReadings = ["ま", "たい", "まつ"];

// 2. Meaning grading tests
let r = K.gradeMeaning("wait", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "good");
assert.strictEqual(r.fuzzy, false);

r = K.gradeMeaning("  To Wait! ", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "good");
assert.strictEqual(r.fuzzy, false);

r = K.gradeMeaning("depend on", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "good");
assert.strictEqual(r.matchIdx, 1);

// Typo forgiveness
r = K.gradeMeaning("wiat", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "good");
assert.strictEqual(r.fuzzy, true);
assert.strictEqual(r.matched, "wait");

// Lookalike trap (exact twin meaning)
r = K.gradeMeaning("have", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "trap");
assert.strictEqual(r.twin.k, "持");

r = K.gradeMeaning("hold", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "trap");
assert.strictEqual(r.twin.k, "持");

// Lookalike trap beats fuzzy forgiveness when twin keyword is close! (e.g. "hold" / "held" on "cold")
const closeTwins = [{ k: "持", kw: "hold", ms: ["hold"], r: "も", rs: ["も"] }];
r = K.gradeMeaning("hold", ["cold", "chill"], ["れい"], closeTwins);
assert.strictEqual(r.status, "trap", "Exact twin match MUST trigger trap before fuzzy forgiveness!");
assert.strictEqual(r.twin.k, "持");
r = K.gradeMeaning("held", ["cold", "chill"], ["れい"], closeTwins);
assert.strictEqual(r.status, "trap", "Stem twin match ('held'->'hold') MUST trigger trap before fuzzy forgiveness on 'cold'!");
assert.strictEqual(r.twin.k, "持");

// Inflected, fuzzy-ms, 4-char fuzzy, multi-word, cross-mode, and Meaning Contrast trap detection
const kotoTwins = [
  { k: "書", kw: "write", ms: ["write", "book", "document"], r: "しょ", rs: ["しょ", "か", "かく"] },
  { k: "急", kw: "hurry", ms: ["hurry", "emergency", "sudden"], r: "きゅう", rs: ["きゅう", "いそ"] },
  { k: "物", kind: "meaning", kw: "thing", ms: ["thing", "object", "matter"], r: "ぶつ", rs: ["ぶつ", "もの"], note: "事 is abstract (こと); 物 is physical object (もの)" },
];
r = K.gradeMeaning("writing", ["occurrence", "matter", "thing"], ["じ", "こと"], kotoTwins);
assert.strictEqual(r.status, "trap", "Inflected 'writing' on 事 must trigger Lookalike Trap for 書!");
assert.strictEqual(r.twin.k, "書");
assert.strictEqual(K.gradeMeaning("writting", ["occurrence"], ["じ"], kotoTwins).twin.k, "書", "Stem+typo 'writting' catches 書!");
assert.strictEqual(K.gradeMeaning("wrote", ["occurrence"], ["じ"], kotoTwins).twin.k, "書");
assert.strictEqual(K.gradeMeaning("books", ["occurrence"], ["じ"], kotoTwins).twin.k, "書");
assert.strictEqual(K.gradeMeaning("bookk", ["occurrence"], ["じ"], kotoTwins).twin.k, "書", "4-char twin ms typo 'bookk' catches 書!");
assert.strictEqual(K.gradeMeaning("documnt", ["occurrence"], ["じ"], kotoTwins).twin.k, "書", "Twin ms typo 'documnt' catches 書!");
assert.strictEqual(K.gradeMeaning("emergncy", ["occurrence"], ["じ"], kotoTwins).twin.k, "急", "Twin ms typo 'emergncy' catches 急!");
assert.strictEqual(K.gradeMeaning("hurrying", ["occurrence"], ["じ"], kotoTwins).twin.k, "急");
// Meaning Contrast trap: typing "object" or 1-edit typo "objectr" on 事 catches 物!
r = K.gradeMeaning("objectr", ["occurrence", "matter", "thing"], ["じ", "こと"], kotoTwins);
assert.strictEqual(r.status, "trap", "'objectr' on 事 must trigger Meaning Contrast trap for 物!");
assert.strictEqual(r.twin.k, "物");
assert.strictEqual(r.twin.kind, "meaning");
assert.ok(K.renderTrapBanner("事", "occurrence", [], r.twin, "meaning", "objectr").includes("Meaning Contrast!"));
// Nuance box: the kanji sharing this one's keyword, and how they differ; none without a nuance
const thinkTwins = [{ k: "思", kind: "meaning", kw: "think", ms: ["think"], r: "し", rs: ["し"], nuance: "思 is feeling; 考 is reasoning" }];
assert.strictEqual(K.gradeMeaning("think", ["think", "consider"], ["こう"], thinkTwins).status, "good", "A shared keyword is no trap");
const nuance = K.renderNuanceBox("think", thinkTwins);
assert.ok(nuance.includes("Nuance") && nuance.includes("思") && nuance.includes("also means “think”") && nuance.includes("思 is feeling"));
assert.strictEqual(K.renderNuanceBox("occurrence", kotoTwins), "");
// Multi-word inflection on twin & self ("coming together" <-> "come together", "stood up" <-> "standing up")
const auTwins = [{ k: "合", kw: "come together", ms: ["come together", "fit"], r: "ごう", rs: ["ごう", "あ"] }];
assert.strictEqual(K.gradeMeaning("coming together", ["meeting"], ["かい"], auTwins).twin.k, "合");
assert.strictEqual(K.gradeMeaning("stood up", ["standing up"], ["りつ"], []).status, "good");
// Cross-mode twin traps: typing twin reading on Meaning card or twin meaning on Reading card
assert.strictEqual(K.gradeMeaning("kaku", ["occurrence"], ["じ", "こと"], kotoTwins).twin.k, "書");
assert.strictEqual(K.gradeMeaning("しょ", ["occurrence"], ["じ", "こと"], kotoTwins).twin.k, "書");
assert.strictEqual(K.gradeReading("わいt", ["じ", "こと"], ["occurrence"], kotoTwins, "writing").twin.k, "書");
// Inflected form on the target kanji itself passes cleanly as good
assert.strictEqual(K.gradeMeaning("writing", ["write", "book"], ["しょ"], []).status, "good");
// Short CVC safety: "noting" must NOT falsely match "not"
assert.strictEqual(K.gradeMeaning("noting", ["yes"], ["はい"], [{ k: "不", kw: "not", ms: ["not"], r: "ふ", rs: ["ふ"] }]).status, "bad");

// Wrong mode (typed reading on meaning card)
r = K.gradeMeaning("matsu", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "wrong_mode");
assert.strictEqual(r.kana, "まつ");

r = K.gradeMeaning("たい", waitMeanings, waitReadings, waitTwins);
assert.strictEqual(r.status, "wrong_mode");

// Empty & regular miss
assert.strictEqual(K.gradeMeaning("", waitMeanings, waitReadings, waitTwins).status, "none");
assert.strictEqual(K.gradeMeaning("banana", waitMeanings, waitReadings, waitTwins).status, "bad");

// 3. Reading grading tests
r = K.gradeReading("ま", waitReadings, waitMeanings, waitTwins, "");
assert.strictEqual(r.status, "good");

r = K.gradeReading("tai", waitReadings, waitMeanings, waitTwins, "");
assert.strictEqual(r.status, "good");
assert.strictEqual(r.typed, "たい");

r = K.gradeReading("matsu", waitReadings, waitMeanings, waitTwins, "");
assert.strictEqual(r.status, "good");

// Lookalike reading trap (typing 持's reading も on 待!)
r = K.gradeReading("も", waitReadings, waitMeanings, waitTwins, "");
assert.strictEqual(r.status, "trap");
assert.strictEqual(r.twin.k, "持");

r = K.gradeReading("とく", waitReadings, waitMeanings, waitTwins, "");
assert.strictEqual(r.status, "trap");
assert.strictEqual(r.twin.k, "特");

// Wrong mode (typed English meaning on reading card)
r = K.gradeReading("わいt", waitReadings, waitMeanings, waitTwins, "wait");
assert.strictEqual(r.status, "wrong_mode");

// 4. Mock #typeans DOM extraction (Desktop & AnkiDroid shapes)
// Exact match shape: no #typearrow, .typeGood spans
const mockExact = {
  tagName: "CODE",
  querySelector: () => null,
  querySelectorAll: () => [{ textContent: "wait" }],
};
assert.strictEqual(K.extractTypedFromCode(mockExact), "wait");

// Mismatch shape: child nodes before #typearrow, skipping BR and typeMissed
const arrowNode = { nodeType: 1, tagName: "SPAN", id: "typearrow", className: "", textContent: "↓" };
const n3 = { nodeType: 1, tagName: "BR", className: "", nextSibling: arrowNode };
const n2 = { nodeType: 1, tagName: "SPAN", className: "typeMissed", textContent: "--", nextSibling: n3 };
const n1 = { nodeType: 1, tagName: "SPAN", className: "typeBad", textContent: "have", nextSibling: n2 };
const mockMismatch = {
  tagName: "CODE",
  firstChild: n1,
  querySelector: (sel) => (sel === "#typearrow" ? arrowNode : null),
};
assert.strictEqual(K.extractTypedFromCode(mockMismatch), "have");

// Empty answer shape (only typeMissed before arrow)
const mockEmpty = {
  tagName: "CODE",
  firstChild: n2,
  querySelector: (sel) => (sel === "#typearrow" ? arrowNode : null),
};
assert.strictEqual(K.extractTypedFromCode(mockEmpty), "");

// 5. Stage tier mapping (L01 -> L60)
assert.deepStrictEqual(K.getVisionRealm("01"), { tier: 1, jp: "ぼんやり", max: false });
assert.deepStrictEqual(K.getVisionRealm("15"), { tier: 2, jp: "うっすら", max: false });
assert.deepStrictEqual(K.getVisionRealm("25"), { tier: 3, jp: "すっきり", max: false });
assert.deepStrictEqual(K.getVisionRealm("35"), { tier: 4, jp: "はっきり", max: false });
assert.deepStrictEqual(K.getVisionRealm("45"), { tier: 5, jp: "くっきり", max: false });
assert.deepStrictEqual(K.getVisionRealm("55"), { tier: 6, jp: "ばっちり", max: false });
assert.deepStrictEqual(K.getVisionRealm("60"), { tier: 6, jp: "ばっちり", max: true });

// 6. Goal Date Calculator & Level Duration Formatter tests
const T = window.__kwkTracker;
assert.strictEqual(T.formatDuration(30 * 1000), "under a minute");
assert.strictEqual(T.formatDuration(45 * 60 * 1000), "45 mins");
assert.strictEqual(T.formatDuration((3 * 60 + 15) * 60 * 1000), "3 hrs 15 min");
assert.strictEqual(T.formatDuration((4 * 24 + 6) * 3600 * 1000), "4 days, 6 hrs");
assert.strictEqual(T.formatDuration(20 * 24 * 3600 * 1000), "20 days");

const fixedNow = new Date(2026, 0, 1, 12, 0, 0).getTime();
const pace1Yr = T.calcDailyPace("2027-01-01", 11424, 60, fixedNow);
assert.strictEqual(pace1Yr.valid, true);
assert.strictEqual(pace1Yr.newPerDay, 32);
const pacePast = T.calcDailyPace("2025-01-01", 11424, 60, fixedNow);
assert.strictEqual(pacePast.valid, false);

// 7. Native kukkiri_vocab grading & pitch accent tests
const V = window.__kwkVocab;
assert.deepStrictEqual(V.splitMoras("しょうらい"), ["しょ", "う", "ら", "い"]);
assert.deepStrictEqual(V.splitMoras("くゎし"), ["くゎ", "し"]);
assert.strictEqual(V.parsePitchPos("1,0"), 1);
assert.strictEqual(V.parsePitchPos(""), null);
assert.strictEqual(V.pitchCategory(3, 0), "heiban");
assert.strictEqual(V.pitchCategory(2, 1), "atamadaka");
assert.strictEqual(V.pitchCategory(2, 2), "odaka");
assert.strictEqual(V.pitchCategory(4, 2), "nakadaka");
assert.ok(V.renderPitchGraph("まつ", 1, true).includes("kv-pitch-atamadaka"));
assert.ok(V.renderPitchGraph("まつ", 1, true).includes("is-drop"));

const matsuConfs = [
  { word: "持つ", reading: "もつ", readings: ["もつ"], def: "to hold", selfK: "待", twinK: "持" }
];
assert.strictEqual(V.gradeVocab("matsu", ["まつ"], "to wait", matsuConfs, "").status, "good");
assert.strictEqual(V.gradeVocab("ばれ", ["はれ", "ばれ"], "clear weather", [], "").hitIdx, 1);
const trapRes = V.gradeVocab("motsu", ["まつ"], "to wait", matsuConfs, "");
assert.strictEqual(trapRes.status, "trap");
assert.strictEqual(trapRes.conf.word, "持つ");
assert.strictEqual(V.gradeVocab("わいt", ["まつ"], "to wait", matsuConfs, "wait").status, "wrong_mode");
assert.strictEqual(V.gradeVocab("tachi", ["まつ"], "to wait", matsuConfs, "").status, "bad");
assert.strictEqual(V.gradeVocab("", ["まつ"], "to wait", matsuConfs, "").status, "none");
assert.strictEqual(V.gradeVocab(null, ["まつ"], "to wait", matsuConfs, "").status, "preview");

// 8. Font shuffler & expanded vocab prefs defaults
const F = window.__kwkFont;
assert.ok(F && F.getPool().length >= 5);
const f1 = F.pickFont();
const f2 = F.pickFont();
assert.notStrictEqual(f1.id, f2.id, "consecutive font picks should vary");
const defs = V.loadPrefs();
assert.strictEqual(defs.frontSent, true);
assert.strictEqual(defs.dictTab, "sankoku");
assert.strictEqual(defs.dictLang, "both");
assert.strictEqual(defs.dictOpen, true);

// 9. applyGrammarSpans regression test: multiple grammar points inside ONE text node (e.g. あの人: とはそれっきりなんだ)
// Build tiny DOM mock supporting createTreeWalker, createDocumentFragment, createTextNode, createElement, replaceChild
(function testMultiGrammarOneTextNode() {
  function makeNode(type, text) {
    return { nodeType: type, nodeValue: text, parentNode: null, children: [], tagName: type === 1 ? "SPAN" : undefined,
      attrs: {}, setAttribute(k, v) { this.attrs[k] = v; },
      appendChild(ch) { if (ch.nodeType === 11) { ch.children.forEach(c => this.appendChild(c)); return; } ch.parentNode = this; this.children.push(ch); },
      replaceChild(frag, oldChild) {
        const i = this.children.indexOf(oldChild);
        if (i < 0) throw new Error("replaceChild called on detached node!");
        oldChild.parentNode = null;
        const ins = frag.nodeType === 11 ? frag.children : [frag];
        ins.forEach(c => { c.parentNode = this; });
        this.children.splice(i, 1, ...ins);
      },
      get textContent() { return this.nodeType === 3 ? this.nodeValue : this.children.map(c => c.textContent).join(""); },
      set textContent(v) { this.children = [makeNode(3, v)]; this.children[0].parentNode = this; }
    };
  }
  const root = makeNode(1, "");
  const tn = makeNode(3, "とはそれっきりなんだ");
  root.appendChild(tn);
  globalThis.NodeFilter = { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 };
  globalThis.document = {
    createTreeWalker: () => { let done = false; return { nextNode: () => (done ? null : (done = true, tn)) }; },
    createDocumentFragment: () => makeNode(11, ""),
    createTextNode: (t) => makeNode(3, t),
    createElement: () => makeNode(1, ""),
  };
  V.applyGrammarSpans(root, [
    { start: 0, end: 2, surface: "とは" },
    { start: 4, end: 7, surface: "っきり" },
    { start: 7, end: 10, surface: "なんだ" },
  ]);
  assert.strictEqual(root.textContent, "とはそれっきりなんだ");
  const gspans = root.children.filter(c => c.className === "kv-gspan").map(c => c.textContent);
  assert.deepStrictEqual(gspans, ["とは", "っきり", "なんだ"]);
  delete globalThis.document;
  delete globalThis.NodeFilter;
})();

console.log("ALL TEMPLATE JS UNIT TESTS PASSED!");
"""
)

res = subprocess.run(["node", "-"], input=TEST_JS, capture_output=True, text=True, encoding="utf-8")
print(res.stdout, end="")
if res.returncode != 0:
    print(res.stderr, file=sys.stderr)
    sys.exit(res.returncode)

# Also syntax-check EVERY inline <script> block across all Kukkiri templates!
import re
all_tmpls = (
    [("intro:" + t["name"] + ":q", t["qfmt"]) for t in templates.KUKKIRI_INTRO_TEMPLATES]
    + [("intro:" + t["name"] + ":a", t["afmt"]) for t in templates.KUKKIRI_INTRO_TEMPLATES]
    + [("kanji:" + t["name"] + ":q", t["qfmt"]) for t in templates.KIKU_TYPED_KANJI_TEMPLATES]
    + [("kanji:" + t["name"] + ":a", t["afmt"]) for t in templates.KIKU_TYPED_KANJI_TEMPLATES]
    + [("vocab:" + t["name"] + ":q", t["qfmt"]) for t in templates.KUKKIRI_VOCAB_TEMPLATES]
    + [("vocab:" + t["name"] + ":a", t["afmt"]) for t in templates.KUKKIRI_VOCAB_TEMPLATES]
)
script_count = 0
for label, html_src in all_tmpls:
    for m in re.finditer(r"<script(?![^>]*application/json)[^>]*>(.*?)</script>", html_src, flags=re.S):
        js_code = m.group(1)
        chk = subprocess.run(
            ["node", "-e", "let s='';process.stdin.on('data',d=>s+=d);process.stdin.on('end',()=>new Function(s));"],
            input=js_code,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if chk.returncode != 0:
            print(f"JS SYNTAX ERROR in {label}:\n{chk.stderr}", file=sys.stderr)
            sys.exit(1)
        script_count += 1
print(f"VERIFIED JS SYNTAX OF ALL {script_count} TEMPLATE SCRIPTS!")

# The word card's front shows the sentence with its word in bold, and nothing that gives the reading away
front = templates.KUKKIRI_VOCAB_TEMPLATES[0]["qfmt"]
assert "{{Sentence}}" in front, "the front has no sentence"
# (the hidden fields the front marks a typed answer against are not shown)
shown = re.sub(r'<div style="display:none" id="kv-d-[a-z]+">[^<]*</div>', "", front.replace("{{type:ExpressionReading}}", ""))
assert not re.search(r"\{\{[^}]*(?:Furigana|Audio|Reading)\}\}", shown), "the front gives the reading away"

# Clean UI assertions: no twins pill on kanji fronts, no verbose "this card asks for" copy, Font: prefix
for t in templates.KIKU_TYPED_KANJI_TEMPLATES[:2]:
    assert "kwk-twin-alert" not in t["qfmt"], f"Twins alert still on {t['name']} front!"
    assert "this card asks for" not in t["afmt"], f"Slop wrong-mode text still on {t['name']} back!"
assert "Font: " in templates.SHARED_FONT_JS, "Missing Font: prefix on back font pill!"
assert "L01 · " not in templates.SHARED_LVL_DECORATE_JS and "ぼんやり" not in templates.SHARED_LVL_DECORATE_JS, "Hiragana still on level pill!"
assert ".otf" not in templates.SHARED_FONT_FACES_CSS, "Dead .otf preload still in SHARED_FONT_FACES_CSS!"
assert "@font-face" not in templates.SHARED_FONT_FACES_CSS, "Eager @font-face still in card CSS (causes Anki 26.11 Dp() preload stall)!"
assert "&& el.__tmw" in templates.SHARED_KANA_JS, "finalize() must check el.__tmw to prevent corrupting Kanji Meaning English!"
for label, html_src in all_tmpls:
    assert "application/json" not in html_src, f"Dummy <script type=application/json> still in {label}!"
    assert not html_src.endswith("\n"), f"Trailing newline in {label} causes AJT Japanese to dirty models on startup!"
print("THE FRONT SHOWS THE SENTENCE, AND NO READING")

# Twin Picker: Anki's ".isWin button { font-size: 12px }" must not shrink the choices. The first pick shows right or
# wrong on the front and again on the back. The front never asks Anki to turn the card: Anki's RWKV build can ignore that
tp = templates.KIKU_TYPED_KANJI_TEMPLATES[2]
assert re.search(r"\.kwk-picker-grid \.kwk-picker-btn \{[^}]*font-size: \d+px", templates.KIKU_TYPED_KANJI_CSS), "picker size loses to .isWin button"
assert "pycmd" not in tp["qfmt"].rsplit("K.decorateLevelBadges();", 1)[1], "the front asks Anki to turn the card"
assert "window.__kwkTwinPick = {" in tp["qfmt"] and 'tmw-verdict bad' in tp["qfmt"] and 'tmw-verdict good' in tp["qfmt"], \
    "the front doesn't show the pick's verdict"
assert "window.__kwkTwinPick" in tp["afmt"] and 'id="kwk-verdict"' in tp["afmt"], "the back doesn't show the pick's verdict"
# Each choice is numbered, and number keys pick it
assert 'class=\\"kwk-picker-num\\">" + (n + 1)' in tp["qfmt"], "the choices aren't numbered"
assert "window.__kwkPickNumber = function (n)" in tp["qfmt"] and "/^[1-9]$/" in tp["qfmt"], "number keys don't pick"
print("TWIN PICKER: BIG CHOICES, AND A PICK SHOWS ITS VERDICT")

# Typed cards: Enter marks the answer on the front and locks the box. No card asks Anki to turn it
for label, html_src in all_tmpls:
    assert 'pycmd("ans")' not in html_src, f"{label} asks Anki to turn the card"
assert "input.readOnly = true;" in templates.SHARED_TYPEANS_JS and "window.__kwkFrontVerdict(input.value)" in templates.SHARED_TYPEANS_JS
for t in (*templates.KIKU_TYPED_KANJI_TEMPLATES[:2], templates.KUKKIRI_VOCAB_TEMPLATES[0]):
    assert "window.__kwkFrontVerdict = function (typed)" in t["qfmt"] and 'front-verdict"></div>' in t["qfmt"], \
        f"{t['name']} front doesn't mark a typed answer"
print("TYPED CARDS: ENTER MARKS THE ANSWER ON THE FRONT")

# Anki's ".isWin button" (font size), "button:hover" (background), ".fancy button" (shadow) and reviewer "button"
# (margin) rules outrank a one-class button rule; card button rules carry ".card " so they win
for css in (templates.KIKU_TYPED_KANJI_CSS, templates.KUKKIRI_VOCAB_CSS):
    assert ".card button, .card button:hover { margin: 0; box-shadow: none; }" in css, \
        "Anki's 1em button margin or its \".fancy button\" shadow applies"
    buttons = ("kv-def-pager kv-dict-pill kv-dlang-btn kv-foot-btn kv-link-btn kv-pnote-btn kv-pnote-cancel kv-pnote-save "
               "kv-quiz-btn kv-pref-seg kv-icon-btn kwk-drill-again kwk-drill-btn kwk-font-btn kwk-pick-tile kwk-pnote-add-btn kwk-pnote-btn "
               "kwk-pnote-cancel kwk-pnote-save kwk-word-play").split()
    weak = [b for b in buttons if re.search(r"^\." + b + r"(?![\w-])[^{\n]*\{", css, re.M)]
    assert not weak, f"button rules Anki outranks: {weak}"
print("CARD BUTTONS OUTRANK ANKI'S BUTTON RULES")

# Anki rewrites the link of every img, audio, source and object tag it finds in a card's text, script strings
# included: '<img src="' + x + '">' in a script comes out as a syntax error that stops the whole card script
for label, html_src in all_tmpls:
    for script in re.findall(r"<script>(.*?)</script>", html_src, re.S):
        tag = re.search(r"<(?:img|audio|source|object)[^>]*(?:src|data)=", script)
        assert not tag, f"{label}: script builds a media tag from text ({tag.group(0)!r}); build it as an element"
print("NO MEDIA TAGS BUILT FROM TEXT IN CARD SCRIPTS")
