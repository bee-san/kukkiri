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
            '<li><strong>What you will learn:</strong> <strong>2,227 kanji</strong> (all 2,136 Jōyō + 91 high-frequency immersion kanji like 嘘・嬉・噂・覗・繋) paired with <strong>6,970 modern vocabulary words</strong> (<strong>11,424 study cards</strong> across <strong>60 levels</strong>).</li>'
            '<li><strong>How it is ordered:</strong> Strict <strong>mini-waves of 4 kanji &rarr; their unlocked real words</strong>, frequency-first (Jiten + Manabi). You will <strong>never</strong> see a vocab word containing a kanji you have not studied yet.</li>'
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

# Shared anti-kanji-blindness Font Randomizer (uses real game/VN OTFs via Kukkiri Gate add-on or
# synced `_kukkiri_font_*.otf` files when present, gracefully falling back to diverse system fonts).
SHARED_FONT_JS = r"""
(function () {
  if (window.__kwkFont) return;
  var KEY = "kukkiri_font_rand_v1";
  var FALLBACK_FONTS = [
    { id: "tsukumin", label: "Tsukushi Mincho", stack: '"KukkiriTsukuMin", "Hiragino Mincho ProN", "Yu Mincho", "Noto Serif CJK JP", "Noto Serif JP", serif' },
    { id: "matisse", label: "Matisse / BIZ Mincho", stack: '"KukkiriMatisse", "BIZ UDMincho", "Shippori Mincho", "Noto Serif JP", serif' },
    { id: "rodin", label: "Rodin / Gothic", stack: '"KukkiriRodin", "Hiragino Kaku Gothic ProN", "Noto Sans CJK JP", "Noto Sans JP", "BIZ UDGothic", sans-serif' },
    { id: "tsukurd", label: "Tsukushi Round", stack: '"KukkiriTsukuRd", "Hiragino Maru Gothic ProN", "Meiryo", "Yu Gothic", sans-serif' },
    { id: "anito", label: "Anito / Kyokasho", stack: '"KukkiriAnito", "UD Digi Kyokasho N-R", "UD Digi Kyokasho NK-R", "Klee One", serif' },
    { id: "kyokasho", label: "UD Digi Kyokasho", stack: '"UD Digi Kyokasho N-R", "UD Digi Kyokasho NK-R", "Klee One", "Hiragino Maru Gothic ProN", serif' }
  ];

  function isEnabled() {
    try {
      var raw = window.localStorage && window.localStorage.getItem(KEY);
      if (raw === "1") return true;
      if (raw === "0") return false;
    } catch (e) {}
    if (typeof window.__kukkiriFontRandDefault === "boolean") {
      return window.__kukkiriFontRandDefault;
    }
    return false;
  }

  function setEnabled(on) {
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

  window.__kwkFont = {
    isEnabled: isEnabled,
    setEnabled: setEnabled,
    getPool: getPool,
    pickFont: pickFont,
    applyFront: applyFront,
    applyBack: applyBack
  };
})();
"""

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

    function syncView() {
      var hasVal = Boolean(curText);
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
        el.textContent = "L" + pad + " ★";
      } else {
        el.textContent = "L" + pad;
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
    renderPhoneticBox: renderPhoneticBox,
    setupKanjiPersonalNote: setupKanjiPersonalNote,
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
})();
"""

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
  var F = window.__kwkFont;
  var fBtn = document.getElementById("kwk-font-btn");
  function syncFontBtn() {
    if (!F || !fBtn) return;
    var on = F.isEnabled();
    fBtn.classList.toggle("is-on", on);
    fBtn.title = on ? "Font shuffle: ON (click to disable)" : "Font shuffle: OFF (click to enable)";
  }
  if (F) {
    F.applyFront([".kwk-kanji"]);
    syncFontBtn();
    if (fBtn) {
      fBtn.addEventListener("click", function () {
        F.setEnabled(!F.isEnabled());
        F.applyFront([".kwk-kanji"]);
        syncFontBtn();
      });
    }
  }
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

  <div class="kwk-card-sec kwk-pnote-sec" id="kwk-pnote-sec" style="{{^PersonalNotes}}display:none{{/PersonalNotes}}">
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
  </div>

  <div class="kwk-card-sec" id="kwk-comp-sec" style="display:none">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Components</span></div>
    <div class="kwk-comp-row" id="kwk-comp-row"></div>
    <div id="kwk-keisei-slot" style="display:none"></div>
  </div>

  <div class="kwk-card-sec">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Readings (real-world usage)</span></div>
    <div class="kwk-rdg-row" id="kwk-rdg-row"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-twins-sec" style="display:none"></div>
  <div class="kwk-card-sec" id="kwk-words-sec" style="display:none"></div>
  <div class="kwk-pnote-add-wrap" id="kwk-pnote-add-wrap" style="display:none">
    <button type="button" class="kwk-pnote-add-btn" id="kwk-pnote-add-btn">+ Add personal note / mnemonic</button>
  </div>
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
  var heroBox = document.querySelector(".kwk-hero-back");
  var trapSlot = document.getElementById("kwk-trap-slot");
  var trappedK = null;

  if (heroBox) {
    heroBox.classList.remove("is-good", "is-bad");
    if (res.status === "good") heroBox.classList.add("is-good");
    else if (res.status === "bad" || res.status === "trap" || res.status === "wrong_mode") heroBox.classList.add("is-bad");
  }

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

  var compChipsHtml = K.renderCompChips(comps, "kwk-chip-base");
  var hasKeisei = K.renderPhoneticBox(document.getElementById("kwk-keisei-slot"), kanji, comps);
  if (compChipsHtml || hasKeisei) {
    document.getElementById("kwk-comp-sec").style.display = "block";
    document.getElementById("kwk-comp-row").innerHTML = compChipsHtml;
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
  K.setupKanjiPersonalNote();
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
  var F = window.__kwkFont;
  var fBtn = document.getElementById("kwk-font-btn");
  function syncFontBtn() {
    if (!F || !fBtn) return;
    var on = F.isEnabled();
    fBtn.classList.toggle("is-on", on);
    fBtn.title = on ? "Font shuffle: ON (click to disable)" : "Font shuffle: OFF (click to enable)";
  }
  if (F) {
    F.applyFront([".kwk-kanji"]);
    syncFontBtn();
    if (fBtn) {
      fBtn.addEventListener("click", function () {
        F.setEnabled(!F.isEnabled());
        F.applyFront([".kwk-kanji"]);
        syncFontBtn();
      });
    }
  }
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
  input.addEventListener("keydown", function (ev) {
    if (composing || ev.ctrlKey || ev.altKey || ev.metaKey) return;
    if (ev.key === "Backspace") {
      window.__kwkLastRaw = (window.__kwkLastRaw || "").slice(0, -1);
    } else if (ev.key && ev.key.length === 1 && /^[a-zA-Z\s'-]$/.test(ev.key)) {
      window.__kwkLastRaw = (window.__kwkLastRaw || "") + ev.key;
    }
  });
  input.addEventListener("input", function () {
    if (composing) return;
    if (!input.value) window.__kwkLastRaw = "";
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

  <div class="kwk-card-sec kwk-pnote-sec" id="kwk-pnote-sec" style="{{^PersonalNotes}}display:none{{/PersonalNotes}}">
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
  </div>

  <div class="kwk-card-sec">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Accepted Readings (real-world usage)</span></div>
    <div class="kwk-rdg-row" id="kwk-rdg-row"></div>
    <div class="kwk-alts" id="kwk-extra-rdgs"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-comp-sec" style="display:none">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Components</span></div>
    <div class="kwk-comp-row" id="kwk-comp-row"></div>
    <div id="kwk-keisei-slot" style="display:none"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-twins-sec" style="display:none"></div>
  <div class="kwk-card-sec" id="kwk-words-sec" style="display:none"></div>
  <div class="kwk-pnote-add-wrap" id="kwk-pnote-add-wrap" style="display:none">
    <button type="button" class="kwk-pnote-add-btn" id="kwk-pnote-add-btn">+ Add personal note / mnemonic</button>
  </div>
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
  var heroBox = document.querySelector(".kwk-hero-back");
  var trapSlot = document.getElementById("kwk-trap-slot");
  var trappedK = null;
  var hitRdg = null;

  if (heroBox) {
    heroBox.classList.remove("is-good", "is-bad");
    if (res.status === "good") heroBox.classList.add("is-good");
    else if (res.status === "bad" || res.status === "trap" || res.status === "wrong_mode") heroBox.classList.add("is-bad");
  }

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

  var compChipsHtml = K.renderCompChips(comps, "kwk-chip-base");
  var hasKeisei = K.renderPhoneticBox(document.getElementById("kwk-keisei-slot"), kanji, comps);
  if (compChipsHtml || hasKeisei) {
    document.getElementById("kwk-comp-sec").style.display = "block";
    document.getElementById("kwk-comp-row").innerHTML = compChipsHtml;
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
  K.setupKanjiPersonalNote();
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
  var F = window.__kwkFont;
  var fBtn = document.getElementById("kwk-font-btn");
  function syncFontBtn() {
    if (!F || !fBtn) return;
    var on = F.isEnabled();
    fBtn.classList.toggle("is-on", on);
    fBtn.title = on ? "Font shuffle: ON (click to disable)" : "Font shuffle: OFF (click to enable)";
  }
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

  if (F) {
    F.applyFront([".kwk-picker-btn"]);
    syncFontBtn();
    if (fBtn) {
      fBtn.addEventListener("click", function () {
        F.setEnabled(!F.isEnabled());
        F.applyFront([".kwk-picker-btn"]);
        syncFontBtn();
      });
    }
  }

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

  <div class="kwk-card-sec kwk-pnote-sec" id="kwk-pnote-sec" style="{{^PersonalNotes}}display:none{{/PersonalNotes}}">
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
  </div>

  <div class="kwk-card-sec" id="kwk-comp-sec" style="display:none">
    <div class="kwk-sec-head"><span class="kwk-sec-title">Components</span></div>
    <div class="kwk-comp-row" id="kwk-comp-row"></div>
    <div id="kwk-keisei-slot" style="display:none"></div>
  </div>

  <div class="kwk-card-sec" id="kwk-twins-sec" style="display:none"></div>
  <div class="kwk-card-sec" id="kwk-words-sec" style="display:none"></div>
  <div class="kwk-pnote-add-wrap" id="kwk-pnote-add-wrap" style="display:none">
    <button type="button" class="kwk-pnote-add-btn" id="kwk-pnote-add-btn">+ Add personal note / mnemonic</button>
  </div>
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

  var compChipsHtml = K.renderCompChips(comps, "kwk-chip-base");
  var hasKeisei = K.renderPhoneticBox(document.getElementById("kwk-keisei-slot"), kanji, comps);
  if (compChipsHtml || hasKeisei) {
    document.getElementById("kwk-comp-sec").style.display = "block";
    document.getElementById("kwk-comp-row").innerHTML = compChipsHtml;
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
  K.setupKanjiPersonalNote();
  K.decorateLevelBadges();
})();
</script>
"""
)

