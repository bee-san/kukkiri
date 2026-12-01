"""
Card templates, CSS, and JS for the `kiku_typed_kanji` sibling notetype.
Matches Bee's `kiku_typed` Valentine/Pink aesthetic, fonts, and `__tmwKana` romaji typer,
while adding Kani-inspired anti-kanji-blindness features:
  - Card 1: Kanji Meaning (typed English + typo tolerance + Lookalike Trap detection)
  - Card 2: Kanji Reading (typed romaji/kana + multi-reading + Lookalike Trap detection)
  - Card 3: Twin Picker (conditional on HasTwins, pre-suspended by default for trouble kanji)
  - Back: Component breakdown, Visual Twin Component-Diff cards, inline "Drill Twins" quiz,
          real-world reading % badges, and deck anchor words.
"""

KIKU_TYPED_KANJI_MODEL_NAME = "kukkiri_kanji"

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
  var TOTAL_STUDY_CARDS = 11397; // 4,454 Kanji cards + 6,943 Vocab cards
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
    var vocabPerDay = Math.max(1, Math.round((newPerDay * 6943) / TOTAL_STUDY_CARDS));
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
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  border-radius: 18px;
  padding: 26px 22px;
  text-align: center;
  position: relative;
  overflow: hidden;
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
.kwk-intro-cta { text-align: center; margin-top: 14px; font-size: 13px; color: var(--kwk-muted); }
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
            '<li><strong>What you will learn:</strong> <strong>2,227 kanji</strong> (all 2,136 Jōyō + 91 high-frequency immersion kanji like 嘘・嬉・噂・覗・繋) paired with <strong>6,943 modern vocabulary words</strong> (<strong>11,397 study cards</strong> across <strong>60 levels</strong>).</li>'
            '<li><strong>How it is ordered:</strong> Strict <strong>mini-waves of 4 kanji &rarr; their unlocked real words</strong>, frequency-first (Jiten + Manabi + JPDB). You will <strong>never</strong> see a vocab word containing a kanji you have not studied yet.</li>'
            '<li><strong>Recommended Anki Deck Options:</strong>'
            '<div class="kwk-intro-grid">'
            '<div class="kwk-intro-tile"><strong>Gather Order</strong>Ascending position (keeps Kanji before Vocab)</div>'
            '<div class="kwk-intro-tile"><strong>Sibling Burying</strong>Bury new &amp; review siblings: ON</div>'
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
            '<span class="kwk-badge kwk-badge-vocab">kiku_typed VOCAB</span>'
            '</div>'
            '<div class="kwk-intro-sub" style="margin-top:14px">Every card is typed — color pills tell you instantly whether to type English or Kana.</div>'
        ),
        "BackHtml": (
            '<ul class="kwk-intro-list">'
            '<li><span class="kwk-badge kwk-badge-meaning">KANJI MEANING</span> Type the <strong>English meaning</strong>. Common synonyms and small typos are accepted automatically.</li>'
            '<li><span class="kwk-badge kwk-badge-reading">KANJI READING</span> Type any major <strong>reading</strong> in romaji or kana (auto-converts to hiragana). The back shows real-world ON/KUN usage percentages.</li>'
            '<li><span class="kwk-badge kwk-badge-vocab">kiku_typed VOCAB</span> Uses your exact <code>kiku_typed</code> notetype — type the word reading to lock the kanji into real Japanese vocabulary.</li>'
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
            '<div class="kwk-intro-sub">How 2,227 frequency-ordered kanji and 6,943 words translate into real anime, manga, and visual novel coverage.</div>'
        ),
        "BackHtml": (
            '<div class="kwk-milestone kwk-ms-t1">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t1">L01</span> After Level 1</span><span class="kwk-milestone-counts">38 kanji · 138 words</span></div>'
            '<strong>~20–25% of kanji occurrences</strong> in everyday anime subtitles (<em>Naruto</em>, <em>K-On!</em>, <em>Spy × Family</em>) — core words like 人, 見る, 言う, 時間, 自分, and 大切.</div>'

            '<div class="kwk-milestone kwk-ms-t1">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t1">L01–10</span> ぼんやり · Foundations</span><span class="kwk-milestone-counts">372 kanji · 1,316 words</span></div>'
            '<strong>~65% kanji coverage</strong> in slice-of-life (<em>Yotsuba&amp;!</em>, <em>K-On!</em>, <em>Shirokuma Cafe</em>) and <strong>~55–60%</strong> in shōnen like <em>Naruto</em> and <em>Spy × Family</em>.</div>'

            '<div class="kwk-milestone kwk-ms-t2">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t2">L11–20</span> うっすら · Everyday Dialogue</span><span class="kwk-milestone-counts">743 kanji · 2,496 words</span></div>'
            '<strong>~80–85%</strong> in casual &amp; school anime (<em>K-On!</em>, <em>Chainsaw Man</em>, <em>Bocchi the Rock!</em>) and <strong>~75–80%</strong> in <em>Naruto</em> &amp; <em>Spy × Family</em>.</div>'

            '<div class="kwk-milestone kwk-ms-t3">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t3">L21–30</span> すっきり · Mainstream Anime</span><span class="kwk-milestone-counts">1,114 kanji · 3,612 words</span></div>'
            '<strong>~88–92%</strong> across mainstream anime (<em>Spy × Family</em>, <em>Toradora!</em>, <em>Attack on Titan</em>, <em>Naruto</em>, <em>Clannad</em>) — comfortable subtitle reading with light lookups.</div>'

            '<div class="kwk-milestone kwk-ms-t4">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t4">L31–40</span> はっきり · Plot-Heavy &amp; Immersion</span><span class="kwk-milestone-counts">1,485 kanji · 4,725 words</span></div>'
            '<strong>~94–96%</strong> in anime &amp; <strong>~85%</strong> in VNs/light novels — passing the unique kanji totals of <em>Death Note</em> (1,387), <em>Frieren</em> (1,361), <em>Jujutsu Kaisen</em> (1,411), and <em>Re:Zero</em> (1,467), plus common non-Jōyō kanji (嘘・嬉・噂・覗・繋・喋).</div>'

            '<div class="kwk-milestone kwk-ms-t5">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t5">L41–50</span> くっきり · Visual Novels &amp; Light Novels</span><span class="kwk-milestone-counts">1,856 kanji · 5,836 words</span></div>'
            '<strong>~97–98%</strong> in anime, manga &amp; JRPGs and <strong>~92%+</strong> in dense visual novels (<em>Clannad</em>, <em>Steins;Gate</em>, <em>Persona</em>).</div>'

            '<div class="kwk-milestone kwk-ms-t6">'
            '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl"><span class="kwk-res-pill kwk-res-t6">L51–60</span> ばっちり · Full Literacy</span><span class="kwk-milestone-counts">2,227 kanji · 6,943 words</span></div>'
            '<strong>100% of Jōyō kanji + ~98–99%+ anime coverage &amp; ~95–98%+ VN/LN coverage</strong> — ready for <em>Steins;Gate</em>, <em>Clannad</em>, <em>Bakemonogatari</em>, novels, and news.</div>'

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

_ANIME_COV_ANCHORS = [
    (0, 0.0), (38, 22.0), (100, 38.0), (186, 48.0), (372, 65.0),
    (557, 74.0), (743, 82.0), (930, 87.0), (1114, 91.0), (1300, 93.5),
    (1485, 95.5), (1670, 97.0), (1856, 98.0), (2040, 98.8), (2227, 99.4),
]

_LANDMARK_MEDIA_NOTES = {
    1: "Your first 38 kanji already cover roughly <strong>20–25% of kanji occurrences</strong> in everyday anime subtitles like <em>Naruto</em>, <em>K-On!</em>, and <em>Spy × Family</em> — core words like 人, 見る, 言う, 時間, 自分, and 大切.",
    2: "About <strong>~30–32%</strong> of kanji occurrences in casual anime dialogue. Basic actions, directions, and everyday time expressions are clicking into place.",
    3: "Nearly <strong>~40%</strong> of kanji occurrences in slice-of-life dialogue — including key visual-twin sets like 時・持・待 now cleanly separated.",
    5: "<strong>~45–50% of kanji occurrences</strong> in slice-of-life (<em>Yotsuba&amp;!</em>, <em>Chi's Sweet Home</em>, <em>K-On!</em>) and <strong>~40%</strong> in shōnen like <em>Naruto</em> and <em>Chainsaw Man</em>.",
    10: "<strong>~65% of kanji occurrences</strong> in slice-of-life anime &amp; manga (<em>Yotsuba&amp;!</em>, <em>K-On!</em>, <em>Shirokuma Cafe</em>) and <strong>~55–60%</strong> in <em>Naruto</em> &amp; <em>Spy × Family</em>. Great point to try slice-of-life episodes with Japanese subtitles + Yomitan.",
    15: "<strong>~74%</strong> across everyday anime dialogue — simple manga bubbles and slice-of-life subtitles need far fewer lookups now.",
    20: "<strong>~80–85% of kanji occurrences</strong> in slice-of-life &amp; school anime (<em>K-On!</em> S1 uses 860 unique kanji, <em>Chainsaw Man</em> 951, <em>Bocchi the Rock!</em> 1,094) and <strong>~75–80%</strong> in <em>Naruto</em> &amp; <em>Spy × Family</em>.",
    25: "<strong>~87%</strong> in mainstream anime — everyday conversations across school romance and shōnen series feel noticeably smoother.",
    30: "<strong>Halfway to Level 60!</strong> <strong>~88–92% of kanji occurrences</strong> across mainstream anime (<em>Naruto</em>, <em>Spy × Family</em>, <em>Toradora!</em>, <em>Attack on Titan</em>, <em>Clannad</em>) and <strong>~75%</strong> in visual novels.",
    35: "<strong>~93–94%</strong> in mainstream anime — surpassing the unique kanji counts of <em>Attack on Titan</em> (1,277), <em>Clannad</em> anime (1,301), and <em>Toradora!</em> (1,318).",
    40: "<strong>~94–96%</strong> in anime &amp; <strong>~85%</strong> in VNs/light novels — surpassing <em>Death Note</em> (1,387), <em>Frieren</em> (1,361), <em>Jujutsu Kaisen</em> (1,411), and <em>Re:Zero</em> S1 (1,467), plus common non-Jōyō kanji (嘘・嬉・噂・覗・繋・喋).",
    45: "<strong>~97%</strong> in anime &amp; manga and <strong>~89%</strong> in visual novels — light novels and JRPG stories read steadily with occasional dictionary taps.",
    50: "<strong>~97–98%</strong> across anime, manga, JRPGs &amp; light novels, and <strong>~92%+</strong> in dense visual novels like <em>Clannad</em>, <em>Steins;Gate</em>, and <em>Persona</em>. Only 10 levels left!",
    55: "<strong>~99%</strong> in anime &amp; <strong>~95%+</strong> in dense novels and VNs — wrapping up the rarest remaining Jōyō kanji for full literacy.",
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
    return 99.4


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
        '<div class="kwk-res-strip"><span class="kwk-res-pill kwk-res-t6">2,227 KANJI · 6,943 WORDS</span></div>'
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
        'You have completed <strong>2,227 kanji</strong> (100% of Jōyō + 91 immersion kanji) and <strong>6,943 vocabulary words</strong>.</div>'
        '<div class="kwk-milestone kwk-ms-t5" style="text-align:left">'
        '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl">Anime (98–99%+ kanji coverage)</span></div>'
        '<em>Death Note</em> (1,387) · <em>Frieren</em> (1,361) · <em>Attack on Titan</em> (1,277) · <em>Jujutsu Kaisen</em> (1,411) · <em>Re:Zero</em> (1,467) · <em>Naruto</em> · <em>Spy × Family</em> · <em>Toradora!</em> · <em>Bocchi the Rock!</em> · <em>Chainsaw Man</em></div>'
        '<div class="kwk-milestone kwk-ms-t6" style="text-align:left">'
        '<div class="kwk-milestone-head"><span class="kwk-milestone-lvl">Visual Novels, Light Novels &amp; General Media (95–98%+)</span></div>'
        '<em>Clannad</em> VN (2,222) · <em>Steins;Gate</em> VN (2,116) · <em>Bakemonogatari</em> Vol. 1 (1,969) · JRPGs, Japanese newspapers, and general fiction without kanji slowing you down.</div>'
        '<div class="kwk-hanko">くっきり済</div>'
        '<div class="kwk-fun-actions">'
        '<button type="button" class="kwk-fun-btn" id="kwk-confetti-btn">🌸 Celebrate</button>'
        '</div>'
        '</div>'
        '<div class="kwk-intro-tip">おめでとうございます！ Pick up a raw anime, manga, or visual novel you have been waiting to enjoy.</div>'
    ),
}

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
]

