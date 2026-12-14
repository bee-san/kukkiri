"""Card templates and JS for the native `kukkiri_vocab` note type."""

from __future__ import annotations

from kukkiri.templates.shared import SHARED_FONT_JS, SHARED_KANA_JS
from kukkiri.templates.vocab_js import SHARED_VOCAB_JS

KUKKIRI_VOCAB_MODEL_NAME = "kukkiri_vocab"

KUKKIRI_VOCAB_FIELDS = [
    "Expression",
    "ExpressionFurigana",
    "ExpressionReading",
    "AcceptedReadings",
    "ExpressionAudio",
    "PitchPosition",
    "MainDefinition",
    "Glossary",
    "WordGrammarJson",
    "Sentence",
    "SentenceFurigana",
    "SentenceAudio",
    "Picture",
    "SentenceTranslation",
    "SentenceGrammarJson",
    "Level",
    "JitenRank",
    "FreqSort",
    "KanjiJson",
    "ConfusablesJson",
    "SentenceWords",
    "Sankoku",
    "Daijirin",
    "PersonalNotes",
]

VOCAB_FRONT = (
    """<!-- kukkiri_vocab: Front (Typed Reading) -->
<div class="kv-canvas" data-side="front">
  <div class="kv-meta-row">
    <span id="kv-lvl-lbl">{{#Level}}Level {{Level}}{{/Level}}</span>
    <span></span>
  </div>
  <div class="kv-front-center">
    <div class="kv-front-word">{{Expression}}</div>
    <!-- The sentence, with the word in bold, but no readings or audio: they'd give the answer away -->
    {{#Sentence}}<div class="kv-front-sent" id="kv-front-sent">{{Sentence}}</div>{{/Sentence}}
    <div class="kv-type-wrap">{{type:ExpressionReading}}</div>
    <div class="kv-front-verdict" id="kv-front-verdict"></div>
  </div>
</div>

<textarea style="display:none" hidden aria-hidden="true" id="kv-j-confs">{{ConfusablesJson}}</textarea>
<div style="display:none" id="kv-d-rdg">{{ExpressionReading}}</div>
<div style="display:none" id="kv-d-acc">{{AcceptedReadings}}</div>
<div style="display:none" id="kv-d-def">{{MainDefinition}}</div>

<script>
"""
    + SHARED_KANA_JS
    + "\n"
    + SHARED_FONT_JS
    + "\n"
    + SHARED_VOCAB_JS
    + r"""
// Marks the typed reading here, as the back will: right, wrong, or none
window.__kwkFrontVerdict = function (typed) {
  var V = window.__kwkVocab;
  var box = document.getElementById("kv-front-verdict");
  if (!V || !box) return;
  var accepted = [];
  var primary = V.toHira((document.getElementById("kv-d-rdg").textContent || "").trim());
  if (primary) accepted.push(primary);
  (document.getElementById("kv-d-acc").textContent || "").split(/[\/／、,，・;；|]+/).forEach(function (x) {
    var r = V.toHira(x.replace(/[\s　]+/g, ""));
    if (r && accepted.indexOf(r) < 0) accepted.push(r);
  });
  var mainDef = (document.getElementById("kv-d-def").textContent || "").trim();
  var res = V.gradeVocab(typed, accepted, mainDef, V.readJson("kv-j-confs", []), window.__kwkLastRaw || "");
  if (res.status === "good") {
    box.innerHTML = '<span class="kv-verdict is-good">✓ Correct</span>';
  } else if (res.status === "none") {
    box.innerHTML = '<span class="kv-verdict is-none">No answer</span>';
  } else {
    box.innerHTML = '<span class="kv-verdict is-bad">✗ Wrong · <s>' + V.esc(typed) + "</s></span>";
  }
};
(function () {
  var lvlEl = document.getElementById("kv-lvl-lbl");
  if (lvlEl && lvlEl.textContent) {
    lvlEl.textContent = lvlEl.textContent.replace(/Level\s+0+(\d)/, "Level $1");
  }
  // Optional Sentence-on-Front mode (shown by default; toggleable in card prefs)
  var frontSentEl = document.getElementById("kv-front-sent");
  if (frontSentEl) {
    var cachedP = window.__kwkVocabPrefsCache;
    if (cachedP && typeof cachedP.frontSent === "boolean") {
      if (cachedP.frontSent === false) frontSentEl.style.display = "none";
    } else {
      try {
        var rawP = window.localStorage && window.localStorage.getItem("kukkiri_vocab_prefs_v1");
        if (rawP) {
          var objP = JSON.parse(rawP);
          if (objP && objP.frontSent === false) frontSentEl.style.display = "none";
        }
      } catch (e) {}
    }
  }
  if (window.__kwkFont) {
    window.__kwkFont.applyFront([".kv-front-word", ".kv-front-sent"]);
  }
  if (window.__kwkBindKanaInput) window.__kwkBindKanaInput("__kwkVocabFrontBound");
})();
</script>"""
)

