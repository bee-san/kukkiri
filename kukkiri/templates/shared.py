"""Shared CSS & JS primitives reused across Kukkiri card templates."""

from __future__ import annotations

# @font-face rules are registered lazily by SHARED_FONT_JS into document.head on first use
# so Anki 26.11+ reviewer.js Dp() never blocks Card 1 preloading 9.6 MB of fonts or 404ing .otf files.
SHARED_FONT_FACES_CSS = '@charset "UTF-8";\n'

# Shared low-level DOM / text / grading helpers used by both Kanji and Vocab cards.
SHARED_UTIL_JS = r"""/*__KWK_LIB_START:util__*/
(function () {
  if (window.__kwkUtil) return;

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function toHira(s) {
    var out = "";
    s = String(s || "");
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      out += (c >= 0x30a1 && c <= 0x30f6) ? String.fromCharCode(c - 0x60) : s.charAt(i);
    }
    return out;
  }

  function normEn(s) {
    return String(s || "")
      .toLowerCase()
      .replace(/['’`]/g, "")
      .replace(/[^a-z0-9\s-]/g, " ")
      .replace(/-/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .replace(/^(to|a|an|the)\s+/, "");
  }

  function normReading(s) {
    s = String(s || "").replace(/[\s　]+/g, "");
    if (window.__tmwKana) s = window.__tmwKana(s, true);
    return toHira(s);
  }

  function readJson(id, fallback) {
    var el = document.getElementById(id);
    if (!el) return fallback;
    try {
      var raw = (typeof el.value === "string") ? el.value : (el.textContent || "");
      var txt = raw.trim();
      return txt ? JSON.parse(txt) : fallback;
    } catch (e) {
      return fallback;
    }
  }

  // Extract raw user-typed string from Anki's #typeans element (Desktop + AnkiDroid)
  function extractTypedFromCode(code) {
    if (!code || code.tagName === "INPUT") return null;
    var typed = "";
    var arrow = code.querySelector("#typearrow");
    if (!arrow) {
      var good = code.querySelectorAll(".typeGood");
      for (var g = 0; g < good.length; g++) typed += good[g].textContent;
    } else {
      for (var n = code.firstChild; n && n !== arrow; n = n.nextSibling) {
        if (n.nodeType === 3) typed += n.nodeValue;
        else if (n.nodeType === 1 && n.tagName !== "BR" && !/typeMissed/.test(n.className)) {
          typed += n.textContent;
        }
      }
    }
    return typed.trim();
  }

  window.__kwkUtil = {
    esc: esc,
    toHira: toHira,
    normEn: normEn,
    normReading: normReading,
    readJson: readJson,
    extractTypedFromCode: extractTypedFromCode
  };
})();
/*__KWK_LIB_END:util__*/"""

