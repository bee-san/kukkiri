"""Onboarding slides, 60-level milestone cards, finale card, and tracker JS (`kukkiri_intro`)."""

from __future__ import annotations

KUKKIRI_INTRO_MODEL_NAME = "kukkiri_intro"
KUKKIRI_INTRO_FIELDS = ["Step", "Title", "FrontHtml", "BackHtml"]

KUKKIRI_INTRO_FRONT = """<!-- kukkiri_intro: Onboarding Slide Front -->
<div class="kwk-wrap kwk-intro-wrap" data-side="front">
  <div class="kwk-topbar">
    <span class="kwk-lvl">KUKKIRI · くっきり</span>
    <span class="kwk-badge kwk-badge-meaning">{{Step}}</span>
  </div>
  <div class="kwk-intro-hero">
    <div class="kwk-intro-title">{{Title}}</div>
    <div class="kwk-intro-front-body">{{FrontHtml}}</div>
  </div>
  <div class="kwk-intro-cta">Tap <strong>Show Answer</strong> to read &rarr; press <strong>Easy</strong> (or Suspend) when ready</div>
</div>
"""

KUKKIRI_TRACKER_JS = r"""
(function () {
  var KEY = "kukkiri_tracker_v1";
  var TOTAL_STUDY_CARDS = 11424; // 4,454 Kanji cards + 6,970 Vocab cards
  var DAY_MS = 86400000;

  function loadState() {
    try {
      var raw = window.localStorage && window.localStorage.getItem(KEY);
      if (raw) {
        var obj = JSON.parse(raw);
        if (obj && typeof obj === "object") {
          if (!obj.done || typeof obj.done !== "object") obj.done = {};
          return obj;
        }
      }
    } catch (e) {}
    return { startTs: null, goalDate: "", done: {} };
  }

  function saveState(st) {
    try {
      if (window.localStorage) window.localStorage.setItem(KEY, JSON.stringify(st));
    } catch (e) {}
  }

  function formatDuration(ms) {
    if (!ms || ms < 60000) return "under a minute";
    var mins = Math.round(ms / 60000);
    if (mins < 60) return mins + (mins === 1 ? " min" : " mins");
    var hrs = Math.floor(mins / 60);
    var remM = mins % 60;
    if (hrs < 24) {
      return hrs + (hrs === 1 ? " hr" : " hrs") + (remM ? " " + remM + " min" : "");
    }
    var days = Math.floor(hrs / 24);
    var remH = hrs % 24;
    if (days < 14 && remH > 0) {
      return days + (days === 1 ? " day, " : " days, ") + remH + (remH === 1 ? " hr" : " hrs");
    }
    return days + (days === 1 ? " day" : " days");
  }

  function parseDateStr(str) {
    if (!str || !/^\d{4}-\d{2}-\d{2}$/.test(str)) return null;
    var parts = str.split("-");
    return new Date(parseInt(parts[0], 10), parseInt(parts[1], 10) - 1, parseInt(parts[2], 10), 23, 59, 59).getTime();
  }

  function toDateInputStr(ts) {
    var d = new Date(ts);
    var y = d.getFullYear();
    var m = d.getMonth() + 1;
    var day = d.getDate();
    return y + "-" + (m < 10 ? "0" : "") + m + "-" + (day < 10 ? "0" : "") + day;
  }

  function formatShortDate(ts) {
    try {
      return new Date(ts).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
    } catch (e) {
      return toDateInputStr(ts);
    }
  }

  function calcDailyPace(goalDateStr, remainingCards, remainingLevels, nowMs) {
    var now = nowMs != null ? nowMs : Date.now();
    var targetMs = parseDateStr(goalDateStr);
    if (!targetMs) return { valid: false, reason: "Select a target date." };
    var daysLeft = Math.ceil((targetMs - now) / DAY_MS);
    if (daysLeft <= 0) return { valid: false, reason: "Pick a date in the future." };
    var cards = Math.max(0, remainingCards);
    var lvls = Math.max(1, remainingLevels);
    var newPerDay = cards === 0 ? 0 : Math.max(1, Math.ceil(cards / daysLeft));
    var kanjiPerDay = Math.max(1, Math.round((newPerDay * 2227) / TOTAL_STUDY_CARDS));
    var vocabPerDay = Math.max(1, Math.round((newPerDay * 6970) / TOTAL_STUDY_CARDS));
    var daysPerLevel = (daysLeft / lvls).toFixed(1);
    return {
      valid: true,
      daysLeft: daysLeft,
      newPerDay: newPerDay,
      kanjiPerDay: kanjiPerDay,
      vocabPerDay: vocabPerDay,
      daysPerLevel: daysPerLevel,
      targetMs: targetMs
    };
  }

  window.__kwkTracker = {
    loadState: loadState,
    saveState: saveState,
    formatDuration: formatDuration,
    toDateInputStr: toDateInputStr,
    formatShortDate: formatShortDate,
    calcDailyPace: calcDailyPace,
    TOTAL_STUDY_CARDS: TOTAL_STUDY_CARDS
  };
})();
"""

