"""Card templates and JS for the `kukkiri_kanji` note type (Meaning, Reading, Twin Picker)."""

from __future__ import annotations

from kukkiri.templates.kanji_js import SHARED_KWK_CORE_JS
from kukkiri.templates.shared import (
    SHARED_FONT_JS,
    SHARED_KANA_JS,
    SHARED_LVL_DECORATE_JS,
)

KIKU_TYPED_KANJI_MODEL_NAME = "kukkiri_kanji"

KIKU_TYPED_KANJI_FIELDS = [
    "Kanji",
    "Keyword",
    "AcceptedMeanings",
    "PrimaryReading",
    "AcceptedReadings",
    "ReadingsJson",
    "ComponentsJson",
    "ConfusablesJson",
    "AnchorWordsJson",
    "Level",
    "Meta",
    "HasTwins",
    "UnlockWordsCount",
    "EnableTwinPicker",
    "PersonalNotes",
]

# Shared HTML blocks reused across Meaning Back, Reading Back, and Twin Picker Back
_KANJI_PNOTE_SEC_HTML = """  <div class="kwk-card-sec kwk-pnote-sec" id="kwk-pnote-sec" style="{{^PersonalNotes}}display:none{{/PersonalNotes}}">
    <div class="kwk-sec-head">
      <span class="kwk-sec-title">Personal Note / Mnemonic</span>
      <button type="button" class="kwk-pnote-btn" id="kwk-pnote-edit-btn" style="display:none">✎ Edit</button>
    </div>
    <div class="kwk-pnote-body" id="kwk-pnote-body">{{PersonalNotes}}</div>
    <div class="kwk-pnote-editor" id="kwk-pnote-editor" style="display:none">
      <textarea id="kwk-pnote-ta" class="kwk-pnote-ta" rows="3" placeholder="Write a personal mnemonic or note… (Ctrl+Enter to save)"></textarea>
      <div class="kwk-pnote-acts">
        <span class="kwk-pnote-hint" id="kwk-pnote-status">Ctrl+Enter to save · leave blank to clear</span>
        <div class="kwk-pnote-btns">
          <button type="button" class="kwk-pnote-cancel" id="kwk-pnote-cancel">Cancel</button>
          <button type="button" class="kwk-pnote-save" id="kwk-pnote-save">Save</button>
        </div>
      </div>
    </div>
  </div>"""

_KANJI_COMP_SEC_HTML = """  <div class="kwk-card-sec" id="kwk-comp-sec" style="display:none">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Components</span></div>
    <div class="kwk-comp-row" id="kwk-comp-row"></div>
    <div id="kwk-keisei-slot" style="display:none"></div>
  </div>"""

_KANJI_TAIL_SECS_HTML = """  <div class="kwk-card-sec" id="kwk-twins-sec" style="display:none"></div>
  <div class="kwk-card-sec" id="kwk-words-sec" style="display:none"></div>
  <div class="kwk-pnote-add-wrap" id="kwk-pnote-add-wrap" style="display:none">
    <button type="button" class="kwk-pnote-add-btn" id="kwk-pnote-add-btn">+ Add personal note / mnemonic</button>
  </div>"""

_KANJI_BACK_DATA_HTML = """<script type="application/json" id="kwk-j-readings">{{ReadingsJson}}</script>
<script type="application/json" id="kwk-j-comps">{{ComponentsJson}}</script>
<script type="application/json" id="kwk-j-twins">{{ConfusablesJson}}</script>
<script type="application/json" id="kwk-j-words">{{AnchorWordsJson}}</script>
<div style="display:none" id="kwk-d-kanji">{{Kanji}}</div>
<div style="display:none" id="kwk-d-kw">{{Keyword}}</div>
<div style="display:none" id="kwk-d-accm">{{AcceptedMeanings}}</div>
<div style="display:none" id="kwk-d-accr">{{AcceptedReadings}}</div>
<div style="display:none" id="kwk-d-pr">{{PrimaryReading}}</div>"""