# Shared romaji <-> kana engine (identical behavior to kiku_typed's __tmwKana + __ktRomaji)
SHARED_KANA_JS = r"""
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
      shi: "し", chi: "ち", tsu: "つ", fu: "ふ", ji: "じ", wo: "を",
      fa: "ふぁ", fi: "ふぃ", fe: "ふぇ", fo: "ふぉ", she: "しぇ", che: "ちぇ", je: "じぇ",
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
})();
"""

# Shared grading, twin-diff rendering, and inline "Drill Twins" helper library
SHARED_KWK_CORE_JS = r"""
(function () {
  if (window.__kwk) return;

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

  function normMeaning(s) {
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

  function readJson(id, fallback) {
    var el = document.getElementById(id);
    if (!el) return fallback;
    try {
      var txt = (el.textContent || "").trim();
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

  // Grade a Kanji Meaning answer with Lookalike Trap detection BEFORE fuzzy forgiveness
  function gradeMeaning(typedRaw, acceptedMeanings, acceptedReadings, confusables) {
    if (typedRaw === null) return { status: "preview" };
    if (!String(typedRaw || "").trim()) return { status: "none", typed: typedRaw };
    var nt = normMeaning(typedRaw);
    if (!nt) {
      // Non-Latin input (e.g. kana typed directly on a Meaning card!)
      var asKanaOnly = normReading(typedRaw);
      if (asKanaOnly && acceptedReadings.indexOf(asKanaOnly) >= 0) {
        return { status: "wrong_mode", typed: typedRaw, kana: asKanaOnly };
      }
      return { status: "bad", typed: typedRaw };
    }

    var accList = [];
    for (var i = 0; i < acceptedMeanings.length; i++) {
      var nm = normMeaning(acceptedMeanings[i]);
      if (nm) accList.push({ raw: acceptedMeanings[i], norm: nm, idx: i });
    }

    // 1. Exact meaning match
    for (var a = 0; a < accList.length; a++) {
      if (nt === accList[a].norm) {
        return { status: "good", typed: typedRaw, matchIdx: accList[a].idx, matched: accList[a].raw, fuzzy: false };
      }
    }

    // 2. Lookalike Trap check (exact match on any visual twin's meaning!)
    // Checked BEFORE fuzzy match so e.g. typing a twin's close word never gets forgiven!
    for (var c = 0; c < confusables.length; c++) {
      var tw = confusables[c];
      var twMs = [tw.kw].concat(tw.ms || []);
      for (var m = 0; m < twMs.length; m++) {
        var ntm = normMeaning(twMs[m]);
        if (ntm && nt === ntm) {
          return { status: "trap", typed: typedRaw, twin: tw, trapKind: "meaning" };
        }
      }
    }

    // 3. Typo forgiveness (Damerau-Levenshtein)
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

    // 4. Fuzzy Lookalike Trap check (distance 1 on twin's keyword >= 5 chars)
    for (var c2 = 0; c2 < confusables.length; c2++) {
      var tw2 = confusables[c2];
      var nkw = normMeaning(tw2.kw);
      if (nkw.length >= 5 && editDist(nt, nkw) <= 1) {
        return { status: "trap", typed: typedRaw, twin: tw2, trapKind: "meaning" };
      }
    }

    // 5. Wrong-mode notice: did user type a valid READING instead of meaning?
    var asKana = normReading(typedRaw);
    if (asKana && acceptedReadings.indexOf(asKana) >= 0) {
      return { status: "wrong_mode", typed: typedRaw, kana: asKana };
    }

    return { status: "bad", typed: typedRaw };
  }

  // Grade a Kanji Reading answer with multi-reading + Lookalike Trap detection
  function gradeReading(typedRaw, acceptedReadings, acceptedMeanings, confusables, lastRawAscii) {
    if (typedRaw === null) return { status: "preview" };
    var nt = normReading(typedRaw);
    if (!nt) return { status: "none", typed: typedRaw };

    // 1. Accepted reading match
    var hit = acceptedReadings.indexOf(nt);
    if (hit >= 0) {
      return { status: "good", typed: nt, hitIdx: hit };
    }

    // 2. Lookalike Trap check (typed reading matches a visual twin's reading!)
    for (var c = 0; c < confusables.length; c++) {
      var tw = confusables[c];
      var twRs = [tw.r].concat(tw.rs || []);
      for (var r = 0; r < twRs.length; r++) {
        if (twRs[r] && nt === toHira(twRs[r])) {
          return { status: "trap", typed: nt, twin: tw, trapKind: "reading" };
        }
      }
    }

    // 3. Wrong-mode notice: did user type an English meaning into the reading box?
    var checkAscii = lastRawAscii || typedRaw;
    var nmCheck = normMeaning(checkAscii);
    if (nmCheck) {
      for (var m = 0; m < acceptedMeanings.length; m++) {
        if (nmCheck === normMeaning(acceptedMeanings[m])) {
          return { status: "wrong_mode", typed: checkAscii, expectedMode: "reading" };
        }
      }
    }

    return { status: "bad", typed: nt };
  }

  function renderCompChips(list, cls) {
    if (!list || !list.length) return "";
    var out = [];
    for (var i = 0; i < list.length; i++) {
      var g = list[i].glyph || list[i].g || "";
      var n = list[i].name || list[i].n || "";
      out.push(
        "<span class=\"kwk-chip " + (cls || "") + "\">" +
          "<span class=\"kwk-chip-g\">" + esc(g) + "</span>" +
          (n ? "<span class=\"kwk-chip-n\">" + esc(n) + "</span>" : "") +
        "</span>"
      );
    }
    return out.join("");
  }

  function renderTrapBanner(selfKanji, selfKw, selfComps, twin, trapKind, typed) {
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
      "<div class=\"kwk-trap-banner\">" +
        "<div class=\"kwk-trap-head\">⚡ Lookalike Trap!</div>" +
        "<div class=\"kwk-trap-sub\">You typed <strong>" + esc(typed) + "</strong> — that belongs to " +
          "<span class=\"kwk-trap-kanji\">" + esc(twin.k) + "</span> (" + esc(twin.kw) + " · " + esc(twin.r) + "), not " +
          "<span class=\"kwk-trap-kanji\">" + esc(selfKanji) + "</span> (" + esc(selfKw) + ")!</div>" +
        diffHtml +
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

      cards.push(
        "<div class=\"kwk-tw-card" + (isTrap ? " is-trapped" : "") + "\">" +
          "<div class=\"kwk-tw-top\">" +
            "<span class=\"kwk-tw-char\">" + esc(tw.k) + "</span>" +
            "<div class=\"kwk-tw-info\">" +
              "<div class=\"kwk-tw-kw\">" + esc(tw.kw) + "</div>" +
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
    if (btn && drillBox) {
      btn.addEventListener("click", function () {
        if (drillBox.style.display === "none") {
          drillBox.style.display = "block";
          btn.textContent = "✕ Close Drill";
          startInlineTwinDrill(drillBox, selfKanji, selfKw, selfReading, selfComps, list);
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

  function renderAnchorWords(container, words) {
    if (!container || !words || !words.length) return;
    var items = words.map(function (w) {
      return (
        "<div class=\"kwk-word-pill\">" +
          "<span class=\"kwk-word-expr\">" + esc(w.expr) + "</span>" +
          "<span class=\"kwk-word-rdg\">" + esc(w.rdg) + "</span>" +
          "<span class=\"kwk-word-def\">" + esc(w.def) + "</span>" +
        "</div>"
      );
    }).join("");
    container.innerHTML =
      "<div class=\"kwk-sec-head\"><span class=\"kwk-sec-title\">Anchor Words in Deck</span></div>" +
      "<div class=\"kwk-word-list\">" + items + "</div>";
  }

  function renderReadingsRow(container, displayReadings, hitReading) {
    if (!container || !displayReadings || !displayReadings.length) return;
    var pills = displayReadings.map(function (r) {
      var isHit = hitReading && toHira(r.reading) === toHira(hitReading);
      var rom = window.__ktRomaji ? window.__ktRomaji(r.reading) : "";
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
    if (typeof document === "undefined") return;
    var els = document.querySelectorAll(".kwk-lvl[data-lvl]");
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      var raw = (el.getAttribute("data-lvl") || "").trim();
      var n = parseInt(raw, 10) || 1;
      var pad = (n < 10 ? "0" : "") + n;
      var r = getVisionRealm(n);
      el.classList.add("kwk-lvl-t" + r.tier);
      if (r.max) {
        el.classList.add("kwk-lvl-max");
        el.textContent = "L" + pad + " · " + r.jp + " ★";
      } else {
        el.textContent = "L" + pad + " · " + r.jp;
      }
    }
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
    renderTrapBanner: renderTrapBanner,
    renderConfusablesSection: renderConfusablesSection,
    renderAnchorWords: renderAnchorWords,
    renderReadingsRow: renderReadingsRow,
    getVisionRealm: getVisionRealm,
    decorateLevelBadges: decorateLevelBadges,
    shuffle: shuffle
  };
})();
"""