# Shared anti-kanji-blindness Japanese font randomizer (opt-in toggle; uses Kukkiri Gate
# Desktop fonts when present, lazily injecting only the picked @font-face into <head>).
SHARED_FONT_JS = r"""/*__KWK_LIB_START:font__*/
(function () {
  if (window.__kwkFont) return;
  var KEY = "kukkiri_font_rand_v1";
  var FALLBACK_FONTS = [
    { id: "tsukumin", label: "Tsukushi Mincho", family: "KukkiriTsukuMin", url: "_kukkiri_font_tsukumin.woff2", format: "woff2", stack: '"KukkiriTsukuMin", "Hiragino Mincho ProN", "Yu Mincho", "Noto Serif CJK JP", "Noto Serif JP", serif' },
    { id: "matisse", label: "Matisse / BIZ Mincho", family: "KukkiriMatisse", url: "_kukkiri_font_matisse.woff2", format: "woff2", stack: '"KukkiriMatisse", "BIZ UDMincho", "Shippori Mincho", "Noto Serif JP", serif' },
    { id: "rodin", label: "Rodin / Gothic", family: "KukkiriRodin", url: "_kukkiri_font_rodin.woff2", format: "woff2", stack: '"KukkiriRodin", "Hiragino Kaku Gothic ProN", "Noto Sans CJK JP", "Noto Sans JP", "BIZ UDGothic", sans-serif' },
    { id: "tsukurd", label: "Tsukushi Round", family: "KukkiriTsukuRd", url: "_kukkiri_font_tsukurd.woff2", format: "woff2", stack: '"KukkiriTsukuRd", "Hiragino Maru Gothic ProN", "Meiryo", "Yu Gothic", sans-serif' },
    { id: "anito", label: "Anito / Kyokasho", family: "KukkiriAnito", url: "_kukkiri_font_anito.woff2", format: "woff2", stack: '"KukkiriAnito", "UD Digi Kyokasho N-R", "UD Digi Kyokasho NK-R", "Klee One", serif' },
    { id: "kyokasho", label: "UD Digi Kyokasho", stack: '"UD Digi Kyokasho N-R", "UD Digi Kyokasho NK-R", "Klee One", "Hiragino Maru Gothic ProN", serif' }
  ];

  function ensureFontFace(fontObj) {
    if (!fontObj || !fontObj.family || !fontObj.url || typeof document === "undefined") return;
    var loaded = window.__kwkFontLoaded || (window.__kwkFontLoaded = {});
    var key = fontObj.family + "|" + fontObj.url;
    if (loaded[key]) return;
    loaded[key] = true;
    var styleEl = document.getElementById("kwk-font-faces");
    if (!styleEl) {
      styleEl = document.createElement("style");
      styleEl.id = "kwk-font-faces";
      (document.head || document.documentElement).appendChild(styleEl);
    }
    var fmt = fontObj.format || "woff2";
    var src = 'url("' + fontObj.url + '") format("' + fmt + '")';
    if (fontObj.fallbackUrl) {
      src += ',url("' + fontObj.fallbackUrl + '") format("' + fmt + '")';
    }
    styleEl.appendChild(document.createTextNode(
      '@font-face{font-family:"' + fontObj.family + '";src:' + src + ';font-display:swap;}'
    ));
  }

  function isEnabled() {
    if (typeof window.__kwkFontEnabledCache === "boolean") {
      return window.__kwkFontEnabledCache;
    }
    try {
      var raw = window.localStorage && window.localStorage.getItem(KEY);
      if (raw === "1") { window.__kwkFontEnabledCache = true; return true; }
      if (raw === "0") { window.__kwkFontEnabledCache = false; return false; }
    } catch (e) {}
    if (typeof window.__kukkiriFontRandDefault === "boolean") {
      return window.__kukkiriFontRandDefault;
    }
    return false;
  }

  function setEnabled(on) {
    window.__kwkFontEnabledCache = !!on;
    try {
      if (window.localStorage) window.localStorage.setItem(KEY, on ? "1" : "0");
    } catch (e) {}
  }

  function getPool() {
    if (Array.isArray(window.__kukkiriAddonFonts) && window.__kukkiriAddonFonts.length) {
      return window.__kukkiriAddonFonts;
    }
    return FALLBACK_FONTS;
  }

  function pickFont() {
    var pool = getPool();
    var prevId = window.__kukkiriLastFontId || "";
    var idx = Math.floor(Math.random() * pool.length);
    if (pool.length > 1 && pool[idx].id === prevId) {
      idx = (idx + 1) % pool.length;
    }
    var picked = pool[idx];
    window.__kukkiriLastFontId = picked.id;
    window.__kukkiriCardFont = picked;
    return picked;
  }

  function applyTo(selectors, fontObj) {
    if (typeof document === "undefined") return;
    if (fontObj) ensureFontFace(fontObj);
    for (var i = 0; i < selectors.length; i++) {
      var els = document.querySelectorAll(selectors[i]);
      for (var j = 0; j < els.length; j++) {
        els[j].style.fontFamily = fontObj ? fontObj.stack : "";
      }
    }
  }

  function applyFront(selectors) {
    if (!isEnabled()) {
      window.__kukkiriCardFont = null;
      applyTo(selectors, null);
      return null;
    }
    var picked = pickFont();
    applyTo(selectors, picked);
    return picked;
  }

  function applyBack(selectors, badgeEl) {
    if (!isEnabled()) {
      applyTo(selectors, null);
      if (badgeEl) { badgeEl.textContent = ""; badgeEl.style.display = "none"; }
      return null;
    }
    var picked = window.__kukkiriCardFont || pickFont();
    applyTo(selectors, picked);
    if (badgeEl) {
      badgeEl.textContent = picked.label ? ("Font: " + picked.label) : "";
      badgeEl.style.display = picked.label ? "inline-flex" : "none";
    }
    return picked;
  }

  function bindToggleButton(btnId, selectors) {
    applyFront(selectors);
    if (typeof document === "undefined") return;
    var fBtn = document.getElementById(btnId);
    if (!fBtn) return;
    function sync() {
      var on = isEnabled();
      fBtn.classList.toggle("is-on", on);
      fBtn.title = on ? "Font shuffle: ON (click to disable)" : "Font shuffle: OFF (click to enable)";
    }
    sync();
    fBtn.addEventListener("mousedown", function (ev) {
      ev.preventDefault();
    });
    fBtn.addEventListener("click", function () {
      setEnabled(!isEnabled());
      applyFront(selectors);
      sync();
      var inp = document.getElementById("typeans");
      if (inp && inp.tagName === "INPUT") {
        try { inp.focus(); } catch (e) {}
      } else {
        try { fBtn.blur(); } catch (e) {}
      }
    });
  }

  window.__kwkFont = {
    isEnabled: isEnabled,
    setEnabled: setEnabled,
    getPool: getPool,
    pickFont: pickFont,
    ensureFontFace: ensureFontFace,
    applyFront: applyFront,
    applyBack: applyBack,
    bindToggleButton: bindToggleButton
  };
})();
/*__KWK_LIB_END:font__*/"""