# ---------------------------------------------------------------------------
# Card 1: Kanji Meaning (Typed English)
# ---------------------------------------------------------------------------
MEANING_FRONT = (
    """<!-- kiku_typed_kanji: Card 1 - Kanji Meaning (Typed English) -->
<div class="kwk-wrap kwk-mode-meaning" data-side="front">
  <div class="kwk-topbar">
    <span class="kwk-lvl" data-lvl="{{Level}}">L{{Level}}</span>
    <span class="kwk-badge kwk-badge-meaning">KANJI MEANING</span>
    <button type="button" class="kwk-font-btn" id="kwk-font-btn" title="Toggle random Japanese fonts">Aa</button>
  </div>

  <div class="kwk-hero">
    <div class="kwk-kanji">{{Kanji}}</div>
  </div>

  <div class="kwk-type-wrap">
    {{type:Keyword}}
  </div>
</div>

<script>
"""
    + SHARED_LVL_DECORATE_JS
    + "\n"
    + SHARED_FONT_JS
    + r"""
(function () {
  if (window.__kwkFont) window.__kwkFont.bindToggleButton("kwk-font-btn", [".kwk-kanji"]);
  var input = document.getElementById("typeans");
  if (!input || input.tagName !== "INPUT" || input.__kwkInit) return;
  input.__kwkInit = true;
  input.setAttribute("placeholder", "type English meaning...");
  input.setAttribute("autocomplete", "off");
  input.setAttribute("autocapitalize", "off");
  input.setAttribute("spellcheck", "false");
  ["keydown", "keyup", "keypress"].forEach(function (evName) {
    input.addEventListener(evName, function (e) {
      if (e.key !== "Enter") e.stopPropagation();
    });
  });
  try { input.focus(); } catch (e) {}
  if (typeof requestAnimationFrame === "function") {
    requestAnimationFrame(function () {
      if (document.activeElement !== input) { try { input.focus(); } catch (e) {} }
    });
  }
})();
</script>
"""
)

MEANING_BACK = (
    """<!-- kiku_typed_kanji: Card 1 Back - Kanji Meaning -->
<div class="kwk-wrap kwk-mode-meaning" data-side="back">
  <div class="kwk-topbar">
    <span class="kwk-lvl" data-lvl="{{Level}}">LEVEL {{Level}}</span>
    <span class="kwk-badge kwk-badge-meaning">KANJI MEANING</span>
    <span class="kwk-meta-top">{{Meta}}</span>
    <span class="kwk-font-pill" id="kwk-font-pill" style="display:none"></span>
  </div>

  <div class="kwk-hero kwk-hero-back">
    <div class="kwk-kanji kwk-kanji-sm">{{Kanji}}</div>
    <div class="kwk-answer-col">
      <div id="kwk-verdict"></div>
      <div class="kwk-primary-ans" id="kwk-primary-kw">{{Keyword}}</div>
      <div class="kwk-alts" id="kwk-meaning-alts"></div>
    </div>
  </div>

  <div class="kwk-type-hidden">{{type:Keyword}}</div>
  <div id="kwk-trap-slot"></div>

"""
    + _KANJI_PNOTE_SEC_HTML
    + "\n\n"
    + _KANJI_COMP_SEC_HTML
    + """

  <div class="kwk-card-sec">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Readings (real-world usage)</span></div>
    <div class="kwk-rdg-row" id="kwk-rdg-row"></div>
  </div>

"""
    + _KANJI_TAIL_SECS_HTML
    + "\n</div>\n\n"
    + _KANJI_BACK_DATA_HTML
    + "\n\n<script>\n"
    + SHARED_KANA_JS
    + "\n"
    + SHARED_FONT_JS
    + "\n"
    + SHARED_KWK_CORE_JS
    + r"""
(function () {
  var K = window.__kwk;
  if (window.__kwkFont) window.__kwkFont.applyBack([".kwk-kanji"], document.getElementById("kwk-font-pill"));
  var kanji = (document.getElementById("kwk-d-kanji").textContent || "").trim();
  var kw = (document.getElementById("kwk-d-kw").textContent || "").trim();
  var pr = (document.getElementById("kwk-d-pr").textContent || "").trim();
  var accM = (document.getElementById("kwk-d-accm").textContent || "").split("/").map(function (x) { return x.trim(); }).filter(Boolean);
  var accR = (document.getElementById("kwk-d-accr").textContent || "").split("/").map(function (x) { return K.toHira(x.trim()); }).filter(Boolean);
  var rdgs = K.readJson("kwk-j-readings", []);
  var comps = K.readJson("kwk-j-comps", []);
  var twins = K.readJson("kwk-j-twins", []);
  var words = K.readJson("kwk-j-words", []);

  var code = document.getElementById("typeans");
  var typedRaw = K.extractTypedFromCode(code);
  if (code) code.style.display = "none";

  var res = K.gradeMeaning(typedRaw, accM, accR, twins);
  var vBox = document.getElementById("kwk-verdict");
  var trapSlot = document.getElementById("kwk-trap-slot");
  var trappedK = null;

  K.applyHeroResultState(document.querySelector(".kwk-hero-back"), res.status);

  if (vBox) {
    if (res.status === "good") {
      var note = res.fuzzy ? " <span class=\"kwk-v-sub\">(typo: " + K.esc(res.typed) + ")</span>" : "";
      vBox.innerHTML = "<div class=\"tmw-verdict good\"><span class=\"tmw-mark\">✓</span>Correct · " + K.esc(res.matched) + note + "</div>";
    } else if (res.status === "trap") {
      trappedK = res.twin.k;
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span>Wrong · <s>" + K.esc(res.typed) + "</s></div>";
      if (trapSlot) trapSlot.innerHTML = K.renderTrapBanner(kanji, kw, comps, res.twin, "meaning", res.typed);
    } else if (res.status === "wrong_mode") {
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span>Wrong · typed reading (" + K.esc(res.kana) + ")</div>";
    } else if (res.status === "none") {
      vBox.innerHTML = "<div class=\"tmw-verdict none\">No answer</div>";
    } else if (res.status === "bad") {
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span>Wrong · <s>" + K.esc(res.typed) + "</s></div>";
    }
  }

  // Accepted synonyms
  var altsBox = document.getElementById("kwk-meaning-alts");
  if (altsBox && accM.length > 1) {
    var altHtml = [];
    for (var i = 1; i < accM.length; i++) {
      var isHit = res.status === "good" && res.matchIdx === i;
      altHtml.push("<span class=\"tmw-alt" + (isHit ? " tmw-hit" : "") + "\">" + K.esc(accM[i]) + "</span>");
    }
    altsBox.innerHTML = "<span class=\"tmw-alts-label\">also accepted</span> " + altHtml.join("");
  }

  K.renderReadingsRow(document.getElementById("kwk-rdg-row"), rdgs, null);
  K.renderKanjiBackSections(kanji, kw, pr, comps, twins, words, trappedK);
})();
</script>
"""
)