KUKKIRI_INTRO_BACK = (
    r"""<!-- kukkiri_intro: Onboarding / Milestone Slide Back -->
<div class="kwk-wrap kwk-intro-wrap" data-side="back">
  <div class="kwk-topbar">
    <span class="kwk-lvl">KUKKIRI · くっきり</span>
    <span class="kwk-badge kwk-badge-meaning">{{Step}}</span>
  </div>
  <div class="kwk-intro-card">
    <div class="kwk-intro-title kwk-intro-title-sm">{{Title}}</div>
    <div class="kwk-intro-body">{{BackHtml}}</div>
  </div>
  <div class="kwk-intro-cta">Press <strong>Suspend (@)</strong> or <strong>Easy</strong> to move on</div>
</div>
<script>
"""
    + KUKKIRI_TRACKER_JS
    + r"""
(function () {
  var T = window.__kwkTracker;

  // 1. Gentle sakura burst on milestone / completion cards
  var stage = document.getElementById("kwk-confetti-stage");
  if (stage) {
    var burstMode = stage.getAttribute("data-burst") || "mini";
    var glyphs = burstMode === "full"
      ? ["🌸", "✨", "💮", "🌸", "✨"]
      : ["🌸", "✨", "💮"];
    function launchBurst(count) {
      stage.innerHTML = "";
      for (var i = 0; i < count; i++) {
        var p = document.createElement("span");
        p.className = "kwk-confetti-p";
        p.textContent = glyphs[i % glyphs.length];
        p.style.left = (4 + Math.random() * 92).toFixed(1) + "%";
        p.style.animationDelay = (Math.random() * 0.7).toFixed(2) + "s";
        p.style.animationDuration = (1.8 + Math.random() * 1.4).toFixed(2) + "s";
        p.style.fontSize = (14 + Math.floor(Math.random() * 11)) + "px";
        stage.appendChild(p);
      }
    }
    launchBurst(burstMode === "full" ? 28 : 12);
    var replayBtn = document.getElementById("kwk-confetti-btn");
    if (replayBtn) {
      replayBtn.addEventListener("click", function () {
        launchBurst(burstMode === "full" ? 32 : 16);
      });
    }
  }

  // 2. Interactive Goal Date -> New Cards / Day Calculator (Intro 1/4)
  var goalCalc = document.getElementById("kwk-goal-calc");
  if (goalCalc && T) {
    var st = T.loadState();
    var now = Date.now();
    if (!st.startTs) { st.startTs = now; T.saveState(st); }
    var dateInput = document.getElementById("kwk-goal-date");
    var outBox = document.getElementById("kwk-goal-out");
    var presetBtns = goalCalc.querySelectorAll(".kwk-goal-preset");

    function renderGoal(dateStr, persist) {
      var res = T.calcDailyPace(dateStr, T.TOTAL_STUDY_CARDS, 60, now);
      if (!res.valid) {
        outBox.innerHTML = '<div class="kwk-goal-err">' + res.reason + '</div>';
        return;
      }
      if (persist) {
        st.goalDate = dateStr;
        st.goalNewPerDay = res.newPerDay;
        T.saveState(st);
      }
      var note = res.newPerDay > 35
        ? "Ambitious pace — expect a heavy daily review load."
        : res.newPerDay >= 20
          ? "Steady focused pace — solid balance of progress and reviews."
          : "Comfortable sustainable pace — great for pairing with immersion.";
      outBox.innerHTML =
        '<div class="kwk-goal-big">You will need to do <span>' + res.newPerDay + ' new cards / day</span></div>' +
        '<div class="kwk-goal-sub">~' + res.kanjiPerDay + ' new kanji + ~' + res.vocabPerDay + ' vocab / day · ~' + res.daysPerLevel + ' days per level (' + res.daysLeft + ' days to ' + T.formatShortDate(res.targetMs) + ')</div>' +
        '<div class="kwk-goal-note">' + note + (persist ? ' <strong>✓ Goal saved</strong>' : '') + '</div>';
    }

    var initDate = st.goalDate || T.toDateInputStr(now + 548 * 86400000);
    if (dateInput) {
      dateInput.value = initDate;
      dateInput.min = T.toDateInputStr(now + 30 * 86400000);
      dateInput.addEventListener("change", function () {
        for (var j = 0; j < presetBtns.length; j++) presetBtns[j].classList.remove("is-active");
        renderGoal(dateInput.value, true);
      });
    }
    for (var b = 0; b < presetBtns.length; b++) {
      presetBtns[b].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        var days = parseInt(btn.getAttribute("data-days"), 10) || 548;
        var ds = T.toDateInputStr(now + days * 86400000);
        if (dateInput) dateInput.value = ds;
        for (var k = 0; k < presetBtns.length; k++) presetBtns[k].classList.remove("is-active");
        btn.classList.add("is-active");
        renderGoal(ds, true);
      });
    }
    renderGoal(initDate, Boolean(st.goalDate));
  }

  // 3. Per-Level Elapsed Time & Goal Pace Tracker (L01..L60 checkpoints)
  var tracker = document.getElementById("kwk-lvl-tracker");
  if (tracker && T) {
    var lvl = parseInt(tracker.getAttribute("data-lvl"), 10) || 1;
    var remCards = parseInt(tracker.getAttribute("data-rem"), 10) || 0;
    var st2 = T.loadState();
    var now2 = Date.now();
    if (!st2.startTs) st2.startTs = now2;
    if (!st2.done[lvl]) {
      st2.done[lvl] = now2;
      T.saveState(st2);
    }
    var doneTs = st2.done[lvl];
    var prevTs = (lvl > 1 && st2.done[lvl - 1]) ? st2.done[lvl - 1] : st2.startTs;
    var lvlMs = Math.max(0, doneTs - prevTs);
    var totalMs = Math.max(0, doneTs - st2.startTs);
    var pad = (lvl < 10 ? "0" : "") + lvl;

    var mainLine = "";
    if (lvl === 60) {
      mainLine = totalMs >= 3600000
        ? "Total time from Level 01 to Level 60: <strong>" + T.formatDuration(totalMs) + "</strong>"
        : "Level 60 completion recorded!";
    } else if (lvlMs >= 60000) {
      mainLine = "It took you <strong>" + T.formatDuration(lvlMs) + "</strong> to complete Level " + pad + "!";
    } else {
      mainLine = "Level " + pad + " timer logged — future level times will be tracked automatically on this device.";
    }

    var subParts = [];
    if (lvl < 60 && totalMs >= 3600000) {
      var avgMs = totalMs / lvl;
      var etaTs = doneTs + avgMs * (60 - lvl);
      subParts.push("Avg: <strong>" + T.formatDuration(avgMs) + "/level</strong>");
      subParts.push("Est. Level 60: <strong>" + T.formatShortDate(etaTs) + "</strong>");
    }
    if (lvl < 60 && st2.goalDate) {
      var pace = T.calcDailyPace(st2.goalDate, remCards, 60 - lvl, doneTs);
      if (pace.valid) {
        subParts.push("For your <strong>" + T.formatShortDate(pace.targetMs) + "</strong> goal: <strong>" + pace.newPerDay + " new/day</strong>");
      }
    }

    tracker.innerHTML =
      '<div class="kwk-time-main">⏱ ' + mainLine + '</div>' +
      (subParts.length ? '<div class="kwk-time-sub">' + subParts.join(' · ') + '</div>' : '');
  }
})();
</script>
"""
)

