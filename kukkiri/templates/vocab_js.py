"""Core client-side JS for `kukkiri_vocab` cards (pitch accent, grading, grammar spans, prefs)."""

from __future__ import annotations

from kukkiri.templates.shared import SHARED_UTIL_JS

SHARED_VOCAB_JS = (
    SHARED_UTIL_JS
    + "\n"
    + r"""/*__KWK_LIB_START:vocab_core__*/
(function () {
  if (window.__kwkVocab) return;
  var U = window.__kwkUtil;
  var esc = U.esc;
  var toHira = U.toHira;
  var normReading = U.normReading;
  var normEn = U.normEn;
  var readJson = U.readJson;
  var extractTypedFromCode = U.extractTypedFromCode;

  function splitMoras(kana) {
    var s = toHira(kana || "");
    var m = s.match(/.[ゃゅょぁぃぅぇぉゎ]?/g);
    return m && m.length ? m : (s ? [s] : []);
  }

  function parsePitchPos(raw) {
    var m = String(raw || "").match(/\d+/);
    return m ? parseInt(m[0], 10) : null;
  }

  function pitchCategory(moraCount, pos) {
    if (pos == null || moraCount <= 0) return "";
    if (pos === 0) return "heiban";
    if (pos === 1) return "atamadaka";
    if (pos >= moraCount) return "odaka";
    return "nakadaka";
  }

  function renderPitchGraph(kana, pos, colorize) {
    var moras = splitMoras(kana);
    if (!moras.length || pos == null) return "";
    var cat = pitchCategory(moras.length, pos);
    var parts = [];
    for (var i = 0; i < moras.length; i++) {
      var n = i + 1;
      var cls = "kv-mora";
      if (pos === 0) {
        if (n >= 2) cls += " is-high";
      } else if (pos === 1) {
        if (n === 1) cls += " is-drop";
      } else {
        if (n >= 2 && n < pos) cls += " is-high";
        if (n === pos) cls += " is-drop";
      }
      parts.push('<span class="' + cls + '">' + esc(moras[i]) + "</span>");
    }
    var catCls = colorize && cat ? " kv-pitch-" + cat : "";
    return (
      '<span class="kv-pitch-graph' + catCls + '" title="' + esc(cat + " (" + pos + ")") + '">' +
      parts.join("") +
      '<span class="kv-pitch-num">[' + pos + "]</span></span>"
    );
  }

  function gradeVocab(typedRaw, acceptedReadings, mainDef, confusables, lastRawAscii) {
    if (typedRaw === null) return { status: "preview" };
    var cleaned = String(typedRaw || "").trim();
    if (!cleaned) return { status: "none", typed: "" };
    var kana = normReading(cleaned);
    if (!kana) return { status: "none", typed: "" };

    var acc = [];
    for (var i = 0; i < (acceptedReadings || []).length; i++) {
      var r = normReading(acceptedReadings[i]);
      if (r && acc.indexOf(r) < 0) acc.push(r);
    }

    var hit = acc.indexOf(kana);
    if (hit >= 0) {
      return { status: "good", typed: kana, hitIdx: hit };
    }

    // 1. Confused-kanji Lookalike Trap check
    var confs = confusables || [];
    for (var c = 0; c < confs.length; c++) {
      var cf = confs[c];
      var rs = [cf.reading].concat(cf.readings || []);
      for (var j = 0; j < rs.length; j++) {
        if (rs[j] && normReading(rs[j]) === kana) {
          return { status: "trap", typed: kana, conf: cf };
        }
      }
    }

    // 2. Wrong-mode check (typed English meaning instead of Japanese reading)
    var enSrc = lastRawAscii || cleaned;
    var en = normEn(enSrc);
    if (en.length >= 3 && mainDef) {
      var defParts = String(mainDef).split(/[,;/()]+/);
      for (var d = 0; d < defParts.length; d++) {
        var nd = normEn(defParts[d]);
        if (nd.length >= 3 && (nd === en || nd.indexOf(en) >= 0 || en.indexOf(nd) >= 0)) {
          return { status: "wrong_mode", typed: String(enSrc).trim() };
        }
      }
    }

    return { status: "bad", typed: kana };
  }

  function applyGrammarSpans(el, points) {
    if (!el || !points || !points.length) return;
    var sorted = points.slice().sort(function (a, b) { return a.start - b.start; });
    var nodes = [];
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        if (!node.nodeValue) return NodeFilter.FILTER_REJECT;
        var p = node.parentNode;
        while (p && p !== el) {
          if (p.tagName === "RT" || p.tagName === "RP") return NodeFilter.FILTER_REJECT;
          p = p.parentNode;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var off = 0;
    var cur;
    while ((cur = walker.nextNode())) {
      nodes.push({ node: cur, start: off, end: off + cur.nodeValue.length });
      off += cur.nodeValue.length;
    }
    // Replace each text node AT MOST ONCE even when multiple grammar points fall inside the same text node!
    for (var ni = nodes.length - 1; ni >= 0; ni--) {
      var tn = nodes[ni];
      if (!tn.node.parentNode) continue;
      var hits = [];
      for (var pi = 0; pi < sorted.length; pi++) {
        var pt = sorted[pi];
        var s = Math.max(pt.start, tn.start);
        var e = Math.min(pt.end, tn.end);
        if (s < e) {
          hits.push({ ls: s - tn.start, le: e - tn.start, idx: pi });
        }
      }
      if (!hits.length) continue;
      hits.sort(function (a, b) { return a.ls - b.ls; });
      var txt = tn.node.nodeValue;
      var frag = document.createDocumentFragment();
      var cursor = 0;
      for (var hi = 0; hi < hits.length; hi++) {
        var h = hits[hi];
        var ls = Math.max(cursor, h.ls);
        if (ls >= h.le) continue;
        if (ls > cursor) frag.appendChild(document.createTextNode(txt.slice(cursor, ls)));
        var sp = document.createElement("span");
        sp.className = "kv-gspan";
        sp.setAttribute("data-gidx", String(h.idx));
        sp.textContent = txt.slice(ls, h.le);
        frag.appendChild(sp);
        cursor = h.le;
      }
      if (cursor < txt.length) frag.appendChild(document.createTextNode(txt.slice(cursor)));
      tn.node.parentNode.replaceChild(frag, tn.node);
    }
  }

  function groupRubyWords(rootEl) {
    if (!rootEl) return;
    function rubyBaseLen(rubyEl) {
      var len = 0;
      for (var c = rubyEl.firstChild; c; c = c.nextSibling) {
        if (c.nodeType === 3) {
          len += c.nodeValue.trim().length;
        } else if (c.nodeType === 1 && c.tagName !== "RT" && c.tagName !== "RP") {
          len += (c.textContent || "").trim().length;
        }
      }
      return len;
    }
    function processContainer(parent) {
      var children = [];
      for (var n = parent.firstChild; n; n = n.nextSibling) children.push(n);
      var i = 0;
      while (i < children.length) {
        var node = children[i];
        if (node.nodeType === 1 && node.tagName === "RUBY") {
          var run = [node];
          var j = i + 1;
          // Only merge contiguous SINGLE-kanji <ruby> nodes (per-kanji compound furigana like 一生懸命).
          // A multi-character <ruby> (e.g. 一体[いったい] or 全然[ぜんぜん]) is already a complete word — never fuse it with neighbors!
          if (rubyBaseLen(node) === 1) {
            while (
              j < children.length &&
              children[j].nodeType === 1 &&
              children[j].tagName === "RUBY" &&
              rubyBaseLen(children[j]) === 1
            ) {
              run.push(children[j]);
              j++;
            }
          }
          var wrap = document.createElement("span");
          wrap.className = run.length > 1 ? "kv-rword is-multi" : "kv-rword";
          parent.insertBefore(wrap, run[0]);
          var combinedRt = "";
          for (var r = 0; r < run.length; r++) {
            var rt = run[r].querySelector("rt");
            if (rt) combinedRt += rt.textContent || "";
            wrap.appendChild(run[r]);
          }
          if (run.length > 1 && combinedRt) {
            var rtSpan = document.createElement("span");
            rtSpan.className = "kv-rword-rt";
            rtSpan.setAttribute("aria-hidden", "true");
            rtSpan.textContent = combinedRt;
            wrap.appendChild(rtSpan);
          }
          i = j;
        } else {
          if (node.nodeType === 1 && node.tagName !== "RUBY" && !(node.classList && node.classList.contains("kv-rword"))) {
            processContainer(node);
          }
          i++;
        }
      }
    }
    processContainer(rootEl);
  }

  function wrapKanjiForHover(rootEl, kanjiMap) {
    if (!rootEl || !kanjiMap) return;
    var KANJI_RE = /[\u4e00-\u9fff\u3400-\u4dbf]/;
    var nodes = [];
    var walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        if (!node.nodeValue || !KANJI_RE.test(node.nodeValue)) return NodeFilter.FILTER_REJECT;
        var p = node.parentNode;
        while (p && p !== rootEl) {
          if (
            p.tagName === "RT" ||
            p.tagName === "RP" ||
            (p.classList && (p.classList.contains("kv-khover") || p.classList.contains("kv-rword-rt")))
          ) {
            return NodeFilter.FILTER_REJECT;
          }
          p = p.parentNode;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var cur;
    while ((cur = walker.nextNode())) nodes.push(cur);
    for (var i = 0; i < nodes.length; i++) {
      var tn = nodes[i];
      var txt = tn.nodeValue;
      var frag = document.createDocumentFragment();
      for (var j = 0; j < txt.length; j++) {
        var ch = txt.charAt(j);
        if (kanjiMap[ch]) {
          var sp = document.createElement("span");
          sp.className = "kv-khover";
          sp.setAttribute("data-kanji", ch);
          sp.textContent = ch;
          frag.appendChild(sp);
        } else {
          frag.appendChild(document.createTextNode(ch));
        }
      }
      tn.parentNode.replaceChild(frag, tn);
    }
  }

  var PREFS_KEY = "kukkiri_vocab_prefs_v1";
  function loadPrefs() {
    if (window.__kwkVocabPrefsCache) {
      var c = window.__kwkVocabPrefsCache;
      return {
        furiMode: c.furiMode,
        showGram: c.showGram,
        pitchColor: c.pitchColor,
        showTrans: c.showTrans,
        frontSent: c.frontSent,
        dictTab: c.dictTab,
        dictLang: c.dictLang,
        dictOpen: c.dictOpen
      };
    }
    var def = {
      furiMode: "hover",
      showGram: true,
      pitchColor: true,
      showTrans: false,
      frontSent: true,
      dictTab: "sankoku",
      dictLang: "both",
      dictOpen: true
    };
    try {
      var raw = window.localStorage && window.localStorage.getItem(PREFS_KEY);
      if (raw) {
        var obj = JSON.parse(raw);
        if (obj && typeof obj === "object") {
          if (obj.furiMode === "hover" || obj.furiMode === "always") def.furiMode = obj.furiMode;
          if (typeof obj.showGram === "boolean") def.showGram = obj.showGram;
          if (typeof obj.pitchColor === "boolean") def.pitchColor = obj.pitchColor;
          if (typeof obj.showTrans === "boolean") def.showTrans = obj.showTrans;
          if (typeof obj.frontSent === "boolean") def.frontSent = obj.frontSent;
          if (obj.dictTab === "sankoku" || obj.dictTab === "daijirin" || obj.dictTab === "jmdict") def.dictTab = obj.dictTab;
          if (obj.dictLang === "both" || obj.dictLang === "en" || obj.dictLang === "jp") def.dictLang = obj.dictLang;
          if (typeof obj.dictOpen === "boolean") def.dictOpen = obj.dictOpen;
        }
      }
    } catch (e) {}
    window.__kwkVocabPrefsCache = def;
    return def;
  }

  function savePrefs(p) {
    window.__kwkVocabPrefsCache = p;
    try {
      if (window.localStorage) window.localStorage.setItem(PREFS_KEY, JSON.stringify(p));
    } catch (e) {}
  }

  window.__kwkVocab = {
    esc: esc,
    toHira: toHira,
    normReading: normReading,
    readJson: readJson,
    extractTypedFromCode: extractTypedFromCode,
    splitMoras: splitMoras,
    parsePitchPos: parsePitchPos,
    pitchCategory: pitchCategory,
    renderPitchGraph: renderPitchGraph,
    gradeVocab: gradeVocab,
    applyGrammarSpans: applyGrammarSpans,
    groupRubyWords: groupRubyWords,
    wrapKanjiForHover: wrapKanjiForHover,
    loadPrefs: loadPrefs,
    savePrefs: savePrefs
  };
})();
/*__KWK_LIB_END:vocab_core__*/"""
)