# ---------------------------------------------------------------------------
# Card 2: Kanji Reading (Typed Romaji/Kana, matching kiku_typed)
# ---------------------------------------------------------------------------
READING_FRONT = (
    """<!-- kiku_typed_kanji: Card 2 - Kanji Reading (Typed Kana/Romaji) -->
<div class="kwk-wrap kwk-mode-reading" data-side="front">
  <div class="kwk-topbar">
    <span class="kwk-lvl" data-lvl="{{Level}}">L{{Level}}</span>
    <span class="kwk-badge kwk-badge-reading">KANJI READING</span>
    <button type="button" class="kwk-font-btn" id="kwk-font-btn" title="Toggle random Japanese fonts">Aa</button>
  </div>

  <div class="kwk-hero">
    <div class="kwk-kanji">{{Kanji}}</div>
  </div>

  <div class="kwk-type-wrap">
    {{type:PrimaryReading}}
  </div>
</div>

<script>
"""
    + SHARED_LVL_DECORATE_JS
    + "\n"
    + SHARED_FONT_JS
    + "\n"
    + SHARED_KANA_JS
    + r"""
(function () {
  if (window.__kwkFont) window.__kwkFont.bindToggleButton("kwk-font-btn", [".kwk-kanji"]);
  if (window.__kwkBindKanaInput) window.__kwkBindKanaInput("__kwkRdgBound");
})();
</script>
"""
)