KUKKIRI_INTRO_CSS = r"""@charset "UTF-8";
:root {
  --kwk-bg: oklch(97% 0.014 343.198);
  --kwk-surface: oklch(94.5% 0.022 343.2);
  --kwk-card: rgba(255, 255, 255, 0.86);
  --kwk-border: rgba(200, 30, 100, 0.22);
  --kwk-text: #4a2335;
  --kwk-muted: #7a4f63;
  --kwk-pink: #d82b73;
  --kwk-pink-soft: rgba(216, 43, 115, 0.12);
  --kwk-indigo: #5b3fa6;
  --kwk-teal: #1d7a6c;
  --kwk-gold: #c98a12;
  --kwk-gold-soft: rgba(234, 179, 8, 0.16);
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
  --kwk-teal: #5eead4;
  --kwk-gold: #fbbf24;
  --kwk-gold-soft: rgba(251, 191, 36, 0.18);
}
* { box-sizing: border-box; }
body, .card {
  margin: 0; padding: 0;
  background: var(--kwk-bg) !important;
  color: var(--kwk-text);
  font-family: var(--kwk-font-sans);
  line-height: 1.55;
}
.kwk-wrap { max-width: 44rem; margin: 0 auto; padding: 20px 16px 36px; position: relative; }
.kwk-topbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 8px; margin-bottom: 16px; }
.kwk-lvl { font-size: 12px; font-weight: 700; letter-spacing: 0.08em; padding: 3px 10px; border-radius: 999px; background: var(--kwk-surface); color: var(--kwk-muted); border: 1px solid var(--kwk-border); }
.kwk-badge { font-size: 12px; font-weight: 800; letter-spacing: 0.09em; padding: 4px 12px; border-radius: 999px; color: #fff; }
.kwk-badge-meaning { background: linear-gradient(135deg, #e94b89, #c81e64); }
.kwk-badge-reading { background: linear-gradient(135deg, #6d4ec4, #4c3399); }
.kwk-badge-vocab   { background: linear-gradient(135deg, #1f8a78, #146658); }
.kwk-intro-hero, .kwk-intro-card {
  background: rgba(248, 236, 242, 0.96);
  border: 1px solid var(--kwk-border);
  border-radius: 18px;
  padding: 26px 22px;
  text-align: center;
  position: relative;
  overflow: hidden;
  box-shadow: 0 12px 32px rgba(74, 35, 53, 0.14);
}
.nightMode .kwk-intro-hero, .night_mode .kwk-intro-hero,
.nightMode .kwk-intro-card, .night_mode .kwk-intro-card {
  background: rgba(39, 27, 35, 0.96);
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.45);
}
.kwk-intro-card { text-align: left; }
.kwk-intro-title { font-size: clamp(1.55rem, 5vw, 2.15rem); font-weight: 800; margin-bottom: 10px; color: var(--kwk-text); }
.kwk-intro-title-sm { font-size: 1.42rem; text-align: center; margin-bottom: 16px; }
.kwk-intro-jp { font-family: var(--kwk-font-serif); font-size: clamp(2.1rem, 7vw, 2.8rem); color: var(--kwk-pink); line-height: 1.2; margin-bottom: 8px; }
.kwk-intro-sub { font-size: 1rem; color: var(--kwk-muted); max-width: 34rem; margin: 0 auto; }
.kwk-intro-list { margin: 0; padding-left: 1.2rem; display: flex; flex-direction: column; gap: 10px; font-size: 15px; }
.kwk-intro-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 12px; }
@media (max-width: 520px) { .kwk-intro-grid { grid-template-columns: 1fr; } }
.kwk-intro-tile { background: var(--kwk-card); border: 1px solid var(--kwk-border); border-radius: 12px; padding: 12px; text-align: left; font-size: 14px; }
.kwk-intro-tile > strong:first-child { display: block; margin-bottom: 4px; color: var(--kwk-pink); }
.kwk-intro-demo { display: flex; justify-content: center; gap: 14px; flex-wrap: wrap; margin-top: 14px; }
.kwk-demo-box { background: var(--kwk-card); border: 1px solid var(--kwk-border); border-radius: 12px; padding: 10px 18px; text-align: center; }
.kwk-demo-k { font-family: var(--kwk-font-serif); font-size: 2.6rem; line-height: 1.1; }
.kwk-demo-diff { font-size: 13px; color: var(--kwk-pink); font-weight: 700; margin-top: 4px; }

/* Vision Realms & Resolution Progression */
.kwk-res-strip { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 6px; margin: 14px 0 10px; }
.kwk-res-arrow { color: var(--kwk-muted); font-size: 13px; font-weight: 700; }
.kwk-res-pill {
  display: inline-block;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.06em;
  padding: 3px 9px;
  border-radius: 999px;
  color: #fff;
  vertical-align: middle;
}
.kwk-res-t1 { background: #94667d; }
.kwk-res-t2 { background: #7e57c2; }
.kwk-res-t3 { background: #26869b; }
.kwk-res-t4 { background: #1d8a6f; }
.kwk-res-t5 { background: linear-gradient(135deg, #e94b89, #c81e64); }
.kwk-res-t6 { background: linear-gradient(135deg, #e09f1f, #d9468f); box-shadow: 0 0 10px rgba(234, 179, 8, 0.35); }

.kwk-milestone { background: var(--kwk-card); border-left: 4px solid var(--kwk-pink); border-radius: 12px; padding: 10px 14px; margin-bottom: 9px; font-size: 14px; }
.kwk-ms-t1 { border-left-color: #94667d; }
.kwk-ms-t2 { border-left-color: #7e57c2; }
.kwk-ms-t3 { border-left-color: #26869b; }
.kwk-ms-t4 { border-left-color: #1d8a6f; }
.kwk-ms-t5 { border-left-color: #d82b73; }
.kwk-ms-t6 { border-left-color: #e09f1f; background: linear-gradient(135deg, var(--kwk-card), var(--kwk-gold-soft)); border: 1px solid rgba(234, 179, 8, 0.42); border-left: 4px solid #e09f1f; }
.kwk-milestone-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 4px; }
.kwk-milestone-lvl { font-weight: 800; color: var(--kwk-text); font-size: 13px; }
.kwk-milestone-counts { font-size: 11px; font-weight: 700; color: var(--kwk-muted); }
.kwk-ms-quote { font-style: italic; color: var(--kwk-muted); font-size: 13px; margin-bottom: 2px; }
.kwk-intro-tip { margin-top: 12px; padding: 10px 13px; border-radius: 10px; background: var(--kwk-pink-soft); font-size: 13px; text-align: center; }

/* Rank-Up & Level 60 Graduation Certificate */
.kwk-rankup-banner { text-align: center; margin-bottom: 14px; }
.kwk-rankup-big { font-family: var(--kwk-font-serif); font-size: 2.3rem; font-weight: 800; color: var(--kwk-pink); line-height: 1.2; }
.kwk-cert {
  position: relative;
  background: var(--kwk-card);
  border: 2px solid var(--kwk-gold);
  border-radius: 16px;
  padding: 20px 18px;
  text-align: center;
  box-shadow: 0 6px 24px rgba(216, 43, 115, 0.12), inset 0 0 0 4px var(--kwk-gold-soft);
}
.kwk-cert-kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.16em; text-transform: uppercase; color: var(--kwk-gold); }
.kwk-cert-title { font-family: var(--kwk-font-serif); font-size: 2rem; font-weight: 800; margin: 4px 0 8px; }
.kwk-hanko {
  display: inline-block;
  margin-top: 10px;
  padding: 5px 10px;
  border: 2.5px solid #c92a2a;
  border-radius: 8px;
  color: #c92a2a;
  font-family: var(--kwk-font-serif);
  font-weight: 800;
  font-size: 14px;
  letter-spacing: 0.12em;
  transform: rotate(-7deg);
  opacity: 0.9;
}
.nightMode .kwk-hanko, .night_mode .kwk-hanko { color: #f87171; border-color: #f87171; }
.kwk-boss-chips { display: flex; flex-wrap: wrap; justify-content: center; gap: 7px; margin: 12px 0; }
.kwk-boss-chip { background: var(--kwk-surface); border: 1px solid var(--kwk-border); border-radius: 10px; padding: 4px 10px; font-size: 13px; }
.kwk-boss-chip b { font-family: var(--kwk-font-serif); font-size: 17px; color: var(--kwk-pink); margin-right: 3px; }
.kwk-fun-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 14px; }
.kwk-fun-btn {
  border: 1.5px solid var(--kwk-pink);
  background: var(--kwk-pink-soft);
  color: var(--kwk-pink);
  font-weight: 800;
  font-size: 13px;
  padding: 7px 14px;
  border-radius: 999px;
  cursor: pointer;
}
.kwk-fun-btn-gold {
  border-color: var(--kwk-gold);
  background: var(--kwk-gold-soft);
  color: var(--kwk-gold);
}
.kwk-edict-box {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 12px;
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-gold);
  text-align: center;
}
.kwk-edict-jp { font-family: var(--kwk-font-serif); font-size: 17px; font-weight: 700; color: var(--kwk-text); }
.kwk-edict-en { font-size: 13px; color: var(--kwk-muted); margin-top: 3px; font-style: italic; }

/* Goal Calculator, Progress Bar & Per-Level Time Tracker */
.kwk-goal-calc {
  margin-top: 14px;
  background: var(--kwk-card);
  border: 1.5px solid var(--kwk-border);
  border-radius: 14px;
  padding: 14px 16px;
  text-align: center;
}
.kwk-goal-head { font-size: 15px; font-weight: 800; color: var(--kwk-text); margin-bottom: 10px; }
.kwk-goal-controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 7px; margin-bottom: 10px; }
.kwk-goal-preset {
  border: 1px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-text);
  font-weight: 700;
  font-size: 12px;
  padding: 5px 11px;
  border-radius: 999px;
  cursor: pointer;
}
.kwk-goal-preset.is-active, .kwk-goal-preset:hover {
  border-color: var(--kwk-pink);
  background: var(--kwk-pink-soft);
  color: var(--kwk-pink);
}
.kwk-goal-date {
  border: 1.5px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-text);
  border-radius: 9px;
  padding: 4px 10px;
  font-size: 13px;
  font-family: var(--kwk-font-sans);
}
.kwk-goal-out { padding-top: 4px; }
.kwk-goal-big { font-size: 16px; font-weight: 700; color: var(--kwk-text); }
.kwk-goal-big span { color: var(--kwk-pink); font-weight: 800; font-size: 19px; }
.kwk-goal-sub { font-size: 12px; color: var(--kwk-muted); margin-top: 4px; }
.kwk-goal-note { font-size: 12px; color: var(--kwk-teal); margin-top: 4px; }
.kwk-goal-err { font-size: 13px; color: #c0392b; font-weight: 700; }

.kwk-time-box {
  background: var(--kwk-card);
  border: 1.5px solid var(--kwk-border);
  border-radius: 12px;
  padding: 11px 14px;
  margin-bottom: 11px;
  text-align: center;
}
.kwk-time-main { font-size: 15px; color: var(--kwk-text); }
.kwk-time-main strong { color: var(--kwk-pink); }
.kwk-time-sub { font-size: 12px; color: var(--kwk-muted); margin-top: 4px; }

.kwk-prog-wrap { margin: 10px 0 12px; }
.kwk-prog-labels { display: flex; justify-content: space-between; font-size: 12px; font-weight: 700; color: var(--kwk-muted); margin-bottom: 5px; }
.kwk-prog-bar { height: 9px; background: var(--kwk-surface); border: 1px solid var(--kwk-border); border-radius: 999px; overflow: hidden; }
.kwk-prog-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #e94b89, #6d4ec4); }

.kwk-lvl-kanji-row { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin-top: 8px; }
.kwk-lvl-kchip {
  font-family: var(--kwk-font-serif);
  font-size: 20px;
  padding: 2px 9px;
  border-radius: 8px;
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  color: var(--kwk-text);
}

/* Confetti / Sakura Burst Layer */
.kwk-confetti-stage {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
  z-index: 5;
}
.kwk-confetti-p {
  position: absolute;
  top: -28px;
  opacity: 0;
  animation: kwkFall 2.2s ease-out forwards;
}
@keyframes kwkFall {
  0%   { transform: translateY(0) rotate(0deg) scale(0.7); opacity: 0; }
  12%  { opacity: 1; }
  85%  { opacity: 0.95; }
  100% { transform: translateY(420px) rotate(320deg) scale(1.05); opacity: 0; }
}
.kwk-intro-cta {
  width: fit-content;
  margin: 14px auto 0;
  padding: 6px 14px;
  border-radius: 999px;
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  box-shadow: 0 4px 12px rgba(74, 35, 53, 0.08);
  text-align: center;
  font-size: 13px;
  color: var(--kwk-muted);
}
"""