# Shared #typeans input binder (English meaning mode + reliable keydown Enter submit)
SHARED_TYPEANS_JS = r"""/*__KWK_LIB_START:typeans__*/
(function () {
  if (window.__kwkBindTypeInput) return;

  if (!window.__kwkTypeKeyGuard && typeof document !== "undefined") {
    window.__kwkTypeKeyGuard = true;
    document.addEventListener("keydown", function (ev) {
      if (ev.ctrlKey || ev.altKey || ev.metaKey || ev.isComposing) return;
      if (!ev.key || ev.key.length !== 1) return;
      var inp = document.getElementById("typeans");
      if (!inp || inp.tagName !== "INPUT" || inp.disabled || inp.readOnly) return;
      var q = document.getElementById("qa");
      if (q && q.hasAttribute("inert")) return;
      var act = document.activeElement;
      if (act === inp) return;
      if (act && (act.tagName === "INPUT" || act.tagName === "TEXTAREA" || act.isContentEditable)) return;
      try { inp.focus(); } catch (e) {}
      if (inp.__tmw && /^[a-zA-Z\s'-]$/.test(ev.key)) {
        window.__kwkLastRaw = (window.__kwkLastRaw || "") + ev.key;
      }
    }, true);
  }

  window.__kwkBindTypeInput = function (opts) {
    if (typeof document === "undefined") return null;
    var input = document.getElementById("typeans");
    if (!input || input.tagName !== "INPUT") return null;
    var isKana = Boolean(opts && opts.kana);
    var placeholder = (opts && opts.placeholder) || (isKana ? "romaji or かな" : "type English meaning...");
    input.__tmw = isKana;
    if (input.__kwkBound) return input;
    input.__kwkBound = true;
    input.setAttribute("placeholder", placeholder);
    input.setAttribute("autocomplete", "off");
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("spellcheck", "false");

    var composing = false;
    input.addEventListener("compositionstart", function () { composing = true; });
    input.addEventListener("compositionend", function () { composing = false; });

    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") {
        if (composing || ev.isComposing || ev.keyCode === 229 || ev.repeat) return;
        if (ev.ctrlKey || ev.altKey || ev.metaKey || ev.shiftKey) return;
        if (input.__tmw && window.__tmwKana) {
          input.value = window.__tmwKana(input.value, true);
        }
        // Enter marks the answer here and the card is turned as any other is: Anki can ignore a card that asks to
        // be turned. The box is locked, so the back marks the same answer
        ev.preventDefault();
        ev.stopPropagation();
        input.readOnly = true;
        input.blur();
        if (window.__kwkFrontVerdict) window.__kwkFrontVerdict(input.value);
        return;
      }
      ev.stopPropagation();
      if (input.__tmw && !composing && !ev.ctrlKey && !ev.altKey && !ev.metaKey) {
        if (ev.key === "Backspace") {
          window.__kwkLastRaw = (window.__kwkLastRaw || "").slice(0, -1);
        } else if (ev.key && ev.key.length === 1 && /^[a-zA-Z\s'-]$/.test(ev.key)) {
          window.__kwkLastRaw = (window.__kwkLastRaw || "") + ev.key;
        }
      }
    });

    ["keyup", "keypress"].forEach(function (evName) {
      input.addEventListener(evName, function (e) {
        if (e.key !== "Enter") e.stopPropagation();
      });
    });

    if (isKana) {
      window.__kwkLastRaw = "";
      input.addEventListener("input", function () {
        if (composing || !window.__tmwKana) return;
        if (!input.value) window.__kwkLastRaw = "";
        var val = input.value;
        var pos = input.selectionStart;
        if (pos == null) { input.value = window.__tmwKana(val, false); return; }
        var before = window.__tmwKana(val.slice(0, pos), false);
        var after = window.__tmwKana(val.slice(pos), false);
        var next = before + after;
        if (next !== val) {
          input.value = next;
          try { input.setSelectionRange(before.length, before.length); } catch (e) {}
        }
      });
    }

    function focusInput() {
      if (!input.isConnected) return;
      var qa = document.getElementById("qa");
      if (qa && qa.hasAttribute("inert")) return;
      try { input.focus(); } catch (e) {}
    }
    if (Array.isArray(window.onShownHook)) {
      window.onShownHook.push(focusInput);
    } else {
      focusInput();
    }
    return input;
  };
})();
/*__KWK_LIB_END:typeans__*/"""