READING_BACK = (
    """<!-- kiku_typed_kanji: Card 2 Back - Kanji Reading -->
<div class="kwk-wrap kwk-mode-reading" data-side="back">
  <div class="kwk-topbar">
    <span class="kwk-lvl" data-lvl="{{Level}}">LEVEL {{Level}}</span>
    <span class="kwk-badge kwk-badge-reading">KANJI READING</span>
    <span class="kwk-meta-top">{{Meta}}</span>
    <span class="kwk-font-pill" id="kwk-font-pill" style="display:none"></span>
  </div>

  <div class="kwk-hero kwk-hero-back">
    <div class="kwk-kanji kwk-kanji-sm">{{Kanji}}</div>
    <div class="kwk-answer-col">
      <div id="kwk-verdict"></div>
      <div class="kwk-primary-ans kwk-primary-rdg" id="kwk-primary-rdg">{{PrimaryReading}}</div>
      <div class="tmw-romaji" id="kwk-primary-rom"></div>
      <div class="kwk-kw-sub">Meaning: <strong>{{Keyword}}</strong></div>
    </div>
  </div>

  <div class="kwk-type-hidden">{{type:PrimaryReading}}</div>
  <div id="kwk-trap-slot"></div>

"""
    + _KANJI_PNOTE_SEC_HTML
    + """

  <div class="kwk-card-sec">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Accepted Readings (real-world usage)</span></div>
    <div class="kwk-rdg-row" id="kwk-rdg-row"></div>
    <div class="kwk-alts" id="kwk-extra-rdgs"></div>
  </div>

"""
    + _KANJI_COMP_SEC_HTML
    + "\n\n"
    + _KANJI_TAIL_SECS_HTML
    + "\n</div>\n\n"
    + _KANJI_BACK_DATA_HTML
    + "\n\n<script>\n"
    + SHARED_KANA_JS
    + "\n"
    + SHARED_FONT_JS
    + "\n"
    + SHARED_KWK_CORE_JS
    + r"""
(function () {
  var K = window.__kwk;
  if (window.__kwkFont) window.__kwkFont.applyBack([".kwk-kanji"], document.getElementById("kwk-font-pill"));
  var kanji = (document.getElementById("kwk-d-kanji").textContent || "").trim();
  var kw = (document.getElementById("kwk-d-kw").textContent || "").trim();
  var pr = K.toHira((document.getElementById("kwk-d-pr").textContent || "").trim());
  var accM = (document.getElementById("kwk-d-accm").textContent || "").split("/").map(function (x) { return x.trim(); }).filter(Boolean);
  var accR = (document.getElementById("kwk-d-accr").textContent || "").split("/").map(function (x) { return K.toHira(x.trim()); }).filter(Boolean);
  if (pr && accR.indexOf(pr) < 0) accR.unshift(pr);
  var rdgs = K.readJson("kwk-j-readings", []);
  var comps = K.readJson("kwk-j-comps", []);
  var twins = K.readJson("kwk-j-twins", []);
  var words = K.readJson("kwk-j-words", []);

  var romEl = document.getElementById("kwk-primary-rom");
  if (romEl && pr && window.__ktRomaji) romEl.textContent = "⌨ " + window.__ktRomaji(pr);

  var code = document.getElementById("typeans");
  var typedRaw = K.extractTypedFromCode(code);
  if (code) code.style.display = "none";

  var res = K.gradeReading(typedRaw, accR, accM, twins, window.__kwkLastRaw || "");
  window.__kwkLastRaw = "";

  var vBox = document.getElementById("kwk-verdict");
  var trapSlot = document.getElementById("kwk-trap-slot");
  var trappedK = null;
  var hitRdg = null;

  K.applyHeroResultState(document.querySelector(".kwk-hero-back"), res.status);

  if (vBox) {
    if (res.status === "good") {
      hitRdg = res.typed;
      vBox.innerHTML = "<div class=\"tmw-verdict good\"><span class=\"tmw-mark\">✓</span>Correct · " + K.esc(res.typed) + "</div>";
    } else if (res.status === "trap") {
      trappedK = res.twin.k;
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span>Wrong · <s>" + K.esc(res.typed) + "</s></div>";
      if (trapSlot) trapSlot.innerHTML = K.renderTrapBanner(kanji, kw, comps, res.twin, "reading", res.typed);
    } else if (res.status === "wrong_mode") {
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span>Wrong · typed meaning (" + K.esc(res.typed) + ")</div>";
    } else if (res.status === "none") {
      vBox.innerHTML = "<div class=\"tmw-verdict none\">No answer</div>";
    } else if (res.status === "bad") {
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span>Wrong · <s>" + K.esc(res.typed) + "</s></div>";
    }
  }

  K.renderReadingsRow(document.getElementById("kwk-rdg-row"), rdgs, hitRdg);

  // Show any additional accepted readings not already in display pills
  var dispSet = {};
  for (var i = 0; i < rdgs.length; i++) dispSet[K.toHira(rdgs[i].reading)] = true;
  var extra = [];
  for (var j = 0; j < accR.length; j++) {
    if (!dispSet[accR[j]]) {
      var isH = hitRdg && accR[j] === hitRdg;
      extra.push("<span class=\"tmw-alt" + (isH ? " tmw-hit" : "") + "\">" + K.esc(accR[j]) + "</span>");
    }
  }
  var extraBox = document.getElementById("kwk-extra-rdgs");
  if (extraBox && extra.length) {
    extraBox.innerHTML = "<span class=\"tmw-alts-label\">also accepted</span> " + extra.join("");
  }

  K.renderKanjiBackSections(kanji, kw, pr, comps, twins, words, trappedK);
})();
</script>
"""
)

