/* Shikkuri card script. Runs on Anki desktop, AnkiDroid, AnkiMobile and AnkiWeb.
   Anki may keep one webview between cards, so this uses `var` and re-runs safely. */
var SK = (function () {
  var SK = {};

  // The study day, rolling over at 4am like Anki's default.
  SK.day = function (now) {
    var d = now === undefined ? new Date() : new Date(now);
    var t = d.getTime() - d.getTimezoneOffset() * 60000 - 4 * 3600000;
    return Math.floor(t / 86400000);
  };

  SK.hash = function (s) {
    var h = 2166136261 >>> 0;
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  };

  SK.rng = function (seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };

  SK.shuffle = function (arr, seed) {
    var a = arr.slice();
    var r = SK.rng(SK.hash(String(seed)));
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(r() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  };

  SK.range = function (n) { var a = []; for (var i = 0; i < n; i++) a.push(i); return a; };

  // Which sentence a card shows on a given day. Front and back agree because both compute it.
  // Within each run of n days every sentence comes up once, in a fresh order each run.
  SK.pick = function (key, n, day) {
    if (n <= 0) return -1;
    var cycle = Math.floor(day / n);
    var perm = SK.shuffle(SK.range(n), key + ":" + cycle);
    return perm[((day % n) + n) % n];
  };

  // Shown in place of the meaning when the word is the grammar the card is asking about.
  SK.HIDDEN = "This card's grammar: meaning on the back.";

  SK.esc = function (s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  };

  // Segments are [text, reading] pairs. hl = [start, end) in the plain text, or null.
  // words: [[start, end, headword, reading, gloss]] in the whole sentence; off: where segs start
  // in it; hide: indexes of words whose meaning would give the answer away (the card's own grammar):
  // they stay tappable, but show only the word and its reading.
  SK.segs = function (segs, hl, words, off, hide) {
    off = off || 0;
    var units = [], pos = 0, h0 = hl ? hl[0] : -1, h1 = hl ? hl[1] : -1, cuts = {};
    var ws = [], len = 0;
    for (var j = 0; j < segs.length; j++) len += segs[j][0].length;
    (words || []).forEach(function (w, wi) {
      if (w[0] < off || w[1] > off + len) return;
      if (hide && hide.indexOf(wi) >= 0) w = [w[0], w[1], w[2], w[3], SK.HIDDEN];
      ws.push(w);
      cuts[w[0] - off] = 1;
      cuts[w[1] - off] = 1;
    });
    cuts[h0] = 1;
    cuts[h1] = 1;
    for (var i = 0; i < segs.length; i++) {
      var text = segs[i][0], rd = segs[i][1], s = pos, e = pos + text.length;
      pos = e;
      if (rd) {
        units.push({ s: s, m: h0 < e && s < h1, h: "<ruby>" + SK.esc(text) + "<rt>" + SK.esc(rd) + "</rt></ruby>" });
        continue;
      }
      var a = s;
      for (var c = s + 1; c <= e; c++) {
        if (c === e || cuts[c]) {
          units.push({ s: a, m: h0 <= a && a < h1, h: SK.esc(text.slice(a - s, c - s)) });
          a = c;
        }
      }
    }
    var out = "", open = -1;
    for (var u = 0; u < units.length; u++) {
      var at = units[u].s + off, wi = -1;
      for (var k = 0; k < ws.length; k++) if (ws[k][0] <= at && at < ws[k][1]) { wi = k; break; }
      if (wi !== open) {
        if (open >= 0) out += "</span>";
        if (wi >= 0) out += '<span class="sk-w" data-w="' + SK.esc(JSON.stringify(ws[wi].slice(2, 5))) + '">';
        open = wi;
      }
      out += units[u].m ? "<mark>" + units[u].h + "</mark>" : units[u].h;
    }
    if (open >= 0) out += "</span>";
    return out;
  };

  // Where the text after the gap starts in a Tell-apart item's right sentence.
  function okEnd(item) {
    for (var k = 0; k < item.o.length; k++) if (item.o[k].k) return item.o[k].h[1];
    return 0;
  }

  // Tap a word: its dictionary entry. Tap anywhere else: gone.
  SK.lookup = function (ev) {
    var old = document.getElementById("sk-pop");
    var t = ev.target && ev.target.closest ? ev.target.closest(".sk-w") : null;
    if (old) old.parentNode.removeChild(old);
    if (!t) return;
    ev.stopPropagation();
    if (old && old.getAttribute("data-for") === t.getAttribute("data-w")) return;
    var w;
    try { w = JSON.parse(t.getAttribute("data-w")); } catch (e) { return; }
    var pop = document.createElement("div");
    pop.id = "sk-pop";
    pop.className = "sk-pop";
    pop.setAttribute("data-for", t.getAttribute("data-w"));
    pop.innerHTML = '<span class="hw">' + SK.esc(w[0]) + "</span>" +
      (w[1] && w[1] !== w[0] ? '<span class="rd">' + SK.esc(w[1]) + "</span>" : "") +
      '<div class="gl">' + SK.esc(w[2]) + "</div>";
    var root = document.getElementById("sk") || document.body;
    root.appendChild(pop);
    var r = t.getBoundingClientRect(), b = root.getBoundingClientRect();
    var left = Math.max(0, Math.min(r.left - b.left, b.width - pop.offsetWidth));
    pop.style.left = left + "px";
    pop.style.top = (r.bottom - b.top + 6) + "px";
  };
  if (typeof window !== "undefined" && typeof document !== "undefined" && !window.__skLookup) {
    window.__skLookup = true;
    document.addEventListener("click", SK.lookup, true);
  }

  SK.plain = function (segs) { var s = ""; for (var i = 0; i < segs.length; i++) s += segs[i][0]; return s; };

  SK.json = function (id) {
    var el = document.getElementById(id);
    if (!el) return null;
    var txt = el.textContent || "";
    if (!txt.trim()) return null;
    try { return JSON.parse(txt); } catch (e) { return null; }
  };

  // Passing the answer from front to back. sessionStorage works on desktop and AnkiDroid;
  // the window fallback covers a webview that keeps running between the two sides.
  SK.store = {
    get: function (k) {
      try { var v = window.sessionStorage.getItem(k); if (v !== null) return JSON.parse(v); } catch (e) {}
      return (window.__skStore || {})[k] || null;
    },
    set: function (k, v) {
      try { window.sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {}
      window.__skStore = window.__skStore || {};
      window.__skStore[k] = v;
    }
  };

  SK.flip = function () {
    try { if (typeof pycmd === "function") { pycmd("ans"); return true; } } catch (e) {}
    return false;
  };

  SK.normalize = function (s) {
    s = String(s || "");
    if (s.normalize) s = s.normalize("NFKC");
    s = s.replace(/[ァ-ヶ]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x60); });
    return s.replace(/[\s、。，．,.！？!?「」『』（）()・〜～ー-]/g, function (c) { return c === "ー" ? c : ""; });
  };

  // "ok": the pattern this card teaches. "alt": another natural way to say it, which also
  // counts as right: the card never makes you speak one way when Japanese allows several.
  // "close": natural Japanese that means something a little different from the cue (でしょう
  // for "might"); it isn't a miss, but the back says how it differs.
  SK.grade = function (typed, answers, also, close) {
    var t = SK.normalize(typed);
    if (!t) return "empty";
    for (var i = 0; i < answers.length; i++) if (SK.normalize(answers[i]) === t) return "ok";
    for (var j = 0; j < (also || []).length; j++) if (SK.normalize(also[j]) === t) return "alt";
    for (var k = 0; k < (close || []).length; k++) if (SK.normalize(close[k].t) === t) return "close";
    return "no";
  };

  SK.closeNote = function (typed, close) {
    var t = SK.normalize(typed);
    for (var k = 0; k < (close || []).length; k++) {
      if (SK.normalize(close[k].t) === t) { var n = String(close[k].n || ""); return n.charAt(0).toUpperCase() + n.slice(1); }
    }
    return "";
  };

  // The note for an `also` form: its own note if it has one, else the card's general note.
  SK.altNote = function (typed, notes, general) {
    var t = SK.normalize(typed);
    for (var f in notes || {}) if (Object.prototype.hasOwnProperty.call(notes, f) && SK.normalize(f) === t) return notes[f];
    return general || "";
  };

  // A play button for a sentence's recording, if the deck was built with audio.
  SK.audio = function (au) {
    if (!au) return "";
    return '<button type="button" class="sk-play" aria-label="Play the sentence" onclick="SK.play(\'' +
      SK.esc(au).replace(/'/g, "") + '\')">▶</button>';
  };

  SK.play = function (name) {
    try {
      if (window.__skAudio) window.__skAudio.pause();
      window.__skAudio = new Audio(name);
      window.__skAudio.play();
    } catch (e) {}
  };

  SK.chips = function (meta, kind, extra) {
    var h = '<div class="sk-top"><span class="sk-chip">' + SK.esc(kind) + "</span>";
    if (meta.jlpt) h += '<span class="sk-chip i">' + SK.esc(meta.jlpt) + "</span>";
    if (meta.register && meta.register !== "neutral") h += '<span class="sk-chip a">' + SK.esc(meta.register) + "</span>";
    if (meta.level) h += '<span class="sk-chip i">L' + SK.esc(meta.level) + "</span>";
    return h + '<span class="sk-right">' + (extra || "") + "</span></div>";
  };

  SK.foot = function (meta) {
    return meta.link ? '<div class="sk-foot"><a href="' + SK.esc(meta.link) + '">Dictionary</a></div>' : "";
  };

  function furiToggle(el) {
    if (!el) return;
    el.addEventListener("click", function () { el.classList.toggle("sk-furi-hide"); });
  }

  function optionButtons(labels, onPick) {
    var box = document.createElement("div");
    box.className = "sk-opts";
    labels.forEach(function (label, k) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "sk-opt";
      b.innerHTML = '<span class="n">' + (k + 1) + "</span><span>" + label + "</span>";
      b.addEventListener("click", function () { onPick(k, b); });
      box.appendChild(b);
    });
    document.onkeydown = function (ev) {
      var n = parseInt(ev.key, 10);
      if (n >= 1 && n <= labels.length) { var btn = box.children[n - 1]; if (btn) btn.click(); }
    };
    return box;
  }

  function selectButton(box, b) {
    for (var i = 0; i < box.children.length; i++) box.children[i].classList.remove("chosen");
    b.classList.add("chosen");
  }

  function storeKey(meta, day, kind) { return "sk:" + kind + ":" + meta.key + ":" + day; }

  // ---------- Catch ----------
  SK.catchSetup = function (pool, meta, day) {
    var i = SK.pick(meta.key, pool.length, day);
    var item = pool[i];
    var order = SK.shuffle(SK.range(item.o.length), meta.key + ":o:" + day);
    return { i: i, item: item, order: order };
  };

  // A read sentence (straight from the dictionary, no options): read it, then flip for the meaning.
  function readFront(root, meta, st, n) {
    var item = st.item;
    root.innerHTML = SK.chips(meta, "Read", (st.i + 1) + " / " + n) +
      '<div class="sk-sent sk-furi-hide" id="sk-s">' + SK.segs(item.s, item.h, item.w, 0, item.x) + "</div>" +
      '<div class="sk-q">What does it say?</div>';
    furiToggle(document.getElementById("sk-s"));
  }

  function readBack(root, meta, st, n) {
    var item = st.item;
    var html = SK.chips(meta, "Read", (st.i + 1) + " / " + n) +
      '<div class="sk-sent" id="sk-s">' + SK.segs(item.s, item.h, item.w) + SK.audio(item.au) + "</div>" +
      '<div class="sk-back"><div class="sk-en" style="font-size:18px;color:inherit">' + SK.esc(item.e) + "</div>" +
      '<div class="sk-idea" style="font-size:15px;font-weight:500">' + SK.esc(meta.idea) + "</div>" +
      '<div class="sk-shape">' + SK.esc(meta.shape) + "</div>";
    if (meta.notes) html += "<div>" + SK.esc(meta.notes) + "</div>";
    html += SK.foot(meta) + "</div>";
    root.innerHTML = html;
    furiToggle(document.getElementById("sk-s"));
  }

  SK.catchFront = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-pool"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta || !pool.length) return;
    var day = SK.day(), st = SK.catchSetup(pool, meta, day), item = st.item;
    if (item.r) return readFront(root, meta, st, pool.length);
    root.innerHTML = SK.chips(meta, "Catch", (st.i + 1) + " / " + pool.length) +
      '<div class="sk-sent sk-furi-hide" id="sk-s">' + SK.segs(item.s, null, item.w, 0, item.x) + "</div>" +
      '<div class="sk-q">' + SK.esc(item.q) + "</div>";
    furiToggle(document.getElementById("sk-s"));
    var box = optionButtons(st.order.map(function (k) { return SK.esc(item.o[k].t); }), function (pos, b) {
      selectButton(box, b);
      SK.store.set(storeKey(meta, day, "c"), { i: st.i, pick: st.order[pos] });
      SK.flip();
    });
    root.appendChild(box);
  };

  SK.catchBack = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-pool"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta || !pool.length) return;
    var day = SK.day(), st = SK.catchSetup(pool, meta, day), item = st.item;
    if (item.r) return readBack(root, meta, st, pool.length);
    var saved = SK.store.get(storeKey(meta, day, "c"));
    var pick = saved && saved.i === st.i ? saved.pick : null;
    var right = -1;
    for (var k = 0; k < item.o.length; k++) if (item.o[k].k) right = k;
    var html = SK.chips(meta, "Catch", (st.i + 1) + " / " + pool.length) +
      '<div class="sk-sent" id="sk-s">' + SK.segs(item.s, item.h, item.w) + SK.audio(item.au) + "</div>" +
      '<div class="sk-q">' + SK.esc(item.q) + "</div><div class=\"sk-opts\">";
    st.order.forEach(function (k, pos) {
      var cls = k === right ? " right" : k === pick ? " wrong" : "";
      html += '<div class="sk-opt' + cls + '"><span class="n">' + (pos + 1) + "</span><span>" + SK.esc(item.o[k].t) + "</span></div>";
    });
    html += '</div><div class="sk-back">';
    if (pick === null) html += '<div class="sk-verdict none">Not answered.</div>';
    else if (pick === right) html += '<div class="sk-verdict ok">Right.</div>';
    else html += '<div class="sk-verdict no">Wrong.</div>';
    html += '<div class="sk-en">' + SK.esc(item.e) + "</div>";
    if (pick !== null && pick !== right) {
      var chosen = item.o[pick], tw = chosen.w && meta.twins ? meta.twins[chosen.w] : null;
      if (tw) html += '<div class="sk-trap">That\'s <b>' + SK.esc(tw.t) + "</b>." +
        (chosen.y ? " " + SK.esc(chosen.y) : "") + (tw.n ? " " + SK.esc(tw.n) : "") + "</div>";
      else if (chosen.y) html += '<div class="sk-trap">' + SK.esc(chosen.y) + "</div>";
    }
    if (item.y) html += '<div class="sk-rule">' + SK.esc(item.y) + "</div>";
    html += '<div class="sk-shape">' + SK.esc(meta.shape) + '</div><div class="sk-idea" style="font-size:15px;font-weight:500">' + SK.esc(meta.idea) + "</div>";
    html += SK.foot(meta) + "</div>";
    root.innerHTML = html;
    furiToggle(document.getElementById("sk-s"));
  };

  // ---------- Meet ----------
  SK.meetFront = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-pool"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta) return;
    var html = SK.chips(meta, "Meet", "") + '<div class="sk-ex">';
    (meta.meet || []).forEach(function (m) {
      html += '<div class="sk-sent small">' + SK.segs(m.s, m.h, m.w, 0, m.x) + "</div>";
    });
    html += '</div><div class="sk-q">What does the marked part add?</div>';
    root.innerHTML = html;
  };

  SK.meetBack = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-pool"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta) return;
    var html = SK.chips(meta, "Meet", "") + '<div class="sk-ex">';
    (meta.meet || []).forEach(function (m) {
      html += '<div class="sk-sent small">' + SK.segs(m.s, m.h, m.w) + SK.audio(m.au) + '</div><div class="sk-en">' + SK.esc(m.e) + "</div>";
    });
    html += '</div><div class="sk-back"><div class="sk-idea">' + SK.esc(meta.idea) + "</div>" +
      '<div class="sk-shape">' + SK.esc(meta.shape) + "</div>";
    if (meta.notes) html += "<div>" + SK.esc(meta.notes) + "</div>";
    if (meta.english) html += '<div class="sk-gloss">' + SK.esc(meta.english) + "</div>";
    if (meta.misleads) html += '<div class="sk-trap">' + SK.esc(meta.misleads) + "</div>";
    html += SK.foot(meta) + "</div>";
    root.innerHTML = html;
  };

  // ---------- Build ----------
  SK.buildSetup = function (pool, meta, day) {
    var i = SK.pick(meta.key + ":b", pool.length, day);
    return { i: i, item: pool[i] };
  };

  SK.buildFront = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-build"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta || !pool.length) return;
    var day = SK.day(), st = SK.buildSetup(pool, meta, day), item = st.item;
    root.innerHTML = SK.chips(meta, "Build", "output") +
      '<div class="sk-en">' + SK.esc(item.c) + "</div>" +
      '<div class="sk-sent">' + SK.segs(item.b, null, item.w) + '<span class="sk-gap">？</span>' + SK.segs(item.a, null, item.w, item.h[1]) + "</div>" +
      '<form class="sk-input" id="sk-f"><input id="sk-in" type="text" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Missing part" aria-label="Your answer"></form>';
    var input = document.getElementById("sk-in");
    document.getElementById("sk-f").addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (SK.grade(input.value, item.ans, item.also, item.cl) === "empty") return;
      SK.store.set(storeKey(meta, day, "b"), { i: st.i, typed: input.value });
      SK.flip();
    });
    setTimeout(function () { try { input.focus(); } catch (e) {} }, 50);
  };

  SK.buildBack = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-build"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta || !pool.length) return;
    var day = SK.day(), st = SK.buildSetup(pool, meta, day), item = st.item;
    var saved = SK.store.get(storeKey(meta, day, "b"));
    var typed = saved && saved.i === st.i ? saved.typed : null;
    var g = typed === null ? null : SK.grade(typed, item.ans, item.also, item.cl);
    var html = SK.chips(meta, "Build", "output") + '<div class="sk-en">' + SK.esc(item.c) + "</div>" +
      '<div class="sk-sent">' + SK.segs(item.f, item.h, item.w) + SK.audio(item.au) + '</div><div class="sk-back">';
    // The sentence above already shows the target; list a few other right answers, not all of them.
    var others = item.ans.slice(1).concat(item.also || []), more = others.length - 4;
    var alsoRight = others.length ? '<div class="sk-hint">Also right: 「' + others.slice(0, 4).map(SK.esc).join("」「") + "」" +
      (more > 0 ? " and " + more + " more" : "") + "</div>" : "";
    if (g === null) html += '<div class="sk-verdict none">Not answered.</div>' + alsoRight;
    else if (g === "ok") html += '<div class="sk-verdict ok">Right.</div>';
    else if (g === "alt") html += '<div class="sk-verdict ok">Right.</div>' +
      '<div class="sk-hint">Target: 「' + SK.esc(item.ans[0]) + "」" + (SK.altNote(typed, item.an, item.n) ? " " + SK.esc(SK.altNote(typed, item.an, item.n)) : "") + "</div>";
    else if (g === "close") html += '<div class="sk-verdict close">Close: press Hard.</div><div>' + SK.esc(SK.closeNote(typed, item.cl)) + "</div>" + alsoRight;
    else html += '<div class="sk-verdict no">Wrong.</div><div class="sk-hint">You wrote 「' + SK.esc(typed) + "」</div>" + alsoRight;
    if (item.y) html += '<div class="sk-rule">' + SK.esc(item.y) + "</div>";
    html += '<div class="sk-shape">' + SK.esc(meta.shape) + "</div>" + SK.foot(meta) + "</div>";
    root.innerHTML = html;
  };

  // ---------- Tell apart ----------
  // Each review shows two items from the set, so a guess on a two-way item
  // is right a quarter of the time, not half.
  SK.contrastSetup = function (pool, meta, day) {
    var n = pool.length, first = SK.pick(meta.key, n, day);
    var idx = [first];
    if (n > 1) {
      var second = SK.pick(meta.key + ":2", n, day);
      if (second === first) second = (first + 1) % n;
      idx.push(second);
    }
    return idx.map(function (i, slot) {
      return { i: i, item: pool[i], order: SK.shuffle(SK.range(pool[i].o.length), meta.key + ":o" + slot + ":" + day) };
    });
  };

  SK.contrastFront = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-pool"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta || !pool.length) return;
    var day = SK.day(), st = SK.contrastSetup(pool, meta, day);
    var picks = st.map(function () { return null; }), boxes = [];
    root.innerHTML = SK.chips(meta, "Tell apart", "") +
      '<div class="sk-q">Which fits?</div>';
    st.forEach(function (x, slot) {
      var wrap = document.createElement("div");
      wrap.className = "sk-pair";
      wrap.innerHTML = '<div class="sk-sent sk-furi-hide" id="sk-s' + slot + '">' + SK.segs(x.item.b, null, x.item.w) +
        '<span class="sk-gap">？</span>' + SK.segs(x.item.a, null, x.item.w, okEnd(x.item)) + "</div>";
      root.appendChild(wrap);
      furiToggle(document.getElementById("sk-s" + slot));
      var box = optionButtons(x.order.map(function (k) { return SK.segs(x.item.o[k].s, null); }), function (pos, b) {
        selectButton(box, b);
        picks[slot] = x.order[pos];
        SK.store.set(storeKey(meta, day, "t"), { i: st.map(function (y) { return y.i; }), pick: picks });
        if (picks.every(function (p) { return p !== null; })) SK.flip();
      });
      box.classList.add("row");
      wrap.appendChild(box);
      boxes.push(box);
    });
    // Number keys answer the first sentence still open.
    document.onkeydown = function (ev) {
      var n = parseInt(ev.key, 10), slot = picks.indexOf(null);
      if (slot < 0 || !(n >= 1)) return;
      var btn = boxes[slot].children[n - 1];
      if (btn) btn.click();
    };
  };

  SK.contrastBack = function () {
    var root = document.getElementById("sk"), pool = SK.json("sk-pool"), meta = SK.json("sk-meta");
    if (!root || !pool || !meta || !pool.length) return;
    var day = SK.day(), st = SK.contrastSetup(pool, meta, day);
    var saved = SK.store.get(storeKey(meta, day, "t"));
    var same = saved && saved.i && saved.i.join() === st.map(function (y) { return y.i; }).join();
    var picks = same ? saved.pick : st.map(function () { return null; });
    var rights = st.map(function (x) {
      for (var k = 0; k < x.item.o.length; k++) if (x.item.o[k].k) return k;
      return -1;
    });
    var answered = picks.every(function (p) { return p !== null && p !== undefined; });
    var wrong = st.filter(function (x, s) { return picks[s] !== null && picks[s] !== undefined && picks[s] !== rights[s]; }).length;
    var html = SK.chips(meta, "Tell apart", "") + '<div class="sk-back" style="border-top:0;padding-top:0">';
    if (!answered) html += '<div class="sk-verdict none">Not answered.</div>';
    else if (!wrong) html += '<div class="sk-verdict ok">Right.</div>';
    else html += '<div class="sk-verdict no">' + (wrong === st.length && st.length > 1 ? "Both wrong." : "One wrong.") + "</div>";
    st.forEach(function (x, s) {
      var item = x.item, right = rights[s], pick = picks[s];
      var mark = pick === null || pick === undefined ? "" : pick === right ? '<span class="sk-mark ok">✓</span>' : '<span class="sk-mark no">✗</span>';
      html += '<div class="sk-pair">' + mark + '<div class="sk-ox"><span class="o">○</span><span>' + SK.segs(item.o[right].f, item.o[right].h, item.o[right].w) + "</span>";
      if (item.o[right].y) html += '<span class="why">' + SK.esc(item.o[right].y) + "</span>";
      for (var j = 0; j < item.o.length; j++) {
        if (j === right) continue;
        html += '<span class="x">×</span><span>' + SK.segs(item.o[j].f, item.o[j].h, item.o[j].w) + "</span>";
        if (item.o[j].y) html += '<span class="why">' + SK.esc(item.o[j].y) + "</span>";
      }
      html += '</div><div class="sk-en">' + SK.esc(item.e) + SK.audio(item.au) + "</div></div>";
    });
    html += '<div class="sk-rule">' + SK.esc(meta.rule) + "</div></div>";
    root.innerHTML = html;
  };

  return SK;
})();
if (typeof module !== "undefined") module.exports = SK;