# Shared romaji <-> kana engine + live #typeans kana input binder
SHARED_KANA_JS = (
    SHARED_TYPEANS_JS
    + "\n"
    + r"""/*__KWK_LIB_START:kana__*/
(function () {
  if (!window.__tmwKana) {
    var T = {};
    var V = { a: 0, i: 1, u: 2, e: 3, o: 4 };
    var rows = {
      "": "あいうえお", k: "かきくけこ", s: "さしすせそ", t: "たちつてと", n: "なにぬねの",
      h: "はひふへほ", m: "まみむめも", y: "や\u0000ゆ\u0000よ", r: "らりるれろ", w: "わ\u0000\u0000\u0000を",
      g: "がぎぐげご", z: "ざじずぜぞ", d: "だぢづでど", b: "ばびぶべぼ", p: "ぱぴぷぺぽ"
    };
    for (var rc in rows) for (var rv in V) {
      var k = rows[rc].charAt(V[rv]);
      if (k !== "\u0000") T[rc + rv] = k;
    }
    var extra = {
      shi: "し", chi: "ち", tsu: "つ", fu: "ふ", ji: "じ", wo: "を", dzu: "づ",
      fa: "ふぁ", fi: "ふぃ", fe: "ふぇ", fo: "ふぉ", she: "しぇ", che: "ちぇ", je: "じぇ",
      thi: "てぃ", thu: "てゅ", dhi: "でぃ", dhu: "でゅ", twu: "とぅ", dwu: "どぅ",
      tsa: "つぁ", tsi: "つぃ", tse: "つぇ", tso: "つぉ",
      wha: "うぁ", whi: "うぃ", whe: "うぇ", who: "うぉ",
      ye: "いぇ", wi: "うぃ", we: "うぇ", va: "ゔぁ", vi: "ゔぃ", vu: "ゔ", ve: "ゔぇ", vo: "ゔぉ",
      xa: "ぁ", xi: "ぃ", xu: "ぅ", xe: "ぇ", xo: "ぉ", la: "ぁ", li: "ぃ", lu: "ぅ", le: "ぇ", lo: "ぉ",
      xya: "ゃ", xyu: "ゅ", xyo: "ょ", lya: "ゃ", lyu: "ゅ", lyo: "ょ",
      xtu: "っ", xtsu: "っ", ltu: "っ", ltsu: "っ", xwa: "ゎ", lwa: "ゎ", "-": "ー"
    };
    for (var e in extra) T[e] = extra[e];
    var yoon = {
      ky: "き", gy: "ぎ", sh: "し", sy: "し", ch: "ち", cy: "ち", ty: "ち", ny: "に", hy: "ひ",
      my: "み", ry: "り", by: "び", py: "ぴ", j: "じ", jy: "じ", zy: "じ", dy: "ぢ"
    };
    var small = { a: "ゃ", u: "ゅ", o: "ょ" };
    for (var y in yoon) for (var s in small) T[y + s] = yoon[y] + small[s];

    var prefixes = {};
    for (var key in T) for (var l = 1; l < key.length; l++) prefixes[key.slice(0, l)] = true;
    var isVowel = function (c) { return "aiueo".indexOf(c) >= 0; };
    var isLetter = function (c) { return c >= "a" && c <= "z"; };

    window.__tmwKana = function (str, final) {
      var s = (str || "").toLowerCase(), out = "", i = 0;
      while (i < s.length) {
        var c = s.charAt(i), c2 = s.charAt(i + 1);
        var code = c.charCodeAt(0);
        if (code >= 0x30a1 && code <= 0x30f6) { out += String.fromCharCode(code - 0x60); i++; continue; }
        if (c === "n") {
          if (c2 === "") { if (final) out += "ん"; else out += "n"; i++; continue; }
          if (c2 === "'") { out += "ん"; i += 2; continue; }
          if (c2 === "n") {
            var c3 = s.charAt(i + 2);
            if (c3 === "" && !final) { out += "nn"; break; }
            if (c3 !== "" && (isVowel(c3) || c3 === "y")) { out += "ん"; i++; }
            else { out += "ん"; i += 2; }
            continue;
          }
          if (!isVowel(c2) && c2 !== "y") { out += "ん"; i++; continue; }
        }
        if (isLetter(c) && !isVowel(c) && c !== "n" && (c2 === c || (c === "t" && c2 === "c" && s.charAt(i + 2) === "h"))) {
          out += "っ"; i++; continue;
        }
        var matched = false;
        for (var len = 4; len >= 1; len--) {
          var chunk = s.substr(i, len);
          if (chunk.length === len && T[chunk]) { out += T[chunk]; i += len; matched = true; break; }
        }
        if (matched) continue;
        var rest = s.slice(i);
        if (!final && prefixes[rest]) { out += rest; break; }
        out += c; i++;
      }
      return out;
    };
  }

  if (!window.__ktRomaji) {
    var R1 = {}, R2 = {};
    var rRows = {
      "": "あいうえお", k: "かきくけこ", s: "さしすせそ", t: "たちつてと", n: "なにぬねの",
      h: "はひふへほ", m: "まみむめも", r: "らりるれろ",
      g: "がぎぐげご", z: "ざじずぜぞ", d: "だぢづでど", b: "ばびぶべぼ", p: "ぱぴぷぺぽ"
    };
    var vs = "aiueo";
    for (var rc in rRows) for (var j = 0; j < 5; j++) R1[rRows[rc].charAt(j)] = rc + vs.charAt(j);
    var one = {
      "や": "ya", "ゆ": "yu", "よ": "yo", "わ": "wa", "を": "wo", "ゔ": "vu", "ー": "-",
      "し": "shi", "ち": "chi", "つ": "tsu", "ふ": "fu", "じ": "ji", "ぢ": "di", "づ": "du",
      "ぁ": "xa", "ぃ": "xi", "ぅ": "xu", "ぇ": "xe", "ぉ": "xo", "ゃ": "xya", "ゅ": "xyu", "ょ": "xyo", "ゎ": "xwa"
    };
    for (var o in one) R1[o] = one[o];
    var yoon2 = { "き": "ky", "ぎ": "gy", "し": "sh", "ち": "ch", "じ": "j", "ぢ": "dy", "に": "ny",
      "ひ": "hy", "び": "by", "ぴ": "py", "み": "my", "り": "ry" };
    var sm2 = { "ゃ": "a", "ゅ": "u", "ょ": "o" };
    for (var y2 in yoon2) for (var q in sm2) R2[y2 + q] = yoon2[y2] + sm2[q];
    var two = { "ふぁ": "fa", "ふぃ": "fi", "ふぇ": "fe", "ふぉ": "fo", "しぇ": "she", "ちぇ": "che", "じぇ": "je",
      "いぇ": "ye", "うぃ": "wi", "うぇ": "we", "ゔぁ": "va", "ゔぃ": "vi", "ゔぇ": "ve", "ゔぉ": "vo" };
    for (var t in two) R2[t] = two[t];
    window.__ktRomaji = function (kana) {
      var s = "";
      for (var i = 0; i < (kana || "").length; i++) {
        var c = kana.charCodeAt(i);
        s += (c >= 0x30a1 && c <= 0x30f6) ? String.fromCharCode(c - 0x60) : kana.charAt(i);
      }
      var parts = [];
      for (var p = 0; p < s.length;) {
        var d = s.substr(p, 2);
        if (R2[d]) { parts.push(R2[d]); p += 2; }
        else { parts.push(R1[s.charAt(p)] || s.charAt(p)); p++; }
      }
      var out = "";
      for (var k = 0; k < parts.length; k++) {
        var cur = parts[k], nx = parts[k + 1] || "";
        if (cur === "っ") {
          if (/^ch/.test(nx)) out += "t";
          else if (/^[b-df-hj-np-tv-z]/.test(nx)) out += nx.charAt(0);
          else out += "xtu";
        } else if (cur === "ん") {
          out += /^[aiueoy]/.test(nx) ? "n'" : "n";
        } else out += cur;
      }
      return out;
    };
  }

  if (!window.__kwkBindKanaInput) {
    window.__kwkBindKanaInput = function (boundFlag) {
      if (typeof document === "undefined") return;
      var convert = window.__tmwKana;
      var finalize = function () {
        var el = document.getElementById("typeans");
        if (el && el.tagName === "INPUT" && el.__tmw) el.value = convert(el.value, true);
      };
      if (!window[boundFlag]) {
        window[boundFlag] = true;
        document.addEventListener("keydown", function (ev) {
          if (ev.key === "Enter" && ev.target && ev.target.id === "typeans" && !ev.isComposing) finalize();
        }, true);
        if (typeof window.getTypedAnswer === "function" && !window.getTypedAnswer.__tmw) {
          var orig = window.getTypedAnswer;
          window.getTypedAnswer = function () { finalize(); return orig.apply(this, arguments); };
          window.getTypedAnswer.__tmw = true;
        }
      }
      if (window.__kwkBindTypeInput) {
        window.__kwkBindTypeInput({ kana: true, placeholder: "romaji or かな" });
      }
    };
  }
})();
/*__KWK_LIB_END:kana__*/"""
)

# Shared level badge decorator (L01 .. L60 ★)
SHARED_LVL_DECORATE_JS = r"""/*__KWK_LIB_START:lvl__*/
(function () {
  if (!window.__kwkDecorateLevels) {
    window.__kwkDecorateLevels = function () {
      if (typeof document === "undefined") return;
      var els = document.querySelectorAll(".kwk-lvl[data-lvl]");
      for (var i = 0; i < els.length; i++) {
        var el = els[i];
        var n = parseInt((el.getAttribute("data-lvl") || "").trim(), 10) || 1;
        var pad = (n < 10 ? "0" : "") + n;
        var tier = n <= 10 ? 1
          : n <= 20 ? 2
          : n <= 30 ? 3
          : n <= 40 ? 4
          : n <= 50 ? 5
          : 6;
        el.classList.add("kwk-lvl-t" + tier);
        if (n >= 60) {
          el.classList.add("kwk-lvl-max");
          el.textContent = "L" + pad + " ★";
        } else {
          el.textContent = "L" + pad;
        }
      }
    };
  }
})();
/*__KWK_LIB_END:lvl__*/"""