# ---------------------------------------------------------------------------
# Card 3: Twin Picker (Optional Visual Discrimination Card, conditional on HasTwins)
# ---------------------------------------------------------------------------
TWIN_PICKER_FRONT = (
    """{{#EnableTwinPicker}}
<!-- kiku_typed_kanji: Card 3 - Twin Picker (Visual Discrimination) -->
<div class="kwk-wrap kwk-mode-twin" data-side="front">
  <div class="kwk-topbar">
    <span class="kwk-lvl" data-lvl="{{Level}}">LEVEL {{Level}}</span>
    <span class="kwk-badge kwk-badge-twin">TWIN PICKER</span>
    <button type="button" class="kwk-font-btn" id="kwk-font-btn" title="Toggle random Japanese fonts">Aa</button>
  </div>

  <div class="kwk-twin-prompt-card">
    <div class="kwk-twin-prompt-label">Select the kanji for</div>
    <div class="kwk-twin-prompt-kw">{{Keyword}}</div>
    <div class="kwk-twin-prompt-rdg">{{PrimaryReading}}</div>
  </div>

  <div class="kwk-picker-grid" id="kwk-picker-grid"></div>
  <div class="kwk-picker-fb" id="kwk-picker-fb"></div>
</div>

<script type="application/json" id="kwk-j-twins">{{ConfusablesJson}}</script>
<script type="application/json" id="kwk-j-comps">{{ComponentsJson}}</script>
<div style="display:none" id="kwk-d-kanji">{{Kanji}}</div>
<div style="display:none" id="kwk-d-kw">{{Keyword}}</div>
<div style="display:none" id="kwk-d-pr">{{PrimaryReading}}</div>

<script>
"""
    + SHARED_KANA_JS
    + "\n"
    + SHARED_FONT_JS
    + "\n"
    + SHARED_KWK_CORE_JS
    + r"""
(function () {
  var K = window.__kwk;
  K.decorateLevelBadges();
  var kanji = (document.getElementById("kwk-d-kanji").textContent || "").trim();
  var kw = (document.getElementById("kwk-d-kw").textContent || "").trim();
  var pr = (document.getElementById("kwk-d-pr").textContent || "").trim();
  var comps = K.readJson("kwk-j-comps", []);
  var twins = K.readJson("kwk-j-twins", []);
  var grid = document.getElementById("kwk-picker-grid");
  var fb = document.getElementById("kwk-picker-fb");
  if (!grid) return;

  var pool = [{ k: kanji, kw: kw, r: pr, isTarget: true, comps: comps }];
  for (var i = 0; i < Math.min(5, twins.length); i++) {
    pool.push({ k: twins[i].k, kw: twins[i].kw, r: twins[i].r, isTarget: false, twin: twins[i] });
  }
  var choices = K.shuffle(pool);

  grid.innerHTML = choices.map(function (c) {
    return "<button type=\"button\" class=\"kwk-picker-btn\" data-k=\"" + K.esc(c.k) + "\">" + K.esc(c.k) + "</button>";
  }).join("");

  if (window.__kwkFont) window.__kwkFont.bindToggleButton("kwk-font-btn", [".kwk-picker-btn"]);

  var btns = grid.querySelectorAll(".kwk-picker-btn");
  var solved = false;
  for (var b = 0; b < btns.length; b++) {
    btns[b].addEventListener("click", function (ev) {
      if (solved) return;
      var btn = ev.currentTarget;
      var pk = btn.getAttribute("data-k");
      if (pk === kanji) {
        solved = true;
        btn.classList.add("is-correct");
        var chips = K.renderCompChips(comps, "kwk-chip-base kwk-chip-sm");
        var cHtml = chips ? " = " + chips : "";
        fb.innerHTML = "<div class=\"tmw-verdict good\"><span class=\"tmw-mark\">✓</span>" + K.esc(kanji) + " (" + K.esc(kw) + ")</div>" +
          (cHtml ? "<div class=\"kwk-picker-comps\">" + cHtml + "</div>" : "");
      } else {
        btn.classList.add("is-wrong");
        var item = pool.filter(function (x) { return x.k === pk; })[0];
        var hint = item && item.twin && item.twin.note ? "<div class=\"kwk-picker-tip\">" + K.esc(item.twin.note) + "</div>" : "";
        fb.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span>That's " +
          K.esc(pk) + " (" + K.esc(item ? item.kw : "") + " · " + K.esc(item ? item.r : "") + ")</div>" + hint;
      }
    });
  }
})();
</script>
{{/EnableTwinPicker}}
"""
)

