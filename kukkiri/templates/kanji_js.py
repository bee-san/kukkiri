"""Core client-side JS for `kukkiri_kanji` cards (grading, traps, twin drills, personal notes)."""

from __future__ import annotations

from kukkiri.templates.shared import SHARED_LVL_DECORATE_JS, SHARED_UTIL_JS

# Shared grading, twin-diff rendering, and inline "Drill Twins" helper library
SHARED_KWK_CORE_JS = (
    SHARED_UTIL_JS
    + "\n"
    + SHARED_LVL_DECORATE_JS
    + "\n"
    + r"""/*__KWK_LIB_START:kanji_core__*/
(function () {
  if (window.__kwk) return;
  var U = window.__kwkUtil;
  var esc = U.esc;
  var toHira = U.toHira;
  var normMeaning = U.normEn;
  var normReading = U.normReading;
  var readJson = U.readJson;
  var extractTypedFromCode = U.extractTypedFromCode;

  // Optimal string alignment (Damerau-Levenshtein) distance for WK-style typo tolerance
  function editDist(a, b) {
    var la = a.length, lb = b.length;
    if (la === 0) return lb;
    if (lb === 0) return la;
    var dp = [];
    for (var i = 0; i <= la; i++) {
      dp[i] = [i];
      for (var j = 1; j <= lb; j++) dp[i][j] = i === 0 ? j : 0;
    }
    for (var i2 = 1; i2 <= la; i2++) {
      for (var j2 = 1; j2 <= lb; j2++) {
        var cost = a.charAt(i2 - 1) === b.charAt(j2 - 1) ? 0 : 1;
        var val = Math.min(dp[i2 - 1][j2] + 1, dp[i2][j2 - 1] + 1, dp[i2 - 1][j2 - 1] + cost);
        if (i2 > 1 && j2 > 1 && a.charAt(i2 - 1) === b.charAt(j2 - 2) && a.charAt(i2 - 2) === b.charAt(j2 - 1)) {
          val = Math.min(val, dp[i2 - 2][j2 - 2] + 1);
        }
        dp[i2][j2] = val;
      }
    }
    return dp[la][lb];
  }

  function allowedTypos(target) {
    if (target.length >= 8) return 2;
    if (target.length >= 4) return 1;
    return 0;
  }

  var IRREG_EN = {
    wrote: "write", written: "write", writing: "write", held: "hold", spoke: "speak", spoken: "speak",
    saw: "see", seen: "see", seeing: "see", went: "go", gone: "go", going: "go", goes: "go",
    did: "do", done: "do", doing: "do", does: "do", being: "be",
    came: "come", coming: "come", ate: "eat", eaten: "eat", eating: "eat", using: "use",
    drank: "drink", drunk: "drink", ran: "run", running: "run", knew: "know", known: "know", thought: "think",
    bought: "buy", sold: "sell", made: "make", making: "make", took: "take", taken: "take", taking: "take",
    gave: "give", given: "give", giving: "give", having: "have", living: "live", moving: "move", loving: "love",
    told: "tell", heard: "hear", felt: "feel", kept: "keep", left: "leave",
    found: "find", stood: "stand", sat: "sit", sitting: "sit", slept: "sleep", died: "die", dying: "die",
    lying: "lie", tying: "tie", aging: "age", owing: "owe", flew: "fly", flown: "fly",
    grew: "grow", grown: "grow", built: "build", sent: "send", spent: "spend",
    lost: "lose", won: "win", winning: "win", broke: "break", broken: "break", chose: "choose", chosen: "choose",
    fell: "fall", fallen: "fall", drew: "draw", drawn: "draw", drove: "drive", driven: "drive",
    wore: "wear", worn: "wear", threw: "throw", thrown: "throw", caught: "catch", taught: "teach",
    fought: "fight", brought: "bring", met: "meet", paid: "pay", laid: "lay", said: "say", sang: "sing",
    sung: "sing", swam: "swim", swum: "swim", swimming: "swim", began: "begin", begun: "begin", beginning: "begin",
    hid: "hide", hidden: "hide", rode: "ride", ridden: "ride", rose: "rise", risen: "rise", shook: "shake",
    shaken: "shake", shone: "shine", shot: "shoot", sank: "sink", sunk: "sink", stole: "steal",
    stolen: "steal", struck: "strike", swore: "swear", sworn: "swear", tore: "tear", torn: "tear",
    woke: "wake", woken: "wake", bent: "bend", burnt: "burn", dealt: "deal", dug: "dig", fed: "feed",
    fled: "flee", froze: "freeze", frozen: "freeze", hung: "hang", lit: "light", meant: "mean",
    sought: "seek", shrank: "shrink", slid: "slide", swept: "sweep", swollen: "swell", swung: "swing",
    wept: "weep", wrung: "wring", forgot: "forget", forgotten: "forget", forgetting: "forget",
    putting: "put", cutting: "cut", hitting: "hit", setting: "set", getting: "get", letting: "let",
    stopping: "stop", dropping: "drop", planning: "plan", shipping: "ship",
    children: "child", men: "man", women: "woman", feet: "foot", teeth: "tooth", mice: "mouse",
    people: "person", lives: "life", knives: "knife", wives: "wife", leaves: "leaf", halves: "half",
    shelves: "shelf", wolves: "wolf", thieves: "thief", geese: "goose", oxen: "ox"
  };

  // Generate safe English base-form candidates for single-word inflections (writing -> write, books -> book, running -> run)
  function enStems(w) {
    var out = [w];
    if (!w || w.indexOf(" ") >= 0 || w.length < 3) return out;
    if (IRREG_EN[w]) out.push(IRREG_EN[w]);
    function add(s) { if (s && s.length >= 3 && out.indexOf(s) < 0) out.push(s); }
    var isShortCvc = function (s) { return s.length === 3 && /^[^aeiou][aeiou][^aeiou]$/.test(s); };
    if (/ying$/.test(w) && w.length >= 5) {
      add(w.slice(0, -4) + "ie");
      add(w.slice(0, -3));
    } else if (/ing$/.test(w) && w.length >= 6) {
      var b = w.slice(0, -3);
      if (b.length >= 4 && b.charAt(b.length - 1) === b.charAt(b.length - 2)) {
        add(b.slice(0, -1));
      } else {
        if (!isShortCvc(b)) add(b);
        if (/[bcdfghjklmnpqrstvwxz]$/.test(b)) add(b + "e");
      }
    } else if (/ied$/.test(w) && w.length >= 5) {
      add(w.slice(0, -3) + "y");
    } else if (/ed$/.test(w) && w.length >= 5) {
      var b2 = w.slice(0, -2);
      if (b2.length >= 4 && b2.charAt(b2.length - 1) === b2.charAt(b2.length - 2)) {
        add(b2.slice(0, -1));
      } else {
        if (!isShortCvc(b2)) add(b2);
        add(b2 + "e");
      }
    } else if (/ies$/.test(w) && w.length >= 5) {
      add(w.slice(0, -3) + "y");
    } else if (/(?:ches|shes|xes|zes|ses)$/.test(w) && w.length >= 5) {
      add(w.slice(0, -2));
    } else if (/s$/.test(w) && !/ss$/.test(w) && w.length >= 4) {
      add(w.slice(0, -1));
    }
    return out;
  }

  function singleStemsOverlap(a, b) {
    if (!a || !b) return false;
    if (a === b) return true;
    var sa = enStems(a), sb = enStems(b);
    for (var i = 0; i < sa.length; i++) {
      if (sb.indexOf(sa[i]) >= 0) return true;
    }
    return false;
  }

  function stemsOverlap(a, b) {
    if (!a || !b) return false;
    var hasSpaceA = a.indexOf(" ") >= 0;
    var hasSpaceB = b.indexOf(" ") >= 0;
    if (!hasSpaceA && !hasSpaceB) return singleStemsOverlap(a, b);
    if (hasSpaceA && hasSpaceB) {
      var wa = a.split(" "), wb = b.split(" ");
      if (wa.length !== wb.length || wa.length > 4) return false;
      for (var i = 0; i < wa.length; i++) {
        if (!singleStemsOverlap(wa[i], wb[i])) return false;
      }
      return true;
    }
    return false;
  }

  function twinNormMeanings(tw) {
    var raw = [tw.kw].concat(tw.ms || []);
    var out = [];
    for (var i = 0; i < raw.length; i++) {
      var nm = normMeaning(raw[i]);
      if (nm && out.indexOf(nm) < 0) out.push(nm);
    }
    return out;
  }

  function twinFuzzyDist(nt, ntm) {
    if (!nt || !ntm) return 99;
    var best = 99;
    if (ntm.length >= 4 && nt.length >= 4) {
      var maxD = allowedTypos(ntm);
      if (maxD === 2 && nt.length < 6) maxD = 1;
      if (maxD > 0) {
        var d = editDist(nt, ntm);
        if (d <= maxD && d < best) best = d;
      }
    }
    // Single-word stem + 1-edit typo (e.g. "writting" -> stem "writ" ~ "write", "objectrs" -> "objectr" ~ "object")
    if (best > 1 && nt.indexOf(" ") < 0 && ntm.indexOf(" ") < 0) {
      var sa = enStems(nt), sb = enStems(ntm);
      for (var i = 0; i < sa.length; i++) {
        if (sa[i].length < 4) continue;
        for (var j = 0; j < sb.length; j++) {
          if (sb[j].length < 4) continue;
          if (editDist(sa[i], sb[j]) <= 1) return 1;
        }
      }
    }
    return best;
  }


  // Grade a Kanji Meaning answer with Lookalike Trap / Meaning Contrast detection BEFORE fuzzy forgiveness
  function gradeMeaning(typedRaw, acceptedMeanings, acceptedReadings, confusables) {
    if (typedRaw === null) return { status: "preview" };
    if (!String(typedRaw || "").trim()) return { status: "none", typed: typedRaw };
    var nt = normMeaning(typedRaw);
    var confs = confusables || [];
    if (!nt) {
      // Non-Latin input (e.g. kana typed directly on a Meaning card!)
      var asKanaOnly = normReading(typedRaw);
      if (asKanaOnly && acceptedReadings.indexOf(asKanaOnly) >= 0) {
        return { status: "wrong_mode", typed: typedRaw, kana: asKanaOnly };
      }
      if (asKanaOnly) {
        for (var ck = 0; ck < confs.length; ck++) {
          var twk = confs[ck];
          var twRsk = [twk.r].concat(twk.rs || []);
          for (var rk = 0; rk < twRsk.length; rk++) {
            if (twRsk[rk] && asKanaOnly === toHira(twRsk[rk])) {
              return { status: "trap", typed: typedRaw, twin: twk, trapKind: "reading" };
            }
          }
        }
      }
      return { status: "bad", typed: typedRaw };
    }

    var accList = [];
    for (var i = 0; i < acceptedMeanings.length; i++) {
      var nm = normMeaning(acceptedMeanings[i]);
      if (nm) accList.push({ raw: acceptedMeanings[i], norm: nm, idx: i });
    }

    // 1. Exact meaning match on self
    for (var a = 0; a < accList.length; a++) {
      if (nt === accList[a].norm) {
        return { status: "good", typed: typedRaw, matchIdx: accList[a].idx, matched: accList[a].raw, fuzzy: false };
      }
    }

    // 2. Exact Lookalike Trap / Meaning Contrast check (BEFORE fuzzy self-forgiveness!)
    for (var c = 0; c < confs.length; c++) {
      var tw = confs[c];
      var twMs = twinNormMeanings(tw);
      for (var m = 0; m < twMs.length; m++) {
        if (nt === twMs[m]) {
          return { status: "trap", typed: typedRaw, twin: tw, trapKind: "meaning" };
        }
      }
    }

    // 3. Inflection/stem match on self accepted meanings (e.g. "writing" for "write", "coming together" for "come together")
    for (var s1 = 0; s1 < accList.length; s1++) {
      if (stemsOverlap(nt, accList[s1].norm)) {
        return {
          status: "good",
          typed: typedRaw,
          matchIdx: accList[s1].idx,
          matched: accList[s1].raw,
          fuzzy: false
        };
      }
    }

    // 4. Inflection/stem Lookalike Trap check (BEFORE fuzzy self-forgiveness so e.g. "held" on "cold" catches twin "hold"!)
    for (var c2 = 0; c2 < confs.length; c2++) {
      var tw2 = confs[c2];
      var twMs2 = twinNormMeanings(tw2);
      for (var m2 = 0; m2 < twMs2.length; m2++) {
        if (stemsOverlap(nt, twMs2[m2])) {
          return { status: "trap", typed: typedRaw, twin: tw2, trapKind: "meaning" };
        }
      }
    }

    // 5. Typo forgiveness on self (Damerau-Levenshtein)
    var bestFuzzy = null;
    for (var f = 0; f < accList.length; f++) {
      var maxD = allowedTypos(accList[f].norm);
      if (maxD > 0) {
        var d = editDist(nt, accList[f].norm);
        if (d <= maxD && (!bestFuzzy || d < bestFuzzy.dist)) {
          bestFuzzy = { dist: d, item: accList[f] };
        }
      }
    }
    if (bestFuzzy) {
      return {
        status: "good",
        typed: typedRaw,
        matchIdx: bestFuzzy.item.idx,
        matched: bestFuzzy.item.raw,
        fuzzy: true
      };
    }

    // 6. Fuzzy typo + stem-fuzzy Lookalike Trap check across ALL twin meanings (e.g. "objectr" -> 物, "writting" -> 書, "bookk" -> 書!)
    var bestTrap = null;
    for (var c3 = 0; c3 < confs.length; c3++) {
      var tw3 = confs[c3];
      var twMs3 = twinNormMeanings(tw3);
      var kRank = tw3.kind === "meaning" ? 1 : 0;
      for (var m3 = 0; m3 < twMs3.length; m3++) {
        var td = twinFuzzyDist(nt, twMs3[m3]);
        if (td < 99 && (!bestTrap || td < bestTrap.dist || (td === bestTrap.dist && kRank < bestTrap.kRank))) {
          bestTrap = { dist: td, kRank: kRank, twin: tw3 };
        }
      }
    }
    if (bestTrap) {
      return { status: "trap", typed: typedRaw, twin: bestTrap.twin, trapKind: "meaning" };
    }

    // 7. Wrong-mode notice: did user type a valid READING of self instead of meaning?
    var asKana = normReading(typedRaw);
    if (asKana && acceptedReadings.indexOf(asKana) >= 0) {
      return { status: "wrong_mode", typed: typedRaw, kana: asKana };
    }

    // 8. Cross-mode twin reading check (e.g. typing "sho" / "kaku" on 事 catches 書!)
    if (asKana) {
      for (var c4 = 0; c4 < confs.length; c4++) {
        var tw4 = confs[c4];
        var twRs4 = [tw4.r].concat(tw4.rs || []);
        for (var r4 = 0; r4 < twRs4.length; r4++) {
          if (twRs4[r4] && asKana === toHira(twRs4[r4])) {
            return { status: "trap", typed: typedRaw, twin: tw4, trapKind: "reading" };
          }
        }
      }
    }

    return { status: "bad", typed: typedRaw };
  }

  // Grade a Kanji Reading answer with multi-reading + Lookalike Trap detection
  function gradeReading(typedRaw, acceptedReadings, acceptedMeanings, confusables, lastRawAscii) {
    if (typedRaw === null) return { status: "preview" };
    var nt = normReading(typedRaw);
    if (!nt) return { status: "none", typed: typedRaw };
    var confs = confusables || [];

    // 1. Accepted reading match
    var hit = acceptedReadings.indexOf(nt);
    if (hit >= 0) {
      return { status: "good", typed: nt, hitIdx: hit };
    }

    // 2. Lookalike Trap check (typed reading matches a twin's reading!)
    for (var c = 0; c < confs.length; c++) {
      var tw = confs[c];
      var twRs = [tw.r].concat(tw.rs || []);
      for (var r = 0; r < twRs.length; r++) {
        if (twRs[r] && nt === toHira(twRs[r])) {
          return { status: "trap", typed: nt, twin: tw, trapKind: "reading" };
        }
      }
    }

    // 3. Wrong-mode notice: did user type an English meaning of self into the reading box?
    var checkAscii = lastRawAscii || typedRaw;
    var nmCheck = normMeaning(checkAscii);
    if (nmCheck) {
      for (var m = 0; m < acceptedMeanings.length; m++) {
        var nma = normMeaning(acceptedMeanings[m]);
        if (nma && (nmCheck === nma || stemsOverlap(nmCheck, nma))) {
          return { status: "wrong_mode", typed: checkAscii, expectedMode: "reading" };
        }
      }
      // 4. Cross-mode twin English meaning check (typed twin's English meaning on a Reading card!)
      for (var c2 = 0; c2 < confs.length; c2++) {
        var tw2 = confs[c2];
        var twMs = twinNormMeanings(tw2);
        for (var tm = 0; tm < twMs.length; tm++) {
          if (nmCheck === twMs[tm] || stemsOverlap(nmCheck, twMs[tm])) {
            return { status: "trap", typed: checkAscii, twin: tw2, trapKind: "meaning" };
          }
        }
      }
    }

    return { status: "bad", typed: nt };
  }

  function renderCompChips(list, cls) {
    if (!list || !list.length) return "";
    var out = [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].phoneticRoot) continue;
      var g = list[i].glyph || list[i].g || "";
      var n = list[i].name || list[i].n || "";
      var ph = list[i].phonetic;
      var phBadge = ph
        ? "<span class=\"kwk-chip-ph" + (ph.match ? "" : " is-exc") + "\" title=\"形声 phonetic component\">" + esc(ph.r) + "</span>"
        : "";
      out.push(
        "<span class=\"kwk-chip " + (cls || "") + (ph ? " kwk-chip-phonetic" : "") + "\">" +
          "<span class=\"kwk-chip-g\">" + esc(g) + "</span>" +
          (n ? "<span class=\"kwk-chip-n\">" + esc(n) + "</span>" : "") +
          phBadge +
        "</span>"
      );
    }
    return out.join("");
  }

  function renderPhoneticBox(container, selfKanji, comps) {
    if (!container || !comps || !comps.length) return false;
    var phComp = null;
    var rootComp = null;
    for (var i = 0; i < comps.length; i++) {
      if (comps[i].phonetic) { phComp = comps[i]; break; }
      if (comps[i].phoneticRoot) { rootComp = comps[i]; }
    }
    if (phComp) {
      var ph = phComp.phonetic;
      var g = phComp.glyph || phComp.g || "";
      var fam = (ph.family || []).join("・");
      if (ph.match) {
        container.innerHTML =
          "<div class=\"kwk-keisei is-match\">" +
            "<span class=\"kwk-keisei-tag\">形声 Phonetic</span>" +
            "<span><strong class=\"kwk-keisei-g\">" + esc(g) + "</strong> → <strong class=\"kwk-keisei-rdg\">" + esc(ph.r) + "</strong> " +
            "<span class=\"kwk-keisei-stat\">(" + ph.hit + "/" + ph.total + ")</span>" +
            (fam ? " · <span class=\"kwk-keisei-fam\">" + esc(fam) + "</span>" : "") +
            "</span>" +
          "</div>";
      } else {
        container.innerHTML =
          "<div class=\"kwk-keisei is-exc\">" +
            "<span class=\"kwk-keisei-tag\">形声 Exception</span>" +
            "<span><strong class=\"kwk-keisei-g\">" + esc(g) + "</strong> usually reads <strong class=\"kwk-keisei-rdg\">" + esc(ph.r) + "</strong> " +
            "<span class=\"kwk-keisei-stat\">(" + ph.hit + "/" + ph.total + (fam ? ": " + esc(fam) : "") + ")</span> — watch <strong>" + esc(selfKanji) + "</strong>’s reading</span>" +
          "</div>";
      }
      container.style.display = "block";
      return true;
    }
    if (rootComp) {
      var rfam = (rootComp.family || []).join("・");
      container.innerHTML =
        "<div class=\"kwk-keisei is-root\">" +
          "<span class=\"kwk-keisei-tag\">形声 Phonetic Root</span>" +
          "<span><strong class=\"kwk-keisei-g\">" + esc(rootComp.g || selfKanji) + "</strong> gives <strong class=\"kwk-keisei-rdg\">" + esc(rootComp.r) + "</strong> " +
          "<span class=\"kwk-keisei-stat\">(" + rootComp.hit + "/" + rootComp.total + ")</span>" +
          (rfam ? " in <span class=\"kwk-keisei-fam\">" + esc(rfam) + "</span>" : "") +
          "</span>" +
        "</div>";
      container.style.display = "block";
      return true;
    }
    container.style.display = "none";
    container.innerHTML = "";
    return false;
  }

  function setupKanjiPersonalNote() {
    var sec = document.getElementById("kwk-pnote-sec");
    var body = document.getElementById("kwk-pnote-body");
    var editBtn = document.getElementById("kwk-pnote-edit-btn");
    var addWrap = document.getElementById("kwk-pnote-add-wrap");
    var addBtn = document.getElementById("kwk-pnote-add-btn");
    var editor = document.getElementById("kwk-pnote-editor");
    var ta = document.getElementById("kwk-pnote-ta");
    var saveBtn = document.getElementById("kwk-pnote-save");
    var cancelBtn = document.getElementById("kwk-pnote-cancel");
    var statusEl = document.getElementById("kwk-pnote-status");
    if (!sec || !body) return;

    var canEdit = Boolean(window.__kukkiriGateActive && typeof window.pycmd === "function");
    var curText = (body.innerText || body.textContent || "").replace(/\r\n/g, "\n").trim();

    function notifyPnoteFocus(on) {
      if (!canEdit) return;
      try { window.pycmd("kukkiri_pnote_focus:" + (on ? "1" : "0")); } catch (e) {}
    }

    function syncView() {
      var hasVal = Boolean(curText);
      notifyPnoteFocus(false);
      sec.style.display = hasVal ? "block" : "none";
      body.style.display = "block";
      body.textContent = curText;
      if (editor) editor.style.display = "none";
      if (editBtn) editBtn.style.display = (canEdit && hasVal) ? "inline-flex" : "none";
      if (addWrap) addWrap.style.display = (canEdit && !hasVal) ? "flex" : "none";
    }

    function openEditor() {
      if (!canEdit || !editor || !ta) return;
      sec.style.display = "block";
      body.style.display = "none";
      if (editBtn) editBtn.style.display = "none";
      if (addWrap) addWrap.style.display = "none";
      editor.style.display = "block";
      ta.value = curText;
      if (statusEl) statusEl.textContent = "";
      notifyPnoteFocus(true);
      try { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); } catch (e) {}
      setTimeout(function () { try { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); } catch (e) {} }, 20);
    }

    function commitSave() {
      if (!canEdit || !ta) return;
      var nextVal = ta.value.replace(/\r\n/g, "\n").trim();
      curText = nextVal;
      try {
        window.pycmd("kukkiri_save_pnote:" + JSON.stringify({ text: nextVal }));
      } catch (e) {}
      syncView();
    }

    if (ta && !ta.__kwkBound) {
      ta.__kwkBound = true;
      ta.addEventListener("focus", function () { notifyPnoteFocus(true); });
      ta.addEventListener("blur", function () { notifyPnoteFocus(false); });
      ["keydown", "keyup", "keypress"].forEach(function (evName) {
        ta.addEventListener(evName, function (ev) {
          ev.stopPropagation();
          if (evName === "keydown") {
            if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
              ev.preventDefault();
              commitSave();
            } else if (ev.key === "Escape") {
              ev.preventDefault();
              syncView();
            }
          }
        });
      });
    }
    if (editBtn) editBtn.addEventListener("click", openEditor);
    if (addBtn) addBtn.addEventListener("click", openEditor);
    if (saveBtn) saveBtn.addEventListener("click", commitSave);
    if (cancelBtn) cancelBtn.addEventListener("click", syncView);
    syncView();
  }

  function renderTrapBanner(selfKanji, selfKw, selfComps, twin, trapKind, typed) {
    var isMeaning = twin.kind === "meaning";
    var diffHtml = "";
    if (twin.note) {
      diffHtml = "<div class=\"kwk-trap-note\">" + esc(twin.note) + "</div>";
    } else if ((twin.selfDiff && twin.selfDiff.length) || (twin.twinDiff && twin.twinDiff.length)) {
      diffHtml =
        "<div class=\"kwk-trap-diff\">" +
          "<div><strong>" + esc(selfKanji) + "</strong> (" + esc(selfKw) + "): " +
            renderCompChips(twin.selfDiff, "kwk-chip-diff") +
            (twin.shared && twin.shared.length ? " + " + renderCompChips(twin.shared, "kwk-chip-shared") : "") +
          "</div>" +
          "<div><strong>" + esc(twin.k) + "</strong> (" + esc(twin.kw) + "): " +
            renderCompChips(twin.twinDiff, "kwk-chip-twin") +
            (twin.shared && twin.shared.length ? " + " + renderCompChips(twin.shared, "kwk-chip-shared") : "") +
          "</div>" +
        "</div>";
    }
    return (
      "<div class=\"kwk-trap-banner" + (isMeaning ? " is-meaning" : "") + "\">" +
        "<div class=\"kwk-trap-head\">" + (isMeaning ? "⚡ Meaning Contrast!" : "⚡ Lookalike Trap!") + "</div>" +
        "<div class=\"kwk-trap-sub\">You typed <strong>" + esc(typed) + "</strong> — that belongs to " +
          "<span class=\"kwk-trap-kanji\">" + esc(twin.k) + "</span> (" + esc(twin.kw) + " · " + esc(twin.r) + "), not " +
          "<span class=\"kwk-trap-kanji\">" + esc(selfKanji) + "</span> (" + esc(selfKw) + ")!</div>" +
        diffHtml +
      "</div>"
    );
  }

  // The kanji that share this one's keyword, and how they differ
  function renderNuanceBox(selfKw, confusables) {
    var others = (confusables || []).filter(function (tw) { return tw.nuance; });
    if (!others.length) return "";
    var ks = others.map(function (tw) { return "<span class=\"kwk-trap-kanji\">" + esc(tw.k) + "</span>"; }).join(" ");
    return (
      "<div class=\"kwk-trap-banner is-meaning\">" +
        "<div class=\"kwk-trap-head\">Nuance</div>" +
        "<div class=\"kwk-trap-sub\">" + ks + " also " + (others.length > 1 ? "mean" : "means") + " “" + esc(selfKw) + "”</div>" +
        "<div class=\"kwk-trap-note\">" + esc(others[0].nuance) + "</div>" +
      "</div>"
    );
  }

  function renderConfusablesSection(container, selfKanji, selfKw, selfReading, selfComps, confusables, trappedKanji) {
    if (!container || !confusables || !confusables.length) return;
    // Float trapped twin to the front if present
    var list = confusables.slice();
    if (trappedKanji) {
      list.sort(function (a, b) {
        return (a.k === trappedKanji ? -1 : 0) - (b.k === trappedKanji ? -1 : 0);
      });
    }

    var cards = [];
    for (var i = 0; i < list.length; i++) {
      var tw = list[i];
      var isTrap = trappedKanji && tw.k === trappedKanji;
      var isMeaning = tw.kind === "meaning";
      var diffLine = "";
      if (tw.note) {
        diffLine = "<div class=\"kwk-tw-note\">" + esc(tw.note) + "</div>";
      } else {
        var parts = [];
        if (tw.selfDiff && tw.selfDiff.length) {
          parts.push("<span class=\"kwk-tw-tag-self\">" + esc(selfKanji) + ": " + renderCompChips(tw.selfDiff, "kwk-chip-diff kwk-chip-sm") + "</span>");
        }
        if (tw.twinDiff && tw.twinDiff.length) {
          parts.push("<span class=\"kwk-tw-tag-twin\">" + esc(tw.k) + ": " + renderCompChips(tw.twinDiff, "kwk-chip-twin kwk-chip-sm") + "</span>");
        }
        if (tw.shared && tw.shared.length) {
          parts.push("<span class=\"kwk-tw-tag-shared\">shared: " + renderCompChips(tw.shared, "kwk-chip-shared kwk-chip-sm") + "</span>");
        }
        if (parts.length) diffLine = "<div class=\"kwk-tw-diffs\">" + parts.join("") + "</div>";
      }

      var kindBadge = isMeaning ? "<span class=\"kwk-tw-kind-badge\">Meaning Contrast</span>" : "";
      cards.push(
        "<div class=\"kwk-tw-card" + (isTrap ? " is-trapped" : "") + (isMeaning ? " is-meaning" : "") + "\">" +
          "<div class=\"kwk-tw-top\">" +
            "<span class=\"kwk-tw-char\">" + esc(tw.k) + "</span>" +
            "<div class=\"kwk-tw-info\">" +
              "<div class=\"kwk-tw-kw\">" + esc(tw.kw) + kindBadge + "</div>" +
              "<div class=\"kwk-tw-rdg\">" + esc(tw.r) + (tw.strokes ? " · " + tw.strokes + " strokes" : "") + "</div>" +
            "</div>" +
          "</div>" +
          diffLine +
        "</div>"
      );
    }

    container.innerHTML =
      "<div class=\"kwk-sec-head\">" +
        "<span class=\"kwk-sec-title\">Visual Twins &amp; Component Diff</span>" +
        "<button type=\"button\" class=\"kwk-drill-btn\" id=\"kwk-drill-btn\">⚡ Drill Twins</button>" +
      "</div>" +
      "<div id=\"kwk-drill-box\" class=\"kwk-drill-box\" style=\"display:none\"></div>" +
      "<div class=\"kwk-tw-grid\">" + cards.join("") + "</div>";

    var btn = document.getElementById("kwk-drill-btn");
    var drillBox = document.getElementById("kwk-drill-box");
    var visList = list.filter(function (x) { return x.kind !== "meaning"; });
    var drillList = visList.length ? visList : list;
    if (btn && drillBox) {
      btn.addEventListener("click", function () {
        if (drillBox.style.display === "none") {
          drillBox.style.display = "block";
          btn.textContent = "✕ Close Drill";
          startInlineTwinDrill(drillBox, selfKanji, selfKw, selfReading, selfComps, drillList);
        } else {
          drillBox.style.display = "none";
          btn.textContent = "⚡ Drill Twins";
        }
      });
    }
  }

  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var tmp = a[i]; a[i] = a[j]; a[j] = tmp;
    }
    return a;
  }

  function startInlineTwinDrill(box, selfKanji, selfKw, selfReading, selfComps, twins) {
    // Build pool of self + up to 4 twins
    var pool = [{ k: selfKanji, kw: selfKw, r: selfReading, comps: selfComps }];
    for (var i = 0; i < Math.min(4, twins.length); i++) {
      pool.push({ k: twins[i].k, kw: twins[i].kw, r: twins[i].r, note: twins[i].note, twinDiff: twins[i].twinDiff, selfDiff: twins[i].selfDiff });
    }
    // 2 quick rounds: target self first, then a random twin
    var rounds = [pool[0]];
    if (pool.length > 1) rounds.push(pool[1 + Math.floor(Math.random() * (pool.length - 1))]);
    var rIdx = 0;

    function renderRound() {
      if (rIdx >= rounds.length) {
        box.innerHTML = "<div class=\"kwk-drill-done\">✓ Twin check sharp! <button type=\"button\" class=\"kwk-drill-again\">Again</button></div>";
        var ag = box.querySelector(".kwk-drill-again");
        if (ag) ag.addEventListener("click", function () { startInlineTwinDrill(box, selfKanji, selfKw, selfReading, selfComps, twins); });
        return;
      }
      var target = rounds[rIdx];
      var choices = shuffle(pool);
      var btns = choices.map(function (ch) {
        return "<button type=\"button\" class=\"kwk-pick-tile\" data-k=\"" + esc(ch.k) + "\">" + esc(ch.k) + "</button>";
      }).join("");
      box.innerHTML =
        "<div class=\"kwk-drill-prompt\">Tap the kanji for <strong>" + esc(target.kw) + "</strong> <span class=\"kwk-drill-rdg\">(" + esc(target.r) + ")</span></div>" +
        "<div class=\"kwk-pick-row\">" + btns + "</div>" +
        "<div class=\"kwk-drill-fb\"></div>";
      var fb = box.querySelector(".kwk-drill-fb");
      var tiles = box.querySelectorAll(".kwk-pick-tile");
      for (var t = 0; t < tiles.length; t++) {
        tiles[t].addEventListener("click", function (ev) {
          var el = ev.currentTarget;
          var picked = el.getAttribute("data-k");
          if (picked === target.k) {
            el.classList.add("is-correct");
            fb.innerHTML = "<span class=\"kwk-fb-ok\">✓ " + esc(target.k) + " = " + esc(target.kw) + "</span>";
            setTimeout(function () { rIdx++; renderRound(); }, 520);
          } else {
            el.classList.add("is-wrong");
            var info = pool.filter(function (x) { return x.k === picked; })[0];
            fb.innerHTML = "<span class=\"kwk-fb-bad\">✗ That's " + esc(picked) + " (" + esc(info ? info.kw : "") + ") — check the radical!</span>";
          }
        });
      }
    }
    renderRound();
  }

  function playAnchorAudio(filename, btnEl) {
    if (!filename || typeof Audio === "undefined") return;
    try {
      if (window.__kwkAnchorAudio) {
        window.__kwkAnchorAudio.pause();
        window.__kwkAnchorAudio.currentTime = 0;
      }
      var a = new Audio(filename);
      window.__kwkAnchorAudio = a;
      if (btnEl) {
        btnEl.classList.add("is-playing");
        var clear = function () { btnEl.classList.remove("is-playing"); };
        a.addEventListener("ended", clear);
        a.addEventListener("error", clear);
      }
      var p = a.play();
      if (p && p.catch) p.catch(function () { if (btnEl) btnEl.classList.remove("is-playing"); });
    } catch (e) {}
  }

  function renderAnchorWords(container, words) {
    if (!container || !words || !words.length) return;
    var items = words.map(function (w) {
      var audioBtn = w.audio
        ? "<button type=\"button\" class=\"kwk-word-play\" data-audio=\"" + esc(w.audio) + "\" title=\"Play pronunciation\" aria-label=\"Play pronunciation\">▶</button>"
        : "";
      var pitchChip = (w.pitch != null && w.pitch !== "")
        ? "<span class=\"kwk-word-pitch\">[" + esc(w.pitch) + "]</span>"
        : "";
      return (
        "<div class=\"kwk-word-pill" + (w.audio ? " has-audio" : "") + "\"" + (w.audio ? " data-audio=\"" + esc(w.audio) + "\"" : "") + ">" +
          audioBtn +
          "<span class=\"kwk-word-expr\">" + esc(w.expr) + "</span>" +
          "<span class=\"kwk-word-rdg\">" + esc(w.rdg) + "</span>" +
          pitchChip +
          "<span class=\"kwk-word-def\">" + esc(w.def) + "</span>" +
        "</div>"
      );
    }).join("");
    container.innerHTML =
      "<div class=\"kwk-sec-head\"><span class=\"kwk-sec-title\">Anchor Words in Deck</span></div>" +
      "<div class=\"kwk-word-list\">" + items + "</div>";
    var btns = container.querySelectorAll(".kwk-word-play");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function (ev) {
        ev.stopPropagation();
        var btn = ev.currentTarget;
        playAnchorAudio(btn.getAttribute("data-audio"), btn);
      });
    }
    var pills = container.querySelectorAll(".kwk-word-pill.has-audio");
    for (var j = 0; j < pills.length; j++) {
      pills[j].addEventListener("click", function (ev) {
        if (window.getSelection && String(window.getSelection()).length) return;
        var pill = ev.currentTarget;
        playAnchorAudio(pill.getAttribute("data-audio"), pill.querySelector(".kwk-word-play"));
      });
    }
  }

  function renderReadingsRow(container, displayReadings, hitReading) {
    if (!container || !displayReadings || !displayReadings.length) return;
    var pills = displayReadings.map(function (r) {
      var isHit = hitReading && toHira(r.reading) === toHira(hitReading);
      var romSrc = (r.label || r.reading || "").replace(/[()（）]/g, "");
      var rom = window.__ktRomaji ? window.__ktRomaji(romSrc) : "";
      return (
        "<span class=\"kwk-rdg-pill kwk-rdg-" + esc(r.kind) + (isHit ? " is-hit" : "") + "\">" +
          "<span class=\"kwk-rdg-kind\">" + (r.kind === "on" ? "ON" : "KUN") + "</span>" +
          "<span class=\"kwk-rdg-txt\">" + esc(r.label || r.reading) + "</span>" +
          (rom ? "<span class=\"kwk-rdg-rom\">" + esc(rom) + "</span>" : "") +
          (r.pct ? "<span class=\"kwk-rdg-pct\">" + r.pct + "%</span>" : "") +
        "</span>"
      );
    }).join("");
    container.innerHTML = pills;
  }

  function getVisionRealm(levelNum) {
    var n = parseInt(levelNum, 10) || 1;
    if (n <= 10) return { tier: 1, jp: "ぼんやり", max: false };
    if (n <= 20) return { tier: 2, jp: "うっすら", max: false };
    if (n <= 30) return { tier: 3, jp: "すっきり", max: false };
    if (n <= 40) return { tier: 4, jp: "はっきり", max: false };
    if (n <= 50) return { tier: 5, jp: "くっきり", max: false };
    return { tier: 6, jp: "ばっちり", max: n >= 60 };
  }



  function decorateLevelBadges() {
    if (window.__kwkDecorateLevels) window.__kwkDecorateLevels();
  }

  function applyHeroResultState(heroBox, status) {
    if (!heroBox) return;
    heroBox.classList.remove("is-good", "is-bad");
    if (status === "good") heroBox.classList.add("is-good");
    else if (status === "bad" || status === "trap" || status === "wrong_mode") heroBox.classList.add("is-bad");
  }

  function renderKanjiBackSections(kanji, kw, pr, comps, twins, words, trappedK) {
    var compChipsHtml = renderCompChips(comps, "kwk-chip-base");
    var hasKeisei = renderPhoneticBox(document.getElementById("kwk-keisei-slot"), kanji, comps);
    if (compChipsHtml || hasKeisei) {
      document.getElementById("kwk-comp-sec").style.display = "block";
      document.getElementById("kwk-comp-row").innerHTML = compChipsHtml;
    }
    if (twins.length) {
      var twSec = document.getElementById("kwk-twins-sec");
      twSec.style.display = "block";
      renderConfusablesSection(twSec, kanji, kw, pr, comps, twins, trappedK);
    }
    if (words.length) {
      var wSec = document.getElementById("kwk-words-sec");
      wSec.style.display = "block";
      renderAnchorWords(wSec, words);
    }
    setupKanjiPersonalNote();
    decorateLevelBadges();
  }

  // Ensure Level 1 start timer is seeded even if user skipped Intro 1/4
  try {
    if (window.localStorage && !window.localStorage.getItem("kukkiri_tracker_v1")) {
      window.localStorage.setItem("kukkiri_tracker_v1", JSON.stringify({ startTs: Date.now(), goalDate: "", done: {} }));
    }
  } catch (e) {}

  window.__kwk = {
    esc: esc,
    toHira: toHira,
    normMeaning: normMeaning,
    normReading: normReading,
    editDist: editDist,
    readJson: readJson,
    extractTypedFromCode: extractTypedFromCode,
    gradeMeaning: gradeMeaning,
    gradeReading: gradeReading,
    renderCompChips: renderCompChips,
    renderPhoneticBox: renderPhoneticBox,
    setupKanjiPersonalNote: setupKanjiPersonalNote,
    renderTrapBanner: renderTrapBanner,
    renderNuanceBox: renderNuanceBox,
    renderConfusablesSection: renderConfusablesSection,
    renderAnchorWords: renderAnchorWords,
    renderReadingsRow: renderReadingsRow,
    getVisionRealm: getVisionRealm,
    decorateLevelBadges: decorateLevelBadges,
    applyHeroResultState: applyHeroResultState,
    renderKanjiBackSections: renderKanjiBackSections,
    shuffle: shuffle
  };
})();
/*__KWK_LIB_END:kanji_core__*/"""
)