VOCAB_BACK = (
    """<!-- kukkiri_vocab: Back -->
<div class="kv-canvas" id="kv-root" data-side="back">
  <div class="kv-meta-row">
    <span id="kv-lvl-lbl">{{#Level}}Level {{Level}}{{/Level}}</span>
    <div class="kv-meta-right">
      <span class="kv-font-pill" id="kv-font-pill" style="display:none"></span>
      {{#JitenRank}}<span class="kv-freq" id="kv-freq" title="Jiten global frequency rank">Jiten #{{JitenRank}}</span>{{/JitenRank}}
      <button id="kv-prefs-btn" type="button" class="kv-icon-btn" title="Card preferences" aria-label="Card preferences">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
      </button>
    </div>
    <div class="kv-prefs-pop" id="kv-prefs-pop" style="display:none"></div>
  </div>

  <!-- Hero Row: Expression Tile + Scene Image Tile (Kiku Geometry) -->
  <div class="kv-hero-row{{#Picture}} has-pic{{/Picture}}">
    <div class="kv-word-tile">
      <div class="kv-word-line">
        <div id="kv-hero-word" class="kv-back-word">{{#ExpressionFurigana}}{{furigana:ExpressionFurigana}}{{/ExpressionFurigana}}{{^ExpressionFurigana}}{{Expression}}{{/ExpressionFurigana}}</div>
        {{#ExpressionAudio}}<span class="kv-audio-slot" id="kv-word-audio">{{ExpressionAudio}}</span>{{/ExpressionAudio}}
      </div>
      <div class="kv-sub-row" id="kv-sub-row"></div>
    </div>
    {{#Picture}}<div id="kv-pic-tile" class="kv-pic-tile" title="Click to expand">{{Picture}}</div>{{/Picture}}
  </div>

  <div class="kv-type-hidden">{{type:ExpressionReading}}</div>

  <!-- Confused-Kanji / Verb-Pair / Swapped-Kanji Contrast -->
  <div id="kv-contrast-slot"></div>

  <!-- Full-Width Example Sentence + Inline Grammar -->
  {{#Sentence}}
  <div class="kv-sent-block" id="kv-sent-block">
    <div class="kv-sent-line">
      <div id="kv-sent-jp" class="kv-sent-jp">{{#SentenceFurigana}}{{furigana:SentenceFurigana}}{{/SentenceFurigana}}{{^SentenceFurigana}}{{Sentence}}{{/SentenceFurigana}}</div>
      {{#SentenceAudio}}<span class="kv-audio-slot kv-audio-sm" id="kv-sent-audio">{{SentenceAudio}}</span>{{/SentenceAudio}}
    </div>
    {{#SentenceTranslation}}
    <div id="kv-sent-en" class="kv-sent-en"></div>
    <div style="display:none" id="kv-d-tr">{{SentenceTranslation}}</div>
    {{/SentenceTranslation}}
    {{#SentenceWords}}<div class="kv-new-words">{{SentenceWords}}</div>{{/SentenceWords}}
    <div id="kv-gram-notes" class="kv-gram-notes" style="display:none"></div>
  </div>
  {{/Sentence}}

  <!-- Full-Width Definition Box (Crisp Short Gloss + Senren/Kiku/Lapis Multi-Dict Nuance Tabs) -->
  <div class="kv-def-wrap">
    <div class="kv-def-head">
      <span id="kv-def-label">Definition</span>
      <button id="kv-dict-toggle" type="button" class="kv-def-pager" style="display:none" title="Show or hide full dictionaries">Dictionaries ▾</button>
    </div>
    <div class="kv-def-box">
      <div class="kv-def-primary">{{MainDefinition}}</div>
      <div id="kv-dict-sec" class="kv-dict-sec" style="display:none">
        <div class="kv-dict-bar">
          <div class="kv-dict-pills" id="kv-dict-pills"></div>
          <button id="kv-dlang-btn" type="button" class="kv-dlang-btn" style="display:none" title="Toggle English / Japanese dictionary text">EN+JP</button>
        </div>
        <div id="kv-dict-panes" class="kv-dict-panes">
          <div id="kv-pane-sankoku" class="kv-dict-pane" style="display:none">{{Sankoku}}</div>
          <div id="kv-pane-daijirin" class="kv-dict-pane" style="display:none">{{Daijirin}}</div>
          <div id="kv-pane-jmdict" class="kv-dict-pane kv-def-glossary" style="display:none">{{Glossary}}</div>
        </div>
      </div>
      <div id="kv-word-gram" class="kv-def-gram" style="display:none"></div>
    </div>
  </div>

  <div class="kv-pnote" id="kv-pnote-sec" style="{{^PersonalNotes}}display:none{{/PersonalNotes}}">
    <div class="kv-pnote-head">
      <span class="kv-pnote-lbl">Personal Note</span>
      <button type="button" class="kv-pnote-btn" id="kv-pnote-edit-btn" style="display:none">✎ Edit</button>
    </div>
    <div class="kv-pnote-body" id="kv-pnote-body">{{PersonalNotes}}</div>
    <div class="kv-pnote-editor" id="kv-pnote-editor" style="display:none">
      <textarea id="kv-pnote-ta" class="kv-pnote-ta" rows="3" placeholder="Write a personal mnemonic or nuance note… (Ctrl+Enter to save)"></textarea>
      <div class="kv-pnote-acts">
        <span class="kv-pnote-hint">Ctrl+Enter to save · leave blank to clear</span>
        <div class="kv-pnote-btns">
          <button type="button" class="kv-pnote-cancel" id="kv-pnote-cancel">Cancel</button>
          <button type="button" class="kv-pnote-save" id="kv-pnote-save">Save</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Quiet Kanji & Comparison Footer -->
  <div class="kv-foot" id="kv-foot" style="display:none"></div>
</div>

<!-- Floating Hover-over-Kanji Card & Image Lightbox Hosts -->
<div id="kv-float-root"></div>
<div id="kv-lb-root"></div>

<!-- Structured Card Data -->
<textarea style="display:none" hidden aria-hidden="true" id="kv-j-kanji">{{KanjiJson}}</textarea>
<textarea style="display:none" hidden aria-hidden="true" id="kv-j-confs">{{ConfusablesJson}}</textarea>
<textarea style="display:none" hidden aria-hidden="true" id="kv-j-wgram">{{WordGrammarJson}}</textarea>
<textarea style="display:none" hidden aria-hidden="true" id="kv-j-sgram">{{SentenceGrammarJson}}</textarea>
<div style="display:none" id="kv-d-expr">{{Expression}}</div>
<div style="display:none" id="kv-d-rdg">{{ExpressionReading}}</div>
<div style="display:none" id="kv-d-acc">{{AcceptedReadings}}</div>
<div style="display:none" id="kv-d-pitch">{{PitchPosition}}</div>
<div style="display:none" id="kv-d-def">{{MainDefinition}}</div>
<div style="display:none" id="kv-d-gloss">{{Glossary}}</div>

<script>
"""
    + SHARED_KANA_JS
    + "\n"
    + SHARED_FONT_JS
    + "\n"
    + SHARED_VOCAB_JS
    + r"""
(function () {
  var V = window.__kwkVocab;
  if (!V) return;

  // Clean up any floating overlay left from a previous card in Anki's persistent webview
  var floatRoot = document.getElementById("kv-float-root");
  var lbRoot = document.getElementById("kv-lb-root");
  if (floatRoot) floatRoot.innerHTML = "";
  if (lbRoot) lbRoot.innerHTML = "";

  var lvlEl = document.getElementById("kv-lvl-lbl");
  if (lvlEl && lvlEl.textContent) {
    lvlEl.textContent = lvlEl.textContent.replace(/Level\s+0+(\d)/, "Level $1");
  }
  var freqEl = document.getElementById("kv-freq");
  if (freqEl && freqEl.textContent) {
    freqEl.textContent = freqEl.textContent.replace(/#(\d+)/, function (_, num) {
      return "#" + Number(num).toLocaleString();
    });
  }
  if (window.__kwkFont) {
    window.__kwkFont.applyBack([".kv-back-word", ".kv-sent-jp"], document.getElementById("kv-font-pill"));
  }

  var expr = (document.getElementById("kv-d-expr").textContent || "").trim();
  var primaryRdg = V.toHira((document.getElementById("kv-d-rdg").textContent || "").trim());
  var rawAcc = (document.getElementById("kv-d-acc").textContent || "").split(/[\/／、,，・;；|]+/);
  var accepted = [];
  if (primaryRdg) accepted.push(primaryRdg);
  for (var i = 0; i < rawAcc.length; i++) {
    var r = V.toHira(rawAcc[i].replace(/[\s　]+/g, ""));
    if (r && accepted.indexOf(r) < 0) accepted.push(r);
  }
  var pitchPos = V.parsePitchPos((document.getElementById("kv-d-pitch").textContent || "").trim());
  var mainDef = (document.getElementById("kv-d-def").textContent || "").trim();
  var glossTxt = (document.getElementById("kv-d-gloss").textContent || "").trim();

  var kanjiMap = V.readJson("kv-j-kanji", {});
  var confs = V.readJson("kv-j-confs", []);
  var wordGram = V.readJson("kv-j-wgram", null);
  var sentGram = V.readJson("kv-j-sgram", []);
  var prefs = V.loadPrefs();

  // Extract & grade typed answer
  var code = document.getElementById("typeans");
  var typedRaw = V.extractTypedFromCode(code);
  if (code) code.style.display = "none";
  var res = V.gradeVocab(typedRaw, accepted, mainDef, confs, window.__kwkLastRaw || "");
  window.__kwkLastRaw = "";

  // Pitch accent color on hero word + sub-row (verdict + pitch graph + alt readings)
  var heroEl = document.getElementById("kv-hero-word");
  var wordTile = document.querySelector(".kv-word-tile");
  var subRow = document.getElementById("kv-sub-row");
  var moras = V.splitMoras(primaryRdg);
  var pCat = V.pitchCategory(moras.length, pitchPos);

  if (wordTile) {
    wordTile.classList.remove("is-good", "is-bad");
    if (res.status === "good") wordTile.classList.add("is-good");
    else if (res.status === "bad" || res.status === "trap" || res.status === "wrong_mode") wordTile.classList.add("is-bad");
  }

  function renderHeroAndSub() {
    if (heroEl && pCat) {
      heroEl.classList.remove("pitch-heiban", "pitch-atamadaka", "pitch-nakadaka", "pitch-odaka");
      if (prefs.pitchColor) heroEl.classList.add("pitch-" + pCat);
    }
    if (!subRow) return;
    var parts = [];
    if (res.status === "good") {
      parts.push('<span class="kv-verdict is-good">✓ Correct · ' + V.esc(res.typed) + "</span>");
    } else if (res.status === "trap" || res.status === "bad") {
      parts.push(
        '<span class="kv-verdict is-bad">✗ Wrong · <s>' + V.esc(res.typed) + '</s> <span class="kv-arrow">→</span> ' +
        '<span class="kv-correct-rdg">' + V.esc(primaryRdg) + "</span></span>"
      );
    } else if (res.status === "wrong_mode") {
      parts.push(
        '<span class="kv-verdict is-bad">✗ Wrong · typed English (<s>' + V.esc(res.typed) + '</s>) <span class="kv-arrow">→</span> ' +
        '<span class="kv-correct-rdg">' + V.esc(primaryRdg) + "</span></span>"
      );
    } else if (primaryRdg) {
      parts.push('<span class="kv-verdict is-none">' + V.esc(primaryRdg) + "</span>");
    }

    var pitchHtml = V.renderPitchGraph(primaryRdg, pitchPos, prefs.pitchColor);
    if (pitchHtml) {
      if (parts.length) parts.push('<span class="kv-dot-sep">·</span>');
      parts.push(pitchHtml);
    }
    if (accepted.length > 1) {
      parts.push('<span class="kv-dot-sep">·</span><span class="kv-alt-rdg">also ' + V.esc(accepted.slice(1).join(" / ")) + "</span>");
    }
    subRow.innerHTML = parts.join("");
  }
  renderHeroAndSub();

  // Confused-Kanji / Verb-Pair / Swapped-Kanji Contrast Box
  var contrastSlot = document.getElementById("kv-contrast-slot");
  var manualContrast = false;
  var contrastIdx = 0;
  var quizOpen = false;

  function transBadge(code, cls) {
    if (code === "vi") return '<div class="kv-rad-callout ' + cls + '"><span>Intransitive (自動詞)</span></div>';
    if (code === "vt") return '<div class="kv-rad-callout ' + cls + '"><span>Transitive (他動詞)</span></div>';
    return "";
  }

  function renderContrast() {
    if (!contrastSlot) return;
    var cf = (res.status === "trap" && res.conf && !manualContrast)
      ? res.conf
      : (manualContrast && confs.length ? confs[contrastIdx % confs.length] : null);
    if (!cf) {
      contrastSlot.innerHTML = "";
      return;
    }
    var kind = cf.kind || "twin";
    var lead;
    if (res.status === "trap" && res.conf === cf) {
      lead = '<span>You typed <strong>' + V.esc(res.typed) + '</strong> — that’s <strong>' + V.esc(cf.word) + '</strong>, not <strong>' + V.esc(expr) + "</strong></span>";
    } else if (kind === "pair") {
      lead = '<span>Transitive / Intransitive pair with <strong>' + V.esc(cf.word) + "</strong></span>";
    } else if (kind === "swap") {
      lead = '<span>Swapped-kanji pair with <strong>' + V.esc(cf.word) + "</strong></span>";
    } else {
      lead = '<span>Easily confused with <strong>' + V.esc(cf.word) + "</strong></span>";
    }

    var selfRadHtml = kind === "pair"
      ? transBadge(cf.selfTrans, "kv-rad-a")
      : (cf.selfRad
        ? '<div class="kv-rad-callout kv-rad-a"><span class="kv-rad-glyph">' + V.esc(cf.selfRad) + "</span><span>" + V.esc(cf.selfRadName || "") + "</span></div>"
        : "");
    var twinRadHtml = kind === "pair"
      ? transBadge(cf.twinTrans, "kv-rad-b")
      : (cf.twinRad
        ? '<div class="kv-rad-callout kv-rad-b"><span class="kv-rad-glyph">' + V.esc(cf.twinRad) + "</span><span>" + V.esc(cf.twinRadName || "") + "</span></div>"
        : "");

    var diffLine = "";
    if (cf.note) {
      diffLine = V.esc(cf.note);
      if (cf.selfK) diffLine = diffLine.split(V.esc(cf.selfK)).join('<span class="k-big">' + V.esc(cf.selfK) + "</span>");
      if (cf.twinK) diffLine = diffLine.split(V.esc(cf.twinK)).join('<span class="k-big">' + V.esc(cf.twinK) + "</span>");
      if (cf.selfRad && cf.selfRad !== cf.selfK && cf.selfRad !== cf.twinK) {
        diffLine = diffLine.split(V.esc(cf.selfRad)).join('<span class="r-a">' + V.esc(cf.selfRad) + "</span>");
      }
      if (cf.twinRad && cf.twinRad !== cf.selfK && cf.twinRad !== cf.twinK) {
        diffLine = diffLine.split(V.esc(cf.twinRad)).join('<span class="r-b">' + V.esc(cf.twinRad) + "</span>");
      }
    } else if (cf.selfRad && cf.twinRad) {
      diffLine =
        '<span class="k-big">' + V.esc(cf.selfK) + '</span> has <span class="r-a">' + V.esc(cf.selfRad) + " " + V.esc(cf.selfRadName || "") + "</span> (" + V.esc(cf.selfKw || "") + ")" +
        "&nbsp;·&nbsp;" +
        '<span class="k-big">' + V.esc(cf.twinK) + '</span> has <span class="r-b">' + V.esc(cf.twinRad) + " " + V.esc(cf.twinRadName || "") + "</span> (" + V.esc(cf.twinKw || "") + ")";
    }

    var nextBtn = (manualContrast && confs.length > 1)
      ? '<button id="kv-conf-next" type="button" class="kv-link-btn">' + ((contrastIdx % confs.length) + 1) + " / " + confs.length + " ▸</button>"
      : "";
    var leftGlyph = kind === "swap" ? expr : (cf.selfK || expr.charAt(0));
    var rightGlyph = kind === "swap" ? cf.word : (cf.twinK || (cf.word || "").charAt(0));
    var glyphCls = kind === "swap" ? "kv-contrast-kanji is-wide" : "kv-contrast-kanji";

    contrastSlot.innerHTML =
      '<div class="kv-contrast">' +
        '<div class="kv-contrast-top">' +
          lead +
          '<div class="kv-contrast-acts">' + nextBtn +
          '<button id="kv-quiz-btn" type="button" class="kv-link-btn">' + (quizOpen ? "Close" : "Quick check") + "</button></div>" +
        "</div>" +
        '<div class="kv-contrast-pair">' +
          '<div class="kv-contrast-side">' +
            '<div class="' + glyphCls + '">' + V.esc(leftGlyph) + "</div>" +
            "<div>" +
              '<div class="kv-contrast-word">' + V.esc(expr) + '<span class="kv-contrast-rdg">' + V.esc(primaryRdg) + "</span></div>" +
              '<div class="kv-contrast-def">' + V.esc(mainDef) + "</div>" +
              selfRadHtml +
            "</div>" +
          "</div>" +
          '<div class="kv-vs">' + (kind === "pair" ? "↔" : "vs") + "</div>" +
          '<div class="kv-contrast-side">' +
            '<div class="' + glyphCls + '">' + V.esc(rightGlyph) + "</div>" +
            "<div>" +
              '<div class="kv-contrast-word">' + V.esc(cf.word) + '<span class="kv-contrast-rdg">' + V.esc(cf.reading) + "</span></div>" +
              '<div class="kv-contrast-def">' + V.esc(cf.def || "") + "</div>" +
              twinRadHtml +
            "</div>" +
          "</div>" +
        "</div>" +
        (diffLine ? '<div class="kv-diff-sentence">' + diffLine + "</div>" : "") +
        '<div id="kv-quiz-slot"></div>' +
      "</div>";

    var nBtn = document.getElementById("kv-conf-next");
    if (nBtn) {
      nBtn.addEventListener("click", function () {
        contrastIdx = (contrastIdx + 1) % confs.length;
        quizOpen = false;
        renderContrast();
      });
    }
    var qBtn = document.getElementById("kv-quiz-btn");
    if (qBtn) {
      qBtn.addEventListener("click", function () {
        quizOpen = !quizOpen;
        renderContrast();
      });
    }
    if (quizOpen) {
      var qSlot = document.getElementById("kv-quiz-slot");
      var opts = [{ word: expr, ok: true }, { word: cf.word, ok: false }];
      if (Math.random() < 0.5) opts.reverse();
      qSlot.innerHTML =
        '<div class="kv-quiz-row">' +
          "<span>Which one means <strong>" + V.esc(mainDef) + "</strong>?</span>" +
          opts.map(function (o, idx) {
            return '<button type="button" class="kv-quiz-btn" data-qi="' + idx + '">' + V.esc(o.word) + "</button>";
          }).join("") +
          '<span id="kv-quiz-fb" style="font-size:13px;font-weight:600;"></span>' +
        "</div>";
      var qFb = document.getElementById("kv-quiz-fb");
      var qBtns = qSlot.querySelectorAll(".kv-quiz-btn");
      for (var b = 0; b < qBtns.length; b++) {
        qBtns[b].addEventListener("click", function (ev) {
          var btn = ev.currentTarget;
          var pick = opts[parseInt(btn.getAttribute("data-qi"), 10)];
          btn.classList.add(pick.ok ? "is-ok" : "is-err");
          qFb.style.color = pick.ok ? "var(--kv-good)" : "var(--kv-bad)";
          qFb.textContent = pick.ok
            ? "✓ " + expr + (cf.selfRad ? " (" + cf.selfRad + " " + (cf.selfRadName || "") + ")" : "")
            : "That’s " + cf.word + " (" + (cf.def || cf.twinKw || "") + ")";
        });
      }
    }
  }
  renderContrast();

  // Example Sentence: Per-word Hover Furigana, Translation toggle, Grammar Spans + Notes
  var sentJp = document.getElementById("kv-sent-jp");
  var sentEn = document.getElementById("kv-sent-en");
  var gramNotesEl = document.getElementById("kv-gram-notes");
  var activeGramIdx = null;
  var showTransNow = prefs.showTrans;
  var lastPointerType = "mouse";

  function setActiveGram(idx) {
    activeGramIdx = (activeGramIdx === idx) ? null : idx;
    var spans = document.querySelectorAll(".kv-gspan");
    for (var s = 0; s < spans.length; s++) {
      spans[s].classList.toggle("is-active", parseInt(spans[s].getAttribute("data-gidx"), 10) === activeGramIdx);
    }
    var rows = document.querySelectorAll(".kv-gram-item");
    for (var r = 0; r < rows.length; r++) {
      rows[r].classList.toggle("is-active", parseInt(rows[r].getAttribute("data-gidx"), 10) === activeGramIdx);
    }
  }

  function closeOpenRubies(exceptEl) {
    if (!sentJp) return;
    var open = sentJp.querySelectorAll(".kv-rword.is-furi-open");
    for (var i = 0; i < open.length; i++) {
      if (open[i] !== exceptEl) open[i].classList.remove("is-furi-open");
    }
  }

  function applySentencePrefs() {
    if (sentJp) {
      sentJp.classList.toggle("furi-hover", prefs.furiMode === "hover");
      sentJp.classList.toggle("hide-gram", !prefs.showGram);
      if (prefs.furiMode !== "hover") closeOpenRubies(null);
    }
    if (gramNotesEl && sentGram && sentGram.length) {
      gramNotesEl.style.display = prefs.showGram ? "flex" : "none";
    }
    if (sentEn) {
      var trEl = document.getElementById("kv-d-tr");
      var tr = trEl ? (trEl.textContent || "").trim() : "";
      sentEn.classList.toggle("is-hidden", !showTransNow);
      sentEn.textContent = tr;
    }
  }

  if (sentJp && sentGram && sentGram.length) {
    V.applyGrammarSpans(sentJp, sentGram);
    if (gramNotesEl) {
      gramNotesEl.innerHTML = sentGram.map(function (g, idx) {
        return (
          '<div class="kv-gram-item" data-gidx="' + idx + '">' +
            '<span class="kv-gram-form">' + V.esc(g.expression || g.surface) + "</span>" +
            (g.level ? '<span class="kv-gram-lv">' + V.esc(g.level) + "</span>" : "") +
            '<span class="kv-gram-gloss">' + V.esc(g.gloss || "") + "</span>" +
            (g.url ? '<a class="kv-gram-ext" href="' + V.esc(g.url) + '" target="_blank" rel="noopener">Grammar ↗</a>' : "") +
          "</div>"
        );
      }).join("");
      var gSpans = sentJp.querySelectorAll(".kv-gspan");
      for (var gs = 0; gs < gSpans.length; gs++) {
        gSpans[gs].addEventListener("click", function (ev) {
          setActiveGram(parseInt(ev.currentTarget.getAttribute("data-gidx"), 10));
        });
      }
      var gRows = gramNotesEl.querySelectorAll(".kv-gram-item");
      for (var gr = 0; gr < gRows.length; gr++) {
        gRows[gr].addEventListener("click", function (ev) {
          if (ev.target && ev.target.tagName === "A") return;
          setActiveGram(parseInt(ev.currentTarget.getAttribute("data-gidx"), 10));
        });
      }
    }
  }
  // Group contiguous compound <ruby> tags into single word-level hover targets AFTER grammar spans
  if (sentJp) {
    V.groupRubyWords(sentJp);
    sentJp.addEventListener("pointerdown", function (ev) {
      lastPointerType = ev.pointerType || "mouse";
    }, true);
    var rwords = sentJp.querySelectorAll(".kv-rword");
    for (var rw = 0; rw < rwords.length; rw++) {
      rwords[rw].addEventListener("click", function (ev) {
        if (!sentJp.classList.contains("furi-hover")) return;
        var isTouch = lastPointerType === "touch" || (window.matchMedia && window.matchMedia("(hover: none)").matches);
        if (!isTouch) return;
        var el = ev.currentTarget;
        if (!el.classList.contains("is-furi-open")) {
          // Tap 1 on phone: show this word's reading cleanly WITHOUT popping the big kanji modal
          closeOpenRubies(el);
          clearHoverCard();
          el.classList.add("is-furi-open");
          el.__justOpenedFuri = true;
          setTimeout(function () { el.__justOpenedFuri = false; }, 0);
        }
      }, true);
    }
  }
  if (sentEn) {
    sentEn.addEventListener("click", function () {
      showTransNow = !showTransNow;
      applySentencePrefs();
    });
  }
  applySentencePrefs();

  // Multi-Dictionary Section (Sankoku 8 / Daijirin 4 / JMdict) + Word Grammar Row
  var dictSec = document.getElementById("kv-dict-sec");
  var dictPills = document.getElementById("kv-dict-pills");
  var dictPanes = document.getElementById("kv-dict-panes");
  var dictToggle = document.getElementById("kv-dict-toggle");
  var dlangBtn = document.getElementById("kv-dlang-btn");
  var paneSk = document.getElementById("kv-pane-sankoku");
  var paneDj = document.getElementById("kv-pane-daijirin");
  var paneJm = document.getElementById("kv-pane-jmdict");

  var availTabs = [];
  if (paneSk && (paneSk.innerHTML || "").trim()) availTabs.push({ id: "sankoku", label: "Sankoku 8", el: paneSk, bilingual: true });
  if (paneDj && (paneDj.innerHTML || "").trim()) availTabs.push({ id: "daijirin", label: "Daijirin 4", el: paneDj, bilingual: true });
  if (paneJm && glossTxt && (availTabs.length > 0 || glossTxt !== mainDef)) {
    availTabs.push({ id: "jmdict", label: "JMdict", el: paneJm, bilingual: false });
  }

  var activeTabId = prefs.dictTab;
  if (!availTabs.some(function (t) { return t.id === activeTabId; }) && availTabs.length) {
    activeTabId = availTabs[0].id;
  }

  function renderDicts() {
    if (!dictSec || !availTabs.length) return;
    if (dictToggle) {
      dictToggle.style.display = "inline-block";
      dictToggle.textContent = prefs.dictOpen ? "Dictionaries ▾" : "Dictionaries ▸";
    }
    dictSec.style.display = prefs.dictOpen ? "block" : "none";
    if (!prefs.dictOpen) return;

    if (dictPills) {
      dictPills.innerHTML = availTabs.map(function (t) {
        return '<button type="button" class="kv-dict-pill' + (t.id === activeTabId ? " is-on" : "") + '" data-dtab="' + t.id + '">' + t.label + "</button>";
      }).join("");
      var pBtns = dictPills.querySelectorAll("button[data-dtab]");
      for (var p = 0; p < pBtns.length; p++) {
        pBtns[p].addEventListener("click", function (ev) {
          activeTabId = ev.currentTarget.getAttribute("data-dtab");
          prefs.dictTab = activeTabId;
          V.savePrefs(prefs);
          renderDicts();
        });
      }
    }
    var curTab = null;
    for (var ti = 0; ti < availTabs.length; ti++) {
      var isAct = availTabs[ti].id === activeTabId;
      availTabs[ti].el.style.display = isAct ? "block" : "none";
      if (isAct) curTab = availTabs[ti];
    }
    if (dictPanes) dictPanes.setAttribute("data-dlang", prefs.dictLang || "both");
    if (dlangBtn) {
      dlangBtn.style.display = (curTab && curTab.bilingual) ? "inline-flex" : "none";
      dlangBtn.textContent = prefs.dictLang === "en" ? "EN" : (prefs.dictLang === "jp" ? "JP" : "EN+JP");
    }
  }
  if (dictToggle) {
    dictToggle.addEventListener("click", function () {
      prefs.dictOpen = !prefs.dictOpen;
      V.savePrefs(prefs);
      renderDicts();
    });
  }
  if (dlangBtn) {
    dlangBtn.addEventListener("click", function () {
      var order = ["both", "en", "jp"];
      var nxt = order[(order.indexOf(prefs.dictLang) + 1) % order.length];
      prefs.dictLang = nxt;
      V.savePrefs(prefs);
      renderDicts();
    });
  }
  renderDicts();

  var wordGramEl = document.getElementById("kv-word-gram");
  if (wordGramEl && wordGram && wordGram.gloss) {
    wordGramEl.style.display = "flex";
    wordGramEl.innerHTML =
      "<span>" + (wordGram.level ? "<strong>" + V.esc(wordGram.level) + "</strong> · " : "") + V.esc(wordGram.gloss) + "</span>" +
      (wordGram.url ? '<a href="' + V.esc(wordGram.url) + '" target="_blank" rel="noopener">Grammar guide ↗</a>' : "");
  }

  // Inline 1-click PersonalNotes editor (Desktop via Kukkiri Gate pycmd)
  var pnoteSec = document.getElementById("kv-pnote-sec");
  var pnoteBody = document.getElementById("kv-pnote-body");
  var pnoteEditBtn = document.getElementById("kv-pnote-edit-btn");
  var pnoteEditor = document.getElementById("kv-pnote-editor");
  var pnoteTa = document.getElementById("kv-pnote-ta");
  var pnoteSave = document.getElementById("kv-pnote-save");
  var pnoteCancel = document.getElementById("kv-pnote-cancel");
  var canEditPnote = Boolean(window.__kukkiriGateActive && typeof window.pycmd === "function");
  var curPnote = pnoteBody ? (pnoteBody.innerText || pnoteBody.textContent || "").replace(/\r\n/g, "\n").trim() : "";

  function notifyPnoteFocus(on) {
    if (!canEditPnote) return;
    try { window.pycmd("kukkiri_pnote_focus:" + (on ? "1" : "0")); } catch (e) {}
  }

  function syncPnoteView() {
    if (!pnoteSec || !pnoteBody) return;
    var hasVal = Boolean(curPnote);
    notifyPnoteFocus(false);
    pnoteSec.style.display = hasVal ? "block" : "none";
    pnoteBody.style.display = "block";
    pnoteBody.textContent = curPnote;
    if (pnoteEditor) pnoteEditor.style.display = "none";
    if (pnoteEditBtn) pnoteEditBtn.style.display = (canEditPnote && hasVal) ? "inline-flex" : "none";
  }

  function openPnoteEditor() {
    if (!canEditPnote || !pnoteSec || !pnoteBody || !pnoteEditor || !pnoteTa) return;
    pnoteSec.style.display = "block";
    pnoteBody.style.display = "none";
    if (pnoteEditBtn) pnoteEditBtn.style.display = "none";
    pnoteEditor.style.display = "block";
    pnoteTa.value = curPnote;
    notifyPnoteFocus(true);
    try { pnoteTa.focus(); pnoteTa.setSelectionRange(pnoteTa.value.length, pnoteTa.value.length); } catch (e) {}
    setTimeout(function () { try { pnoteTa.focus(); pnoteTa.setSelectionRange(pnoteTa.value.length, pnoteTa.value.length); } catch (e) {} }, 20);
  }

  function commitPnoteSave() {
    if (!canEditPnote || !pnoteTa) return;
    curPnote = pnoteTa.value.replace(/\r\n/g, "\n").trim();
    try {
      window.pycmd("kukkiri_save_pnote:" + JSON.stringify({ text: curPnote }));
    } catch (e) {}
    syncPnoteView();
    renderFooter();
  }

  if (pnoteTa && !pnoteTa.__kvBound) {
    pnoteTa.__kvBound = true;
    pnoteTa.addEventListener("focus", function () { notifyPnoteFocus(true); });
    pnoteTa.addEventListener("blur", function () { notifyPnoteFocus(false); });
    ["keydown", "keyup", "keypress"].forEach(function (evName) {
      pnoteTa.addEventListener(evName, function (ev) {
        ev.stopPropagation();
        if (evName === "keydown") {
          if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
            ev.preventDefault();
            commitPnoteSave();
          } else if (ev.key === "Escape") {
            ev.preventDefault();
            syncPnoteView();
          }
        }
      });
    });
  }
  if (pnoteEditBtn) pnoteEditBtn.addEventListener("click", openPnoteEditor);
  if (pnoteSave) pnoteSave.addEventListener("click", commitPnoteSave);
  if (pnoteCancel) pnoteCancel.addEventListener("click", syncPnoteView);
  syncPnoteView();

  // Quiet Kanji + Compare + Add Note Footer
  var foot = document.getElementById("kv-foot");
  var heroKanji = [];
  var kRe = /[\u4e00-\u9fff\u3400-\u4dbf]/g;
  var km;
  while ((km = kRe.exec(expr)) !== null) {
    if (kanjiMap[km[0]] && heroKanji.indexOf(km[0]) < 0) heroKanji.push(km[0]);
  }
  function contrastFootLabel() {
    if (manualContrast) return "Hide comparison";
    var c0 = confs[0];
    if (!c0) return "Compare";
    if (c0.kind === "pair") return "Pair: " + c0.word + (c0.twinTrans ? " (" + c0.twinTrans + ")" : "");
    if (c0.kind === "swap") return "Swapped: " + c0.word;
    return "Compare with " + c0.word;
  }
  function renderFooter() {
    if (!foot) return;
    var items = [];
    for (var i = 0; i < heroKanji.length; i++) {
      var ch = heroKanji[i];
      items.push('<button type="button" class="kv-foot-btn" data-kanji="' + V.esc(ch) + '">' + V.esc(ch) + " " + V.esc(kanjiMap[ch].kw || "") + "</button>");
    }
    if (confs.length && res.status !== "trap") {
      items.push('<button type="button" class="kv-foot-btn" id="kv-tog-contrast">' + V.esc(contrastFootLabel()) + "</button>");
    }
    if (canEditPnote && !curPnote) {
      items.push('<button type="button" class="kv-foot-btn" id="kv-add-pnote">+ Note</button>');
    }
    if (items.length) {
      foot.style.display = "flex";
      foot.innerHTML = items.join('<span class="kv-foot-sep">·</span>');
      var tc = document.getElementById("kv-tog-contrast");
      if (tc) {
        tc.addEventListener("click", function () {
          manualContrast = !manualContrast;
          quizOpen = false;
          renderContrast();
          renderFooter();
          bindKanjiHovers(foot);
        });
      }
      var addPn = document.getElementById("kv-add-pnote");
      if (addPn) {
        addPn.addEventListener("click", openPnoteEditor);
      }
      bindKanjiHovers(foot);
    } else {
      foot.style.display = "none";
      foot.innerHTML = "";
    }
  }

  // Kiku-Style Floating Hover-over-Kanji Card (Hero Word + Example Sentence + Footer)
  var hideTimer = null;
  var activeAnchor = null;

  function clearHoverCard() {
    if (hideTimer) { clearTimeout(hideTimer); hideTimer = null; }
    if (activeAnchor) { activeAnchor.classList.remove("is-hovered"); activeAnchor = null; }
    var fr = document.getElementById("kv-float-root");
    if (fr) fr.innerHTML = "";
  }

  function scheduleHide() {
    if (hideTimer) clearTimeout(hideTimer);
    hideTimer = setTimeout(clearHoverCard, 160);
  }

  function showKanjiHover(ch, anchorEl) {
    var info = kanjiMap[ch];
    var fr = document.getElementById("kv-float-root");
    if (!info || !fr) return;
    if (hideTimer) { clearTimeout(hideTimer); hideTimer = null; }
    if (activeAnchor && activeAnchor !== anchorEl) activeAnchor.classList.remove("is-hovered");
    activeAnchor = anchorEl;
    anchorEl.classList.add("is-hovered");

    var partsStr = "";
    if (info.parts && info.parts.length) {
      partsStr = info.parts.map(function (p) {
        return V.esc(p.g || "") + (p.n ? " " + V.esc(p.n) : "");
      }).join(" + ");
    }
    var wordsHtml = "";
    if (info.words && info.words.length) {
      wordsHtml = '<div class="kv-fk-words">' + info.words.map(function (w) {
        return '<span class="kv-fk-word"><span class="kv-fk-word-jp">' + V.esc(w[0]) + '</span><span class="kv-fk-word-rdg">' + V.esc(w[1] || "") + "</span></span>";
      }).join("") + "</div>";
    }

    fr.innerHTML =
      '<div class="kv-float-kpop" id="kv-float-pop">' +
        '<div class="kv-fk-head">' +
          '<div class="kv-fk-char">' + V.esc(ch) + "</div>" +
          '<div style="min-width:0;flex:1;">' +
            '<div class="kv-fk-kw"><span>' + V.esc(info.kw || "") + "</span>" + (info.lv ? '<span class="kv-fk-lvl">Level ' + V.esc(info.lv) + "</span>" : "") + "</div>" +
            (info.rdgs ? '<div class="kv-fk-rdgs">' + V.esc(info.rdgs) + "</div>" : "") +
          "</div>" +
        "</div>" +
        (partsStr ? '<div class="kv-fk-parts">' + partsStr + "</div>" : "") +
        (info.diff ? '<div class="kv-fk-diff">' + V.esc(info.diff) + "</div>" : "") +
        wordsHtml +
      "</div>";

    var pop = document.getElementById("kv-float-pop");
    if (!pop) return;
    var rect = anchorEl.getBoundingClientRect();
    var pw = pop.offsetWidth || 300;
    var ph = pop.offsetHeight || 160;
    var left = rect.left + rect.width / 2 - pw / 2;
    left = Math.max(10, Math.min(window.innerWidth - pw - 10, left));
    var top = rect.bottom + 8;
    // Stay clear of both single-ruby <rt> and multi-kanji word-level .kv-rword-rt when flipping above
    var rword = anchorEl.closest ? anchorEl.closest(".kv-rword") : null;
    var rt = rword ? (rword.querySelector(".kv-rword-rt") || rword.querySelector("rt")) : null;
    if (!rt && anchorEl.closest) {
      var ruby = anchorEl.closest("ruby");
      rt = ruby ? ruby.querySelector("rt") : null;
    }
    var above = rt ? Math.min(rect.top, rt.getBoundingClientRect().top) : rect.top;
    if (top + ph > window.innerHeight - 10 && above - ph - 8 > 10) {
      top = above - ph - 8;
    }
    pop.style.left = Math.round(left) + "px";
    pop.style.top = Math.round(top) + "px";

    pop.addEventListener("mouseenter", function () {
      if (hideTimer) { clearTimeout(hideTimer); hideTimer = null; }
    });
    pop.addEventListener("mouseleave", scheduleHide);
  }

  function bindKanjiHovers(container) {
    if (!container) return;
    var els = container.querySelectorAll("[data-kanji]");
    for (var i = 0; i < els.length; i++) {
      if (els[i].__kvHoverBound) continue;
      els[i].__kvHoverBound = true;
      els[i].addEventListener("pointerenter", function (ev) {
        if (ev.pointerType === "touch") return;
        var el = ev.currentTarget;
        showKanjiHover(el.getAttribute("data-kanji"), el);
      });
      els[i].addEventListener("mouseleave", scheduleHide);
      // Click opens kanji card (except Tap 1 on a phone in hover-furigana sentence, which shows reading first)
      els[i].addEventListener("click", function (ev) {
        var el = ev.currentTarget;
        var rword = el.closest ? el.closest(".kv-rword") : null;
        if (rword && rword.__justOpenedFuri) return;
        if (activeAnchor === el) clearHoverCard();
        else showKanjiHover(el.getAttribute("data-kanji"), el);
      });
    }
  }

  if (heroEl) V.wrapKanjiForHover(heroEl, kanjiMap);
  if (sentJp) V.wrapKanjiForHover(sentJp, kanjiMap);
  renderFooter();
  bindKanjiHovers(document.getElementById("kv-root"));

  // Lightbox on Scene Picture
  var picTile = document.getElementById("kv-pic-tile");
  function closeLightbox() {
    var lr = document.getElementById("kv-lb-root");
    if (lr) lr.innerHTML = "";
  }
  if (picTile && lbRoot) {
    picTile.addEventListener("click", function () {
      var img = picTile.querySelector("img");
      if (!img) return;
      // Built as elements: Anki rewrites any "img src" it finds in a card's text, script strings included
      var box = document.createElement("div");
      box.className = "kv-lightbox";
      box.appendChild(img.cloneNode(false));
      box.addEventListener("click", closeLightbox);
      lbRoot.innerHTML = "";
      lbRoot.appendChild(box);
    });
  }

  // Quiet Settings Popover (hides Translation row automatically if note has no translation)
  var prefsBtn = document.getElementById("kv-prefs-btn");
  var prefsPop = document.getElementById("kv-prefs-pop");
  function renderPrefsPop() {
    if (!prefsPop) return;
    var fontOn = window.__kwkFont ? window.__kwkFont.isEnabled() : false;
    var transRow = sentEn
      ? '<div class="kv-pref-row"><span>Translation</span><div class="kv-pref-seg">' +
          '<button type="button" data-pk="showTrans" data-pv="0" class="' + (!prefs.showTrans ? "is-on" : "") + '">Blur</button>' +
          '<button type="button" data-pk="showTrans" data-pv="1" class="' + (prefs.showTrans ? "is-on" : "") + '">Always</button>' +
        "</div></div>"
      : "";
    var dictRows = availTabs.length
      ? '<div class="kv-pref-row"><span>Full dicts</span><div class="kv-pref-seg">' +
          '<button type="button" data-pk="dictOpen" data-pv="1" class="' + (prefs.dictOpen ? "is-on" : "") + '">Show</button>' +
          '<button type="button" data-pk="dictOpen" data-pv="0" class="' + (!prefs.dictOpen ? "is-on" : "") + '">Hide</button>' +
        "</div></div>" +
        '<div class="kv-pref-row"><span>Dict text</span><div class="kv-pref-seg">' +
          '<button type="button" data-pk="dictLang" data-pv="both" class="' + (prefs.dictLang === "both" ? "is-on" : "") + '">EN+JP</button>' +
          '<button type="button" data-pk="dictLang" data-pv="en" class="' + (prefs.dictLang === "en" ? "is-on" : "") + '">EN</button>' +
          '<button type="button" data-pk="dictLang" data-pv="jp" class="' + (prefs.dictLang === "jp" ? "is-on" : "") + '">JP</button>' +
        "</div></div>"
      : "";
    prefsPop.innerHTML =
      '<div class="kv-pref-row"><span>Sentence furigana</span><div class="kv-pref-seg">' +
        '<button type="button" data-pk="furiMode" data-pv="hover" class="' + (prefs.furiMode === "hover" ? "is-on" : "") + '">Hover</button>' +
        '<button type="button" data-pk="furiMode" data-pv="always" class="' + (prefs.furiMode === "always" ? "is-on" : "") + '">Always</button>' +
      "</div></div>" +
      '<div class="kv-pref-row"><span>Front sentence</span><div class="kv-pref-seg">' +
        '<button type="button" data-pk="frontSent" data-pv="1" class="' + (prefs.frontSent ? "is-on" : "") + '">Show</button>' +
        '<button type="button" data-pk="frontSent" data-pv="0" class="' + (!prefs.frontSent ? "is-on" : "") + '">Hide</button>' +
      "</div></div>" +
      '<div class="kv-pref-row"><span>Grammar notes</span><div class="kv-pref-seg">' +
        '<button type="button" data-pk="showGram" data-pv="1" class="' + (prefs.showGram ? "is-on" : "") + '">Show</button>' +
        '<button type="button" data-pk="showGram" data-pv="0" class="' + (!prefs.showGram ? "is-on" : "") + '">Hide</button>' +
      "</div></div>" +
      transRow +
      dictRows +
      '<div class="kv-pref-row"><span>Pitch color</span><div class="kv-pref-seg">' +
        '<button type="button" data-pk="pitchColor" data-pv="1" class="' + (prefs.pitchColor ? "is-on" : "") + '">On</button>' +
        '<button type="button" data-pk="pitchColor" data-pv="0" class="' + (!prefs.pitchColor ? "is-on" : "") + '">Off</button>' +
      "</div></div>" +
      '<div class="kv-pref-row"><span>Font shuffle</span><div class="kv-pref-seg">' +
        '<button type="button" data-pk="fontRand" data-pv="1" class="' + (fontOn ? "is-on" : "") + '">On</button>' +
        '<button type="button" data-pk="fontRand" data-pv="0" class="' + (!fontOn ? "is-on" : "") + '">Off</button>' +
      "</div></div>";
    var pbs = prefsPop.querySelectorAll("button[data-pk]");
    for (var i = 0; i < pbs.length; i++) {
      pbs[i].addEventListener("click", function (ev) {
        ev.stopPropagation();
        var k = ev.currentTarget.getAttribute("data-pk");
        var v = ev.currentTarget.getAttribute("data-pv");
        if (k === "furiMode") prefs.furiMode = v;
        else if (k === "frontSent") prefs.frontSent = (v === "1");
        else if (k === "showGram") prefs.showGram = (v === "1");
        else if (k === "showTrans") { prefs.showTrans = (v === "1"); showTransNow = prefs.showTrans; }
        else if (k === "dictOpen") prefs.dictOpen = (v === "1");
        else if (k === "dictLang") prefs.dictLang = v;
        else if (k === "pitchColor") prefs.pitchColor = (v === "1");
        else if (k === "fontRand" && window.__kwkFont) {
          window.__kwkFont.setEnabled(v === "1");
          window.__kwkFont.applyBack([".kv-back-word", ".kv-sent-jp"], document.getElementById("kv-font-pill"));
        }
        V.savePrefs(prefs);
        renderPrefsPop();
        renderHeroAndSub();
        applySentencePrefs();
        renderDicts();
      });
    }
  }
  if (prefsBtn && prefsPop) {
    prefsBtn.addEventListener("click", function (ev) {
      ev.stopPropagation();
      var open = prefsPop.style.display === "none";
      prefsPop.style.display = open ? "flex" : "none";
      prefsBtn.classList.toggle("is-open", open);
      if (open) renderPrefsPop();
    });
  }

  // Escape key cleanly dismisses open lightbox, kanji popover, furigana, or settings popover
  window.__kwkVocabKeyHandler = function (ev) {
    if (ev.key !== "Escape") return;
    var tag = ev.target && ev.target.tagName ? ev.target.tagName.toUpperCase() : "";
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (ev.target && ev.target.isContentEditable)) return;
    if (!document.getElementById("kv-root")) return;
    closeLightbox();
    clearHoverCard();
    closeOpenRubies(null);
    if (prefsPop) prefsPop.style.display = "none";
    if (prefsBtn) prefsBtn.classList.remove("is-open");
  };

  // One-time document-level dismissal & shortcut hooks (safe across Anki card transitions)
  if (!window.__kwkVocabGlobalBound) {
    window.__kwkVocabGlobalBound = true;
    document.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;
      if (!t.closest("#kv-float-pop") && !t.closest("[data-kanji]")) {
        var fr = document.getElementById("kv-float-root");
        if (fr) fr.innerHTML = "";
        var hs = document.querySelectorAll(".kv-khover.is-hovered");
        for (var i = 0; i < hs.length; i++) hs[i].classList.remove("is-hovered");
      }
      if (!t.closest(".kv-rword")) {
        var rws = document.querySelectorAll(".kv-rword.is-furi-open");
        for (var j = 0; j < rws.length; j++) rws[j].classList.remove("is-furi-open");
      }
      if (!t.closest("#kv-prefs-pop") && !t.closest("#kv-prefs-btn")) {
        var pp = document.getElementById("kv-prefs-pop");
        var pb = document.getElementById("kv-prefs-btn");
        if (pp) pp.style.display = "none";
        if (pb) pb.classList.remove("is-open");
      }
    });
    document.addEventListener("keydown", function (ev) {
      if (typeof window.__kwkVocabKeyHandler === "function") {
        window.__kwkVocabKeyHandler(ev);
      }
    });
  }
})();
</script>"""
)

KUKKIRI_VOCAB_TEMPLATES = [
    {"name": "Vocab Reading", "qfmt": VOCAB_FRONT, "afmt": VOCAB_BACK},
]