KUKKIRI_INTRO_TEMPLATES = [
    {"name": "Intro", "qfmt": KUKKIRI_INTRO_FRONT, "afmt": KUKKIRI_INTRO_BACK}
]

KUKKIRI_INTRO_CARDS = [
    {
        "Step": "INTRO 1 / 4",
        "Title": "Welcome to Kukkiri (くっきり)",
        "FrontHtml": (
            '<div class="kwk-intro-jp">くっきり</div>'
            '<div class="kwk-intro-sub"><em>"Standing out in sharp visual relief."</em><br>'
            'A frequency-first, WaniKani-style Kanji + Vocab deck engineered to cure kanji blindness.</div>'
        ),
        "BackHtml": (
            '<ul class="kwk-intro-list">'
            '<li><strong>What you will learn:</strong> <strong>2,227 kanji</strong> (all 2,136 Jōyō + 91 high-frequency immersion kanji like 嘘・嬉・噂・覗・繋) paired with <strong>6,970 modern vocabulary words</strong> (<strong>11,424 study cards</strong> across <strong>60 levels</strong>).</li>'
            '<li><strong>How it is ordered:</strong> Strict <strong>mini-waves of 4 kanji &rarr; their unlocked real words</strong>, frequency-first (Jiten + Manabi). You will <strong>never</strong> see a vocab word containing a kanji you have not studied yet.</li>'
            '<li><strong>Recommended Anki Deck Options:</strong>'
            '<div class="kwk-intro-grid">'
            '<div class="kwk-intro-tile"><strong>Gather Order</strong>Ascending position (keeps Kanji before Vocab)</div>'
            '<div class="kwk-intro-tile"><strong>Sibling Burying</strong>Bury new siblings: <strong>OFF</strong> (Meaning + Reading together); Bury review siblings: <strong>ON</strong></div>'
            '<div class="kwk-intro-tile"><strong>Scheduler</strong><code>RWKV-Instant</code> + <code>Curve</code> fallback (via <strong>JSchoreels/anki</strong>) — or FSRS ON</div>'
            '<div class="kwk-intro-tile"><strong>Suspended Cards</strong>Keep <em>Study suspended under new limit</em> <strong>OFF</strong> (in JSchoreels/anki). Suspend intro/milestone cards &amp; already-known vocab freely!</div>'
            '</div></li>'
            '</ul>'
            '<div id="kwk-goal-calc" class="kwk-goal-calc">'
            '<div class="kwk-goal-head">📅 When do you want to finish Level 60?</div>'
            '<div class="kwk-goal-controls">'
            '<button type="button" class="kwk-goal-preset" data-days="365">1 year</button>'
            '<button type="button" class="kwk-goal-preset is-active" data-days="548">1.5 years</button>'
            '<button type="button" class="kwk-goal-preset" data-days="730">2 years</button>'
            '<button type="button" class="kwk-goal-preset" data-days="1095">3 years</button>'
            '<input type="date" id="kwk-goal-date" class="kwk-goal-date" aria-label="Target completion date">'
            '</div>'
            '<div id="kwk-goal-out" class="kwk-goal-out"></div>'
            '</div>'
        ),
    },
    {
        "Step": "INTRO 2 / 4",
        "Title": "How to Study Each Card",
        "FrontHtml": (
            '<div class="kwk-intro-demo">'
            '<span class="kwk-badge kwk-badge-meaning">KANJI MEANING</span>'
            '<span class="kwk-badge kwk-badge-reading">KANJI READING</span>'
            '<span class="kwk-badge kwk-badge-vocab">VOCAB</span>'
            '</div>'
            '<div class="kwk-intro-sub" style="margin-top:14px">Every card is typed — type English on Kanji Meaning cards, and Kana/Romaji on Kanji Reading and Vocab cards.</div>'
        ),
        "BackHtml": (
            '<ul class="kwk-intro-list">'
            '<li><span class="kwk-badge kwk-badge-meaning">KANJI MEANING</span> Type the <strong>English meaning</strong>. Common synonyms and small typos are accepted automatically.</li>'
            '<li><span class="kwk-badge kwk-badge-reading">KANJI READING</span> Type any major <strong>reading</strong> in romaji or kana (auto-converts to hiragana). The back shows real-world ON/KUN usage percentages.</li>'
            '<li><span class="kwk-badge kwk-badge-vocab">VOCAB</span> Type the word reading in romaji or kana. Hover (or tap) any kanji on the back for its radicals and related words, and switch between <strong>Sankoku 8</strong>, <strong>Daijirin 4</strong>, and <strong>JMdict</strong> below the main gloss.</li>'
            '<li><strong>Grading:</strong> Green <strong>✓</strong> &rarr; <strong>Good</strong>. Red <strong>✗</strong> or a <strong>⚡ Lookalike Trap</strong> &rarr; <strong>Again</strong>.</li>'
            '<li><strong>Optional Desktop Add-on (Kukkiri Gate):</strong> Want true WaniKani Guru-gating? Install <code>kukkiri_gate.ankiaddon</code> to keep new vocab locked until all their kanji reach 5+ day intervals.</li>'
            '</ul>'
        ),
    },
    {
        "Step": "INTRO 3 / 4",
        "Title": "How Kukkiri Cures Kanji Blindness",
        "FrontHtml": (
            '<div class="kwk-intro-demo">'
            '<div class="kwk-demo-box"><div class="kwk-demo-k">待</div><div class="kwk-demo-diff">彳 step + 寺</div></div>'
            '<div class="kwk-demo-box"><div class="kwk-demo-k">持</div><div class="kwk-demo-diff">扌 hand + 寺</div></div>'
            '<div class="kwk-demo-box"><div class="kwk-demo-k">時</div><div class="kwk-demo-diff">日 sun + 寺</div></div>'
            '</div>'
            '<div class="kwk-intro-sub" style="margin-top:12px">Built on the principles of Kani so similar kanji never blur into one smudge.</div>'
        ),
        "BackHtml": (
            '<ul class="kwk-intro-list">'
            '<li><strong>Lookalikes are spaced apart:</strong> 99.6% of visually similar pairs (時/持/待/特, 未/末, 情/静/精/晴/清) are separated by <strong>25+ kanji</strong> so you master one before its twin arrives.</li>'
            '<li><strong>⚡ Lookalike Trap Detection:</strong> If you see <strong>待</strong> and type <em>have</em> or <em>も</em> (from <strong>持</strong>), Kukkiri catches the twin confusion before typo forgiveness and highlights the exact radical difference.</li>'
            '<li><strong>Component Diff + ⚡ Drill Twins:</strong> Every kanji card breaks down its radicals and compares its twins side-by-side. Tap <strong>⚡ Drill Twins</strong> on the back after any miss for a 3-second active visual quiz.</li>'
            '<li><strong>Adaptive Twin Picker SRS:</strong> With <strong>Kukkiri Gate</strong> enabled (or by setting <code>EnableTwinPicker = 1</code>), kanji you lapse twice automatically spawn a dedicated multiple-choice <strong>Twin Picker</strong> card.</li>'
            '</ul>'
        ),
    },
    {
        "Step": "INTRO 4 / 4",
        "Title": "What You Will Understand: Level 1 → Level 60",
        "FrontHtml": (
            '<div class="kwk-intro-jp">L01 &rarr; L60</div>'
            '<div class="kwk-res-strip">'
            '<span class="kwk-res-pill kwk-res-t1">ぼんやり</span><span class="kwk-res-arrow">&rarr;</span>'
            '<span class="kwk-res-pill kwk-res-t2">うっすら</span><span class="kwk-res-arrow">&rarr;</span>'
            '<span class="kwk-res-pill kwk-res-t3">すっきり</span><span class="kwk-res-arrow">&rarr;</span>'
            '<span class="kwk-res-pill kwk-res-t4">はっきり</span><span class="kwk-res-arrow">&rarr;</span>'
            '<span class="kwk-res-pill kwk-res-t5">くっきり</span><span class="kwk-res-arrow">&rarr;</span>'
            '<span class="kwk-res-pill kwk-res-t6">ばっちり</span>'
            '</div>'
            '<div class="kwk-intro-sub">How 2,227 frequency-ordered kanji and 6,970 words translate into real anime, manga, and visual novel coverage.</div>'
        ),
        "BackHtml": (
            '<div class="kwk-milestone kwk-ms-t1">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t1">L01</span> After Level 1</span><span class="kwk-milestone-counts">24 kanji · 145 words</span></div>'
            '<strong>~18% of kanji occurrences</strong> in anime subtitles (most shows 14–22%) — core words like 人, 見る, 言う, 何, 思う, and 行く.</div>'

            '<div class="kwk-milestone kwk-ms-t1">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t1">L01–10</span> ぼんやり · Foundations</span><span class="kwk-milestone-counts">284 kanji · 1,341 words</span></div>'
            '<strong>~64% of kanji occurrences</strong> in anime subtitles (most shows 58–69%) — a good point to try slice-of-life with Japanese subtitles.</div>'

            '<div class="kwk-milestone kwk-ms-t2">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t2">L11–20</span> うっすら · Everyday Dialogue</span><span class="kwk-milestone-counts">635 kanji · 2,533 words</span></div>'
            '<strong>~82% of kanji occurrences</strong> in anime subtitles (most shows 76–85%) — everyday dialogue needs far fewer lookups.</div>'

            '<div class="kwk-milestone kwk-ms-t3">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t3">L21–30</span> すっきり · Mainstream Anime</span><span class="kwk-milestone-counts">1,015 kanji · 3,686 words</span></div>'
            '<strong>~91% of kanji occurrences</strong> in anime subtitles (most shows 87–94%) — comfortable subtitle reading with light lookups.</div>'

            '<div class="kwk-milestone kwk-ms-t4">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t4">L31–40</span> はっきり · Plot-Heavy &amp; Immersion</span><span class="kwk-milestone-counts">1,398 kanji · 4,815 words</span></div>'
            '<strong>~96% of kanji occurrences</strong> in anime subtitles (most shows 94–98%) — more kanji than <em>Frieren</em> (1,361) and <em>Death Note</em> (1,387) each use, plus common non-Jōyō kanji (嘘・嬉・噂・覗・繋・喋).</div>'

            '<div class="kwk-milestone kwk-ms-t5">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t5">L41–50</span> くっきり · Visual Novels &amp; Light Novels</span><span class="kwk-milestone-counts">1,794 kanji · 5,937 words</span></div>'
            '<strong>~98% of kanji occurrences</strong> in anime subtitles (most shows 96–99%) — more kanji than <em>Jujutsu Kaisen</em> (1,411) and <em>Re:Zero</em> S1 (1,467) each use.</div>'

            '<div class="kwk-milestone kwk-ms-t6">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t6">L51–60</span> ばっちり · Full Literacy</span><span class="kwk-milestone-counts">2,227 kanji · 6,970 words</span></div>'
            '<strong>~99% of kanji occurrences</strong> in anime subtitles (most shows 97–100%) and 100% of Jōyō kanji — more kanji than <em>Steins;Gate</em> (2,116) and <em>Clannad</em> (2,222) use.</div>'

            '<div class="kwk-intro-tip">After <strong>every level (L01–L60)</strong>, a completion card tracks how long the level took, compares against your target finish date, and shows what you can understand now. Press <strong>Suspend (@)</strong> or <strong>Easy</strong> to begin Level 01!</div>'
        ),
    },
]