# ---------------------------------------------------------------------------
# Styling (Kiku Valentine Pink + Clean Dark Mode)
# ---------------------------------------------------------------------------
KIKU_TYPED_KANJI_CSS = r"""@charset "UTF-8";
@font-face { font-family: "KukkiriTsukuMin"; src: url("_kukkiri_font_tsukumin.woff2") format("woff2"), url("_kukkiri_font_tsukumin.otf") format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriMatisse";  src: url("_kukkiri_font_matisse.woff2")  format("woff2"), url("_kukkiri_font_matisse.otf")  format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriRodin";    src: url("_kukkiri_font_rodin.woff2")    format("woff2"), url("_kukkiri_font_rodin.otf")    format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriTsukuRd";  src: url("_kukkiri_font_tsukurd.woff2")  format("woff2"), url("_kukkiri_font_tsukurd.otf")  format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriAnito";    src: url("_kukkiri_font_anito.woff2")    format("woff2"), url("_kukkiri_font_anito.otf")    format("opentype"); font-display: swap; }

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
  transition: border-color 0.15s ease, background-color 0.15s ease;
}
.kwk-hero-back.is-good {
  border: 2px solid var(--kwk-good);
  background: rgba(46, 139, 87, 0.10);
  box-shadow: 0 0 0 3px rgba(46, 139, 87, 0.12);
}
.kwk-hero-back.is-bad {
  border: 2px solid var(--kwk-bad);
  background: rgba(192, 57, 43, 0.10);
  box-shadow: 0 0 0 3px rgba(192, 57, 43, 0.12);
}
.nightMode .kwk-hero-back.is-good, .night_mode .kwk-hero-back.is-good {
  background: rgba(74, 222, 128, 0.10);
  box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.14);
}
.nightMode .kwk-hero-back.is-bad, .night_mode .kwk-hero-back.is-bad {
  background: rgba(248, 113, 113, 0.11);
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.15);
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
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 10px;
  background: var(--kwk-card);
  border: 1px solid var(--kwk-border);
  text-align: left;
}
.kwk-word-pill.has-audio { cursor: pointer; transition: border-color 0.14s ease; }
.kwk-word-pill.has-audio:hover { border-color: var(--kwk-pink); }
.kwk-word-play {
  width: 24px;
  height: 24px;
  border-radius: 999px;
  border: 1px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-pink);
  font-size: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 0 0 1px;
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 0.14s ease, color 0.14s ease;
}
.kwk-word-play:hover, .kwk-word-play.is-playing {
  background: var(--kwk-pink);
  border-color: var(--kwk-pink);
  color: #fff;
}
.kwk-word-expr { font-family: var(--kwk-font-serif); font-size: 20px; font-weight: 700; }
.kwk-word-rdg  { font-size: 14px; color: var(--kwk-pink); font-weight: 600; }
.kwk-word-pitch { font-size: 11px; color: var(--kwk-muted); font-variant-numeric: tabular-nums; opacity: 0.78; }
.kwk-word-def  { font-size: 13px; color: var(--kwk-muted); }

/* Font shuffle button + badge + personal notes */
.kwk-font-btn {
  font-size: 11px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 999px;
  border: 1px solid var(--kwk-border);
  background: var(--kwk-surface);
  color: var(--kwk-muted);
  cursor: pointer;
}
.kwk-font-btn.is-on {
  border-color: var(--kwk-pink);
  background: var(--kwk-pink-soft);
  color: var(--kwk-pink);
}
.kwk-font-pill {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--kwk-surface);
  border: 1px solid var(--kwk-border);
  color: var(--kwk-muted);
}
.kwk-pnote-sec { border-left: 3px solid var(--kwk-pink); text-align: left; }
.kwk-pnote-body { font-size: 14px; line-height: 1.55; color: var(--kwk-text); white-space: pre-wrap; }
.kwk-pnote-btn {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px;
  border: 1px solid var(--kwk-border); background: var(--kwk-card); color: var(--kwk-muted); cursor: pointer;
}
.kwk-pnote-btn:hover { border-color: var(--kwk-pink); color: var(--kwk-pink); }
.kwk-pnote-editor { margin-top: 4px; }
.kwk-pnote-ta {
  width: 100%; border-radius: 9px; border: 1.5px solid var(--kwk-border);
  background: var(--kwk-card); color: var(--kwk-text); padding: 8px 10px;
  font-family: var(--kwk-font-sans); font-size: 14px; line-height: 1.5; resize: vertical; outline: none;
}
.kwk-pnote-ta:focus { border-color: var(--kwk-pink); box-shadow: 0 0 0 2px var(--kwk-pink-soft); }
.kwk-pnote-acts { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 7px; flex-wrap: wrap; }
.kwk-pnote-hint { font-size: 11px; color: var(--kwk-muted); }
.kwk-pnote-btns { display: inline-flex; gap: 6px; }
.kwk-pnote-cancel, .kwk-pnote-save {
  font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 8px; cursor: pointer;
}
.kwk-pnote-cancel { border: 1px solid var(--kwk-border); background: var(--kwk-surface); color: var(--kwk-muted); }
.kwk-pnote-save   { border: 1px solid var(--kwk-pink); background: var(--kwk-pink); color: #fff; }
.kwk-pnote-add-wrap { display: flex; justify-content: center; margin-top: 4px; }
.kwk-pnote-add-btn {
  border: 1px dashed var(--kwk-border); background: transparent; color: var(--kwk-muted);
  font-size: 12px; font-weight: 600; padding: 5px 13px; border-radius: 999px; cursor: pointer;
}
.kwk-pnote-add-btn:hover { border-color: var(--kwk-pink); color: var(--kwk-pink); background: var(--kwk-pink-soft); }

/* Keisei (形声) Phonetic Component Badges */
.kwk-chip-phonetic { border-color: var(--kwk-teal); background: var(--kwk-teal-soft); }
.kwk-chip-ph {
  font-size: 10.5px; font-weight: 800; padding: 1px 6px; border-radius: 999px;
  background: var(--kwk-teal); color: #fff; letter-spacing: 0.03em;
}
.kwk-chip-ph.is-exc { background: var(--kwk-warn-border); }
.kwk-keisei {
  margin-top: 9px; padding: 7px 11px; border-radius: 9px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 6px 8px;
  font-size: 13px; line-height: 1.4; text-align: center;
  background: var(--kwk-teal-soft); border: 1px solid rgba(29, 122, 108, 0.32); color: var(--kwk-text);
}
.kwk-keisei.is-exc {
  background: var(--kwk-warn-bg); border-color: var(--kwk-warn-border);
}
.kwk-keisei-tag {
  font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em;
  padding: 2px 6px; border-radius: 5px; background: var(--kwk-teal); color: #fff;
}
.kwk-keisei.is-exc .kwk-keisei-tag { background: var(--kwk-warn-border); }
.kwk-keisei-g { font-family: var(--kwk-font-serif); font-size: 16px; }
.kwk-keisei-rdg { font-family: var(--kwk-font-serif); color: var(--kwk-teal); font-size: 14px; }
.kwk-keisei.is-exc .kwk-keisei-rdg { color: #b45309; }
.nightMode .kwk-keisei.is-exc .kwk-keisei-rdg, .night_mode .kwk-keisei.is-exc .kwk-keisei-rdg { color: #fcd34d; }
.kwk-keisei-stat { font-size: 12px; color: var(--kwk-muted); }
.kwk-keisei-fam { font-family: var(--kwk-font-serif); font-size: 15px; letter-spacing: 0.04em; }
"""