TWIN_PICKER_BACK = (
    """<!-- kiku_typed_kanji: Card 3 Back - Twin Picker -->
<div class="kwk-wrap kwk-mode-twin" data-side="back">
  <div class="kwk-topbar">
    <span class="kwk-lvl" data-lvl="{{Level}}">LEVEL {{Level}}</span>
    <span class="kwk-badge kwk-badge-twin">TWIN PICKER</span>
    <span class="kwk-meta-top">{{Meta}}</span>
    <span class="kwk-font-pill" id="kwk-font-pill" style="display:none"></span>
  </div>

  <div class="kwk-hero kwk-hero-back">
    <div class="kwk-kanji kwk-kanji-sm">{{Kanji}}</div>
    <div class="kwk-answer-col">
      <div class="kwk-primary-ans">{{Keyword}}</div>
      <div class="kwk-kw-sub">Reading: <strong>{{PrimaryReading}}</strong></div>
    </div>
  </div>

"""
    + _KANJI_PNOTE_SEC_HTML
    + "\n\n"
    + _KANJI_COMP_SEC_HTML
    + "\n\n"
    + _KANJI_TAIL_SECS_HTML
    + """
</div>

<script type="application/json" id="kwk-j-comps">{{ComponentsJson}}</script>
<script type="application/json" id="kwk-j-twins">{{ConfusablesJson}}</script>
<script type="application/json" id="kwk-j-words">{{AnchorWordsJson}}</script>
<div style="display:none" id="kwk-d-kanji">{{Kanji}}</div>
<div style="display:none" id="kwk-d-kw">{{Keyword}}</div>
<div style="display:none" id="kwk-d-pr">{{PrimaryReading}}</div>

<script>
"""
    + SHARED_KANA_JS
    + "\n"
    + SHARED_FONT_JS
    + "\n"
    + SHARED_KWK_CORE_JS
    + r"""
(function () {
  var K = window.__kwk;
  if (window.__kwkFont) window.__kwkFont.applyBack([".kwk-kanji"], document.getElementById("kwk-font-pill"));
  var kanji = (document.getElementById("kwk-d-kanji").textContent || "").trim();
  var kw = (document.getElementById("kwk-d-kw").textContent || "").trim();
  var pr = (document.getElementById("kwk-d-pr").textContent || "").trim();
  var comps = K.readJson("kwk-j-comps", []);
  var twins = K.readJson("kwk-j-twins", []);
  var words = K.readJson("kwk-j-words", []);

  K.renderKanjiBackSections(kanji, kw, pr, comps, twins, words, null);
})();
</script>
"""
)

KIKU_TYPED_KANJI_TEMPLATES = [
    {"name": "Kanji Meaning", "qfmt": MEANING_FRONT, "afmt": MEANING_BACK},
    {"name": "Kanji Reading", "qfmt": READING_FRONT, "afmt": READING_BACK},
    {"name": "Twin Picker", "qfmt": TWIN_PICKER_FRONT, "afmt": TWIN_PICKER_BACK},
]