_STAGE_META = [
    (10, 1, "ぼんやり", "Foundations"),
    (20, 2, "うっすら", "Everyday Dialogue"),
    (30, 3, "すっきり", "Mainstream Anime"),
    (40, 4, "はっきり", "Plot-Heavy & Immersion"),
    (50, 5, "くっきり", "Visual Novels & Light Novels"),
    (60, 6, "ばっちり", "Full Literacy"),
]

# Measured over the subtitles of 3,047 episodes of anime: (kanji learned, % of all the kanji in them)
_ANIME_COV_ANCHORS = [
    (0, 0.0), (24, 18.0), (50, 28.5), (75, 34.9), (132, 45.8),
    (284, 64.0), (458, 74.3), (635, 81.7), (825, 87.0), (1015, 90.9),
    (1208, 94.0), (1398, 95.7), (1595, 97.3), (1794, 98.0), (2000, 98.5),
    (2227, 98.6),
]

_LANDMARK_MEDIA_NOTES = {
    1: "<strong>~18% of kanji occurrences</strong> in anime subtitles (most shows 14–22%) — core words like 人, 見る, 言う, 何, 思う, and 行く.",
    2: "<strong>~29% of kanji occurrences</strong> in anime subtitles (most shows 24–32%). Basic actions and everyday expressions are clicking into place.",
    3: "<strong>~35% of kanji occurrences</strong> in anime subtitles (most shows 30–39%) — 時 and 持 are in place, and their lookalike 待 comes next.",
    5: "<strong>~46% of kanji occurrences</strong> in anime subtitles (most shows 41–51%).",
    10: "<strong>~64% of kanji occurrences</strong> in anime subtitles (most shows 58–69%). A good point to try slice-of-life episodes with Japanese subtitles + Yomitan.",
    15: "<strong>~74% of kanji occurrences</strong> in anime subtitles (most shows 68–79%) — simple manga and slice-of-life subtitles need far fewer lookups now.",
    20: "<strong>~82% of kanji occurrences</strong> in anime subtitles (most shows 76–85%) — everyday dialogue is getting easier to read.",
    25: "<strong>~87% of kanji occurrences</strong> in anime subtitles (most shows 83–91%) — conversations across school romance and shōnen series feel noticeably smoother.",
    30: "<strong>Halfway to Level 60!</strong> <strong>~91% of kanji occurrences</strong> in anime subtitles (most shows 87–94%).",
    35: "<strong>~94% of kanji occurrences</strong> in anime subtitles (most shows 92–97%) — more kanji than <em>K-On!</em> S1 (860), <em>Chainsaw Man</em> (951) and <em>Bocchi the Rock!</em> (1,094) each use.",
    40: "<strong>~96% of kanji occurrences</strong> in anime subtitles (most shows 94–98%) — more kanji than <em>Attack on Titan</em> (1,277), <em>Clannad</em> (1,301), <em>Toradora!</em> (1,318), <em>Frieren</em> (1,361) and <em>Death Note</em> (1,387) each use, plus common non-Jōyō kanji (嘘・嬉・噂・覗・繋・喋).",
    45: "<strong>~97% of kanji occurrences</strong> in anime subtitles (most shows 96–99%) — more kanji than <em>Jujutsu Kaisen</em> (1,411) and <em>Re:Zero</em> S1 (1,467) each use.",
    50: "<strong>~98% of kanji occurrences</strong> in anime subtitles (most shows 96–99%). Only 10 levels left!",
    55: "<strong>~99% of kanji occurrences</strong> in anime subtitles (most shows 97–100%) — the last Jōyō kanji are the rarest.",
}