KIKU_TYPED_KANJI_TEMPLATES = [
    {"name": "Kanji Meaning", "qfmt": MEANING_FRONT, "afmt": MEANING_BACK},
    {"name": "Kanji Reading", "qfmt": READING_FRONT, "afmt": READING_BACK},
    {"name": "Twin Picker", "qfmt": TWIN_PICKER_FRONT, "afmt": TWIN_PICKER_BACK},
]


# ===========================================================================
# Native `kukkiri_vocab` Note Type (Zero External Media / Kiku-Free)
# Kiku Expression+Picture hero geometry x Lapis calm typography x Kiku kanji hover
# ===========================================================================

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

SHARED_VOCAB_JS = r"""
(function () {
  if (window.__kwkVocab) return;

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

  function normReading(s) {
    s = String(s || "").replace(/[\s　]+/g, "");
    if (window.__tmwKana) s = window.__tmwKana(s, true);
    return toHira(s);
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
    return def;
  }

  function savePrefs(p) {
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
"""

VOCAB_FRONT = (
    """<!-- kukkiri_vocab: Front (Typed Reading) -->
<div class="kv-canvas kv-fade" data-side="front">
  <div class="kv-meta-row">
    <span id="kv-lvl-lbl">{{#Level}}Level {{Level}}{{/Level}}</span>
    <span></span>
  </div>
  <div class="kv-front-center">
    <div class="kv-front-word">{{Expression}}</div>
    <!-- The sentence, with the word in bold, but no readings or audio: they'd give the answer away -->
    {{#Sentence}}<div class="kv-front-sent" id="kv-front-sent">{{Sentence}}</div>{{/Sentence}}
    <div class="kv-type-wrap">{{type:ExpressionReading}}</div>
  </div>
</div>

<script>
"""
    + SHARED_KANA_JS
    + "\n"
    + SHARED_FONT_JS
    + r"""
(function () {
  var lvlEl = document.getElementById("kv-lvl-lbl");
  if (lvlEl && lvlEl.textContent) {
    lvlEl.textContent = lvlEl.textContent.replace(/Level\s+0+(\d)/, "Level $1");
  }
  // Optional Sentence-on-Front mode (shown by default; toggleable in card prefs)
  var frontSentEl = document.getElementById("kv-front-sent");
  if (frontSentEl) {
    try {
      var rawP = window.localStorage && window.localStorage.getItem("kukkiri_vocab_prefs_v1");
      if (rawP) {
        var objP = JSON.parse(rawP);
        if (objP && objP.frontSent === false) frontSentEl.style.display = "none";
      }
    } catch (e) {}
  }
  if (window.__kwkFont) {
    window.__kwkFont.applyFront([".kv-front-word", ".kv-front-sent"]);
  }
  var convert = window.__tmwKana;
  window.__kwkLastRaw = "";

  var finalize = function () {
    var el = document.getElementById("typeans");
    if (el && el.tagName === "INPUT") el.value = convert(el.value, true);
  };
  if (!window.__kwkVocabFrontBound) {
    window.__kwkVocabFrontBound = true;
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
  input.addEventListener("keydown", function (ev) {
    if (composing || ev.ctrlKey || ev.altKey || ev.metaKey) return;
    if (ev.key === "Backspace") {
      window.__kwkLastRaw = (window.__kwkLastRaw || "").slice(0, -1);
    } else if (ev.key && ev.key.length === 1 && /^[a-zA-Z\s'-]$/.test(ev.key)) {
      window.__kwkLastRaw = (window.__kwkLastRaw || "") + ev.key;
    }
  });
  input.addEventListener("input", function () {
    if (composing) return;
    if (!input.value) window.__kwkLastRaw = "";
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

VOCAB_BACK = (
    """<!-- kukkiri_vocab: Back -->
<div class="kv-canvas kv-fade" id="kv-root" data-side="back">
  <div class="kv-meta-row">
    <span id="kv-lvl-lbl">{{#Level}}Level {{Level}}{{/Level}}</span>
    <div class="kv-meta-right">
      <span class="kv-font-pill" id="kv-font-pill" style="display:none"></span>
      {{#JitenRank}}<span class="kv-freq" id="kv-freq" title="Jiten global frequency rank">Jiten #{{JitenRank}}</span>{{/JitenRank}}
      <button id="kv-prefs-btn" type="button" class="kv-icon-btn" title="Card preferences" aria-label="Card preferences">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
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
<script type="application/json" id="kv-j-kanji">{{KanjiJson}}</script>
<script type="application/json" id="kv-j-confs">{{ConfusablesJson}}</script>
<script type="application/json" id="kv-j-wgram">{{WordGrammarJson}}</script>
<script type="application/json" id="kv-j-sgram">{{SentenceGrammarJson}}</script>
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

  function syncPnoteView() {
    if (!pnoteSec || !pnoteBody) return;
    var hasVal = Boolean(curPnote);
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
      lbRoot.innerHTML =
        '<div class="kv-lightbox" id="kv-lb-close">' +
          '<img src="' + V.esc(img.getAttribute("src") || "") + '" alt="" />' +
        "</div>";
      var cl = document.getElementById("kv-lb-close");
      if (cl) cl.addEventListener("click", closeLightbox);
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
</script>
"""
)

KUKKIRI_VOCAB_CSS = r"""@charset "UTF-8";
@font-face { font-family: "KukkiriTsukuMin"; src: url("_kukkiri_font_tsukumin.woff2") format("woff2"), url("_kukkiri_font_tsukumin.otf") format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriMatisse";  src: url("_kukkiri_font_matisse.woff2")  format("woff2"), url("_kukkiri_font_matisse.otf")  format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriRodin";    src: url("_kukkiri_font_rodin.woff2")    format("woff2"), url("_kukkiri_font_rodin.otf")    format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriTsukuRd";  src: url("_kukkiri_font_tsukurd.woff2")  format("woff2"), url("_kukkiri_font_tsukurd.otf")  format("opentype"); font-display: swap; }
@font-face { font-family: "KukkiriAnito";    src: url("_kukkiri_font_anito.woff2")    format("woff2"), url("_kukkiri_font_anito.otf")    format("opentype"); font-display: swap; }
:root {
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

@keyframes kvFade {
  from { opacity: 0; transform: translateY(3px); }
  to   { opacity: 1; transform: translateY(0); }
}
.kv-fade { animation: kvFade 0.16s ease-out; }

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
.kv-icon-btn {
  width: 26px;
  height: 26px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--kv-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
.kv-icon-btn:hover, .kv-icon-btn.is-open {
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
.kv-pref-seg {
  display: inline-flex;
  background: var(--kv-surface-soft);
  border-radius: 6px;
  padding: 2px;
  gap: 2px;
}
.kv-pref-seg button {
  border: none;
  background: transparent;
  color: var(--kv-muted);
  font-size: 12px;
  padding: 2px 7px;
  border-radius: 4px;
  cursor: pointer;
}
.kv-pref-seg button.is-on {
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
  padding: 46px 0 42px;
  gap: 28px;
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
  background: rgba(22, 163, 74, 0.08);
  box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.10);
}
.kv-word-tile.is-bad {
  border: 2px solid var(--kv-bad);
  background: rgba(220, 38, 38, 0.08);
  box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.10);
}
.nightMode .kv-word-tile.is-good, .night_mode .kv-word-tile.is-good {
  background: rgba(74, 222, 128, 0.09);
  box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.12);
}
.nightMode .kv-word-tile.is-bad, .night_mode .kv-word-tile.is-bad {
  background: rgba(248, 113, 113, 0.10);
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.12);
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
  font-size: clamp(2.6rem, 9vw, 3.8rem);
  font-weight: 500;
  line-height: 1.25;
  letter-spacing: 0.02em;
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
  animation: kvFade 0.12s ease-out;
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
.kv-link-btn { font-size: 12px; font-weight: 600; color: var(--kv-accent); background: transparent; border: none; padding: 0; cursor: pointer; }
.kv-link-btn:hover { text-decoration: underline; }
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
.kv-quiz-btn {
  font-family: var(--kv-font-jp);
  font-size: 22px;
  padding: 6px 16px;
  border-radius: 8px;
  border: 1px solid var(--kv-border-strong);
  background: var(--kv-surface-soft);
  color: var(--kv-ink);
  cursor: pointer;
}
.kv-quiz-btn.is-ok  { border-color: var(--kv-good); color: var(--kv-good); }
.kv-quiz-btn.is-err { border-color: var(--kv-bad); color: var(--kv-bad); opacity: 0.65; }

/* Full-width Sentence + Inline Grammar */
.kv-sent-block {
  margin: 4px 0 18px;
  padding: 6px 4px;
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
.kv-def-wrap { margin-bottom: 18px; }
.kv-def-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 2px 6px;
  font-size: 12px;
  color: var(--kv-muted);
}
.kv-def-pager {
  color: var(--kv-muted);
  cursor: pointer;
  background: transparent;
  border: none;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  padding: 0;
}
.kv-def-pager:hover { color: var(--kv-accent); }
.kv-def-box {
  background: var(--kv-surface);
  border: 1px solid var(--kv-border);
  border-left: 3px solid var(--kv-accent);
  border-radius: 10px;
  padding: 15px 18px;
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
.kv-dict-pill {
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
.kv-dict-pill:hover { color: var(--kv-ink); border-color: var(--kv-border-strong); }
.kv-dict-pill.is-on {
  background: var(--kv-accent-soft);
  border-color: var(--kv-accent);
  color: var(--kv-accent);
}
.kv-dlang-btn {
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
.kv-dlang-btn:hover { color: var(--kv-ink); border-color: var(--kv-border-strong); }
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
.kv-pnote-btn {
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
.kv-pnote-btn:hover { border-color: var(--kv-accent); color: var(--kv-accent); }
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
.kv-pnote-cancel, .kv-pnote-save {
  font-size: 12px;
  font-weight: 600;
  padding: 4px 11px;
  border-radius: 7px;
  cursor: pointer;
}
.kv-pnote-cancel { border: 1px solid var(--kv-border-strong); background: transparent; color: var(--kv-muted); }
.kv-pnote-save   { border: 1px solid var(--kv-good); background: var(--kv-good); color: #fff; }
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
  padding-top: 12px;
  border-top: 1px solid var(--kv-border);
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 8px 14px;
  font-size: 12px;
  color: var(--kv-faint);
}
.kv-foot-sep { opacity: 0.45; }
.kv-foot-btn { background: transparent; border: none; color: var(--kv-muted); font-size: 12px; cursor: pointer; padding: 0; }
.kv-foot-btn:hover { color: var(--kv-accent); }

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

KUKKIRI_VOCAB_TEMPLATES = [
    {"name": "Vocab Reading", "qfmt": VOCAB_FRONT, "afmt": VOCAB_BACK},
]