SHARED_LVL_DECORATE_JS = r"""
(function () {
  var els = document.querySelectorAll(".kwk-lvl[data-lvl]");
  for (var i = 0; i < els.length; i++) {
    var el = els[i];
    var n = parseInt((el.getAttribute("data-lvl") || "").trim(), 10) || 1;
    var pad = (n < 10 ? "0" : "") + n;
    var t = n <= 10 ? [1, "ぼんやり"]
      : n <= 20 ? [2, "うっすら"]
      : n <= 30 ? [3, "すっきり"]
      : n <= 40 ? [4, "はっきり"]
      : n <= 50 ? [5, "くっきり"]
      : [6, "ばっちり"];
    el.classList.add("kwk-lvl-t" + t[0]);
    if (n >= 60) {
      el.classList.add("kwk-lvl-max");
      el.textContent = "L" + pad + " · " + t[1] + " ★";
    } else {
      el.textContent = "L" + pad + " · " + t[1];
    }
  }
})();
"""

# ---------------------------------------------------------------------------
# Card 1: Kanji Meaning (Typed English)
# ---------------------------------------------------------------------------
MEANING_FRONT = (
    """<!-- kiku_typed_kanji: Card 1 - Kanji Meaning (Typed English) -->
<div class="kwk-wrap kwk-mode-meaning" data-side="front">
  <div class="kwk-topbar">
    <span class="kwk-lvl" data-lvl="{{Level}}">LEVEL {{Level}}</span>
    <span class="kwk-badge kwk-badge-meaning">KANJI MEANING</span>
    {{#HasTwins}}<span class="kwk-twin-alert" title="Has visually similar twins — inspect radicals carefully">⚠ twins</span>{{/HasTwins}}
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
    + r"""
(function () {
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
  setTimeout(function () { try { input.focus(); } catch (e) {} }, 40);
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

  <div class="kwk-card-sec" id="kwk-comp-sec" style="display:none">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Components</span></div>
    <div class="kwk-comp-row" id="kwk-comp-row"></div>
  </div>

  <div class="kwk-card-sec">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Readings (real-world usage)</span></div>
    <div class="kwk-rdg-row" id="kwk-rdg-row"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-twins-sec" style="display:none"></div>
  <div class="kwk-card-sec" id="kwk-words-sec" style="display:none"></div>
</div>

<script type="application/json" id="kwk-j-readings">{{ReadingsJson}}</script>
<script type="application/json" id="kwk-j-comps">{{ComponentsJson}}</script>
<script type="application/json" id="kwk-j-twins">{{ConfusablesJson}}</script>
<script type="application/json" id="kwk-j-words">{{AnchorWordsJson}}</script>
<div style="display:none" id="kwk-d-kanji">{{Kanji}}</div>
<div style="display:none" id="kwk-d-kw">{{Keyword}}</div>
<div style="display:none" id="kwk-d-accm">{{AcceptedMeanings}}</div>
<div style="display:none" id="kwk-d-accr">{{AcceptedReadings}}</div>
<div style="display:none" id="kwk-d-pr">{{PrimaryReading}}</div>

<script>
"""
    + SHARED_KANA_JS
    + "\n"
    + SHARED_KWK_CORE_JS
    + r"""
(function () {
  var K = window.__kwk;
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

  if (vBox) {
    if (res.status === "good") {
      var note = res.fuzzy ? " <span class=\"kwk-v-sub\">(typo forgiven: " + K.esc(res.typed) + ")</span>" : "";
      vBox.innerHTML = "<div class=\"tmw-verdict good\"><span class=\"tmw-mark\">✓</span>" + K.esc(res.matched) + note + "</div>";
    } else if (res.status === "trap") {
      trappedK = res.twin.k;
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span><s>" + K.esc(res.typed) + "</s></div>";
      if (trapSlot) trapSlot.innerHTML = K.renderTrapBanner(kanji, kw, comps, res.twin, "meaning", res.typed);
    } else if (res.status === "wrong_mode") {
      vBox.innerHTML = "<div class=\"tmw-verdict info\">ℹ Typed reading (" + K.esc(res.kana) + ") — this card asks for MEANING</div>";
    } else if (res.status === "none") {
      vBox.innerHTML = "<div class=\"tmw-verdict none\">No answer</div>";
    } else if (res.status === "bad") {
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span><s>" + K.esc(res.typed) + "</s></div>";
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

  if (comps.length) {
    document.getElementById("kwk-comp-sec").style.display = "block";
    document.getElementById("kwk-comp-row").innerHTML = K.renderCompChips(comps, "kwk-chip-base");
  }
  K.renderReadingsRow(document.getElementById("kwk-rdg-row"), rdgs, null);

  if (twins.length) {
    var twSec = document.getElementById("kwk-twins-sec");
    twSec.style.display = "block";
    K.renderConfusablesSection(twSec, kanji, kw, pr, comps, twins, trappedK);
  }
  if (words.length) {
    var wSec = document.getElementById("kwk-words-sec");
    wSec.style.display = "block";
    K.renderAnchorWords(wSec, words);
  }
  K.decorateLevelBadges();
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
    <span class="kwk-lvl" data-lvl="{{Level}}">LEVEL {{Level}}</span>
    <span class="kwk-badge kwk-badge-reading">KANJI READING</span>
    {{#HasTwins}}<span class="kwk-twin-alert" title="Has visually similar twins — inspect radicals carefully">⚠ twins</span>{{/HasTwins}}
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
    + SHARED_KANA_JS
    + r"""
(function () {
  var convert = window.__tmwKana;
  window.__kwkLastRaw = "";

  var finalize = function () {
    var el = document.getElementById("typeans");
    if (el && el.tagName === "INPUT") el.value = convert(el.value, true);
  };
  if (!window.__kwkRdgBound) {
    window.__kwkRdgBound = true;
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" && ev.target && ev.target.id === "typeans" && !ev.isComposing) finalize();
    }, true);
    if (typeof window.getTypedAnswer === "function" && !window.getTypedAnswer.__tmw) {
      var orig = window.getTypedAnswer;
      window.getTypedAnswer = function () { finalize(); return orig.apply(this, arguments); };
      window.getTypedAnswer.__tmw = true;
    }
  }

  var input = document.getElementById("typeans");
  if (!input || input.tagName !== "INPUT" || input.__tmw) return;
  input.__tmw = true;
  input.setAttribute("placeholder", "romaji or かな");
  input.setAttribute("autocomplete", "off");
  input.setAttribute("autocapitalize", "off");
  input.setAttribute("spellcheck", "false");
  ["keydown", "keyup", "keypress"].forEach(function (evName) {
    input.addEventListener(evName, function (e) {
      if (e.key !== "Enter") e.stopPropagation();
    });
  });

  var composing = false;
  input.addEventListener("compositionstart", function () { composing = true; });
  input.addEventListener("compositionend", function () { composing = false; });
  input.addEventListener("input", function () {
    if (composing) return;
    // Track simple raw ASCII letters in case user accidentally types English meaning
    if (/^[a-zA-Z\s]+$/.test(input.value)) window.__kwkLastRaw = input.value;
    var val = input.value;
    var pos = input.selectionStart;
    if (pos == null) { input.value = convert(val, false); return; }
    var before = convert(val.slice(0, pos), false);
    var after = convert(val.slice(pos), false);
    var next = before + after;
    if (next !== val) {
      input.value = next;
      try { input.setSelectionRange(before.length, before.length); } catch (e) {}
    }
  });
  setTimeout(function () { try { input.focus(); } catch (e) {} }, 40);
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

  <div class="kwk-card-sec">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Accepted Readings (real-world usage)</span></div>
    <div class="kwk-rdg-row" id="kwk-rdg-row"></div>
    <div class="kwk-alts" id="kwk-extra-rdgs"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-comp-sec" style="display:none">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Components</span></div>
    <div class="kwk-comp-row" id="kwk-comp-row"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-twins-sec" style="display:none"></div>
  <div class="kwk-card-sec" id="kwk-words-sec" style="display:none"></div>
</div>

<script type="application/json" id="kwk-j-readings">{{ReadingsJson}}</script>
<script type="application/json" id="kwk-j-comps">{{ComponentsJson}}</script>
<script type="application/json" id="kwk-j-twins">{{ConfusablesJson}}</script>
<script type="application/json" id="kwk-j-words">{{AnchorWordsJson}}</script>
<div style="display:none" id="kwk-d-kanji">{{Kanji}}</div>
<div style="display:none" id="kwk-d-kw">{{Keyword}}</div>
<div style="display:none" id="kwk-d-accm">{{AcceptedMeanings}}</div>
<div style="display:none" id="kwk-d-accr">{{AcceptedReadings}}</div>
<div style="display:none" id="kwk-d-pr">{{PrimaryReading}}</div>

<script>
"""
    + SHARED_KANA_JS
    + "\n"
    + SHARED_KWK_CORE_JS
    + r"""
(function () {
  var K = window.__kwk;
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

  if (vBox) {
    if (res.status === "good") {
      hitRdg = res.typed;
      vBox.innerHTML = "<div class=\"tmw-verdict good\"><span class=\"tmw-mark\">✓</span>" + K.esc(res.typed) + "</div>";
    } else if (res.status === "trap") {
      trappedK = res.twin.k;
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span><s>" + K.esc(res.typed) + "</s></div>";
      if (trapSlot) trapSlot.innerHTML = K.renderTrapBanner(kanji, kw, comps, res.twin, "reading", res.typed);
    } else if (res.status === "wrong_mode") {
      vBox.innerHTML = "<div class=\"tmw-verdict info\">ℹ Typed meaning (" + K.esc(res.typed) + ") — this card asks for READING</div>";
    } else if (res.status === "none") {
      vBox.innerHTML = "<div class=\"tmw-verdict none\">No answer</div>";
    } else if (res.status === "bad") {
      vBox.innerHTML = "<div class=\"tmw-verdict bad\"><span class=\"tmw-mark\">✗</span><s>" + K.esc(res.typed) + "</s></div>";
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

  if (comps.length) {
    document.getElementById("kwk-comp-sec").style.display = "block";
    document.getElementById("kwk-comp-row").innerHTML = K.renderCompChips(comps, "kwk-chip-base");
  }
  if (twins.length) {
    var twSec = document.getElementById("kwk-twins-sec");
    twSec.style.display = "block";
    K.renderConfusablesSection(twSec, kanji, kw, pr, comps, twins, trappedK);
  }
  if (words.length) {
    var wSec = document.getElementById("kwk-words-sec");
    wSec.style.display = "block";
    K.renderAnchorWords(wSec, words);
  }
  K.decorateLevelBadges();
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
        var cHtml = comps.length ? " = " + K.renderCompChips(comps, "kwk-chip-base kwk-chip-sm") : "";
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
  </div>

  <div class="kwk-hero kwk-hero-back">
    <div class="kwk-kanji kwk-kanji-sm">{{Kanji}}</div>
    <div class="kwk-answer-col">
      <div class="kwk-primary-ans">{{Keyword}}</div>
      <div class="kwk-kw-sub">Reading: <strong>{{PrimaryReading}}</strong></div>
    </div>
  </div>

  <div class="kwk-card-sec" id="kwk-comp-sec" style="display:none">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Components</span></div>
    <div class="kwk-comp-row" id="kwk-comp-row"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-twins-sec" style="display:none"></div>
  <div class="kwk-card-sec" id="kwk-words-sec" style="display:none"></div>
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
    + SHARED_KWK_CORE_JS
    + r"""
(function () {
  var K = window.__kwk;
  var kanji = (document.getElementById("kwk-d-kanji").textContent || "").trim();
  var kw = (document.getElementById("kwk-d-kw").textContent || "").trim();
  var pr = (document.getElementById("kwk-d-pr").textContent || "").trim();
  var comps = K.readJson("kwk-j-comps", []);
  var twins = K.readJson("kwk-j-twins", []);
  var words = K.readJson("kwk-j-words", []);

  if (comps.length) {
    document.getElementById("kwk-comp-sec").style.display = "block";
    document.getElementById("kwk-comp-row").innerHTML = K.renderCompChips(comps, "kwk-chip-base");
  }
  if (twins.length) {
    var twSec = document.getElementById("kwk-twins-sec");
    twSec.style.display = "block";
    K.renderConfusablesSection(twSec, kanji, kw, pr, comps, twins, null);
  }
  if (words.length) {
    var wSec = document.getElementById("kwk-words-sec");
    wSec.style.display = "block";
    K.renderAnchorWords(wSec, words);
  }
  K.decorateLevelBadges();
})();
</script>
"""
)

# ---------------------------------------------------------------------------
# Styling (Kiku Valentine Pink + Clean Dark Mode)
# ---------------------------------------------------------------------------
KIKU_TYPED_KANJI_CSS = r"""@charset "UTF-8";
@font-face {
  font-family: "KikuMincho";
  src: url("_kiku_font_hina-mincho.woff2") format("woff2");
  font-display: swap;
}
@font-face {
  font-family: "KikuSans";
  src: url("_kiku_font_ibm-plex-sans-jp.woff2") format("woff2");
  font-display: swap;
}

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
  --kwk-font-sans: "KikuSans", "Inter", "SF Pro Display", "Hiragino Kaku Gothic ProN", "Noto Sans CJK JP", "Noto Sans JP", sans-serif;
  --kwk-font-serif: "Hiragino Mincho ProN", "Noto Serif CJK JP", "Noto Serif JP", "Yu Mincho", "KikuMincho", serif;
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

.kwk-twin-alert {
  font-size: 12px;
  font-weight: 700;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--kwk-warn-bg);
  border: 1px solid var(--kwk-warn-border);
  color: #b45309;
}
.nightMode .kwk-twin-alert, .night_mode .kwk-twin-alert { color: #fcd34d; }

.kwk-meta-top {
  font-size: 12px;
  color: var(--kwk-muted);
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
.kwk-trap-head {
  font-size: 15px;
  font-weight: 800;
  color: #b45309;
  margin-bottom: 4px;
}
.nightMode .kwk-trap-head, .night_mode .kwk-trap-head { color: #fbbf24; }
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
.kwk-drill-btn {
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
.kwk-pick-tile {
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
.kwk-pick-tile.is-correct { border-color: var(--kwk-good); background: rgba(46, 139, 87, 0.2); }
.kwk-pick-tile.is-wrong   { border-color: var(--kwk-bad);  background: rgba(192, 57, 43, 0.16); opacity: 0.65; }
.kwk-drill-fb { margin-top: 8px; min-height: 20px; font-size: 13px; font-weight: 700; }
.kwk-fb-ok  { color: var(--kwk-good); }
.kwk-fb-bad { color: var(--kwk-bad); }
.kwk-drill-done { font-weight: 700; color: var(--kwk-good); }
.kwk-drill-again { margin-left: 8px; border: 1px solid var(--kwk-border); background: var(--kwk-surface); color: var(--kwk-text); border-radius: 6px; padding: 2px 8px; cursor: pointer; }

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
  grid-template-columns: repeat(auto-fit, minmax(5.5rem, 1fr));
  gap: 12px;
  max-width: 26rem;
  margin: 0 auto 14px;
}
.kwk-picker-btn {
  font-family: var(--kwk-font-serif);
  font-size: 46px;
  padding: 14px 8px;
  border-radius: 14px;
  border: 2px solid var(--kwk-border);
  background: var(--kwk-card);
  color: var(--kwk-text);
  cursor: pointer;
}
.kwk-picker-btn:hover { border-color: var(--kwk-teal); }
.kwk-picker-btn.is-correct { border-color: var(--kwk-good); background: rgba(46, 139, 87, 0.22); }
.kwk-picker-btn.is-wrong   { border-color: var(--kwk-bad);  background: rgba(192, 57, 43, 0.16); opacity: 0.55; }
.kwk-picker-fb { text-align: center; min-height: 44px; }
.kwk-picker-comps { margin-top: 8px; }
.kwk-picker-tip { margin-top: 6px; font-size: 13px; color: var(--kwk-muted); }

/* Anchor words */
.kwk-word-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.kwk-word-pill {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 10px;
  background: var(--kwk-card);
  border: 1px solid var(--kwk-border);
  text-align: left;
}
.kwk-word-expr { font-family: var(--kwk-font-serif); font-size: 20px; font-weight: 700; }
.kwk-word-rdg  { font-size: 14px; color: var(--kwk-pink); font-weight: 600; }
.kwk-word-def  { font-size: 13px; color: var(--kwk-muted); }
"""

KIKU_TYPED_KANJI_TEMPLATES = [
    {"name": "Kanji Meaning", "qfmt": MEANING_FRONT, "afmt": MEANING_BACK},
    {"name": "Kanji Reading", "qfmt": READING_FRONT, "afmt": READING_BACK},
    {"name": "Twin Picker", "qfmt": TWIN_PICKER_FRONT, "afmt": TWIN_PICKER_BACK},
]