def _stage_for_level(level: int) -> tuple[int, str, str]:
    for max_lvl, tier, jp, en in _STAGE_META:
        if level <= max_lvl:
            return tier, jp, en
    return 6, "ばっちり", "Full Literacy"


def _estimate_anime_coverage(cum_kanji: int) -> float:
    for (x0, y0), (x1, y1) in zip(_ANIME_COV_ANCHORS, _ANIME_COV_ANCHORS[1:]):
        if x0 <= cum_kanji <= x1:
            t = (cum_kanji - x0) / (x1 - x0)
            return y0 + t * (y1 - y0)
    return _ANIME_COV_ANCHORS[-1][1]


def build_level_milestone_card(
    level: int,
    lvl_kanji: list[str],
    lvl_vocab_count: int,
    cum_kanji: int,
    cum_vocab: int,
    rem_study_cards: int,
    next_kanji: list[str],
) -> dict:
    """Build a clean, motivating Level Complete card for any Level 1..59."""
    tier, stage_jp, stage_en = _stage_for_level(level)
    next_tier, next_jp, _ = _stage_for_level(level + 1)
    stage_changed = next_tier != tier
    cov_pct = _estimate_anime_coverage(cum_kanji)
    prog_pct = (cum_kanji / 2227.0) * 100.0
    pad = f"{level:02d}"
    next_pad = f"{level + 1:02d}"

    sample_chips = "".join(f'<span class="kwk-lvl-kchip">{k}</span>' for k in lvl_kanji[:8])
    next_preview = "・".join(next_kanji[:6]) if next_kanji else ""

    if stage_changed:
        front_jp = f"{stage_jp} &rarr; {next_jp}"
        front_strip = (
            f'<div class="kwk-res-strip">'
            f'<span class="kwk-res-pill kwk-res-t{tier}">L{pad} CLEAR</span>'
            f'<span class="kwk-res-arrow">&rarr;</span>'
            f'<span class="kwk-res-pill kwk-res-t{next_tier}">L{next_pad} {next_jp}</span>'
            f'</div>'
        )
        title = f"Congrats! Level {pad} Complete — Entering {next_jp}"
    else:
        front_jp = f"Level {pad} Clear"
        front_strip = (
            f'<div class="kwk-res-strip">'
            f'<span class="kwk-res-pill kwk-res-t{tier}">{stage_jp} · {cum_kanji:,} / 2,227 KANJI</span>'
            f'</div>'
        )
        title = f"Congrats! Level {pad} Complete"

    landmark_note = _LANDMARK_MEDIA_NOTES.get(level)
    if landmark_note:
        cov_body = landmark_note
    else:
        cov_body = (
            f"You now recognize roughly <strong>~{cov_pct:.1f}% of kanji occurrences</strong> in everyday anime subtitles "
            f"(<strong>{cum_kanji:,} kanji</strong> and <strong>{cum_vocab:,} words</strong> total across <em>{stage_jp} · {stage_en}</em>)."
        )

    front_html = (
        f'<div class="kwk-intro-jp">{front_jp}</div>'
        f'{front_strip}'
        f'<div class="kwk-intro-sub">+{len(lvl_kanji)} kanji &amp; +{lvl_vocab_count} vocab unlocked · ~{cov_pct:.1f}% anime kanji coverage.<br>'
        f'Tap <strong>Show Answer</strong> to check your level time &amp; progress.</div>'
    )

    back_html = (
        '<div id="kwk-confetti-stage" class="kwk-confetti-stage" data-burst="mini"></div>'
        f'<div id="kwk-lvl-tracker" class="kwk-time-box" data-lvl="{level}" data-rem="{rem_study_cards}"></div>'
        '<div class="kwk-prog-wrap">'
        f'<div class="kwk-prog-labels"><span>Level {pad} / 60 ({prog_pct:.1f}%)</span><span>~{cov_pct:.1f}% anime kanji</span></div>'
        f'<div class="kwk-prog-bar"><div class="kwk-prog-fill" style="width:{prog_pct:.1f}%"></div></div>'
        '</div>'
        f'<div class="kwk-milestone kwk-ms-t{next_tier if stage_changed else tier}">'
        f'<div class="kwk-milestone-head"><span class="kwk-milestone-lvl">What You Can Understand Now</span>'
        f'<span class="kwk-milestone-counts">{cum_kanji:,} kanji · {cum_vocab:,} words</span></div>'
        f'{cov_body}</div>'
        '<div class="kwk-milestone" style="text-align:center">'
        f'<div class="kwk-milestone-counts" style="margin-bottom:4px">Highlights from Level {pad} (+{len(lvl_kanji)} kanji · +{lvl_vocab_count} words)</div>'
        f'<div class="kwk-lvl-kanji-row">{sample_chips}</div>'
        '</div>'
        + (
            f'<div class="kwk-intro-tip"><strong>Up next — Level {next_pad} ({next_jp}):</strong> {next_preview}… '
            f'Suspend this card (<code>@</code>) or press <strong>Easy</strong> to continue!</div>'
            if next_preview
            else ""
        )
    )

    return {
        "after_level": level,
        "Step": f"LEVEL {pad} COMPLETE",
        "Title": title,
        "FrontHtml": front_html,
        "BackHtml": back_html,
    }


# Level 60 Completion Card (very last card in the entire deck, after Level 60!)
KUKKIRI_FINALE_CARD = {
    "Step": "LEVEL 60 COMPLETE ★",
    "Title": "Congrats! Kukkiri Complete — All 60 Levels",
    "FrontHtml": (
        '<div class="kwk-intro-jp">ばっちり</div>'
        '<div class="kwk-res-strip"><span class="kwk-res-pill kwk-res-t6">2,227 KANJI · 6,970 WORDS</span></div>'
        '<div class="kwk-intro-sub">All 2,136 Jōyō kanji + 91 immersion kanji complete.<br>'
        'Tap <strong>Show Answer</strong> to view your total time and Level 60 reading list.</div>'
    ),
    "BackHtml": (
        '<div id="kwk-confetti-stage" class="kwk-confetti-stage" data-burst="full"></div>'
        '<div class="kwk-cert">'
        '<div class="kwk-cert-kicker">卒業証書 · Level 60 Completion</div>'
        '<div class="kwk-cert-title">くっきり全60レベル修了</div>'
        '<div id="kwk-lvl-tracker" class="kwk-time-box" data-lvl="60" data-rem="0"></div>'
        '<div class="kwk-intro-sub" style="margin-bottom:12px">'
        'You have completed <strong>2,227 kanji</strong> (100% of Jōyō + 91 immersion kanji) and <strong>6,970 vocabulary words</strong>.</div>'
        '<div class="kwk-milestone kwk-ms-t5" style="text-align:left">'
        '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl">Anime (~99% kanji coverage)</span></div>'
        '<em>Death Note</em> (1,387) · <em>Frieren</em> (1,361) · <em>Attack on Titan</em> (1,277) · <em>Jujutsu Kaisen</em> (1,411) · <em>Re:Zero</em> (1,467) · <em>Naruto</em> · <em>Spy × Family</em> · <em>Toradora!</em> · <em>Bocchi the Rock!</em> · <em>Chainsaw Man</em></div>'
        '<div class="kwk-milestone kwk-ms-t6" style="text-align:left">'
        '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl">Visual Novels, Light Novels &amp; General Media</span></div>'
        '<em>Clannad</em> VN (2,222) · <em>Steins;Gate</em> VN (2,116) · <em>Bakemonogatari</em> Vol. 1 (1,969) · JRPGs and general fiction.</div>'
        '<div class="kwk-hanko">くっきり済</div>'
        '<div class="kwk-fun-actions">'
        '<button type="button" class="kwk-fun-btn" id="kwk-confetti-btn">🌸 Celebrate</button>'
        '</div>'
        '</div>'
        '<div class="kwk-intro-tip">おめでとうございます！ Pick up a raw anime, manga, or visual novel you have been waiting to enjoy.</div>'
    ),
}
