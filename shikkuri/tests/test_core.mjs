// Node tests for the card-template JavaScript. Run: node --test tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const SK = require("../shikkuri/templates/core.js");

test("pick is deterministic and visits every sentence once per cycle", () => {
  const n = 5;
  const seen = new Set();
  for (let d = 100; d < 100 + n; d++) {
    assert.equal(SK.pick("noni", n, d), SK.pick("noni", n, d));
    seen.add(SK.pick("noni", n, d));
  }
  assert.equal(seen.size, n);
});

test("shuffle is a seeded permutation", () => {
  const a = SK.shuffle([0, 1, 2, 3], "k");
  assert.deepEqual([...a].sort(), [0, 1, 2, 3]);
  assert.deepEqual(a, SK.shuffle([0, 1, 2, 3], "k"));
});

test("grade accepts the pattern and every natural alternative", () => {
  const ans = ["のに"], also = ["けど", "が", "ものの"];
  assert.equal(SK.grade("のに", ans, also), "ok");
  assert.equal(SK.grade(" ノニ。", ans, also), "ok");
  assert.equal(SK.grade("けど", ans, also), "alt");
  assert.equal(SK.grade("ものの", ans, also), "alt");
  assert.equal(SK.grade("から", ans, also), "no");
  assert.equal(SK.grade("", ans, also), "empty");
});

test("segs escapes text and marks the highlight", () => {
  const html = SK.segs([["<b>", ""], ["高", "たか"], ["い", ""]], [3, 4]);
  assert.ok(html.includes("&lt;b&gt;"));
  assert.ok(html.includes("<rt>たか</rt>"));
  assert.ok(html.includes("<mark>"));
});

test("grade marks natural forms with another meaning as close, with their note", () => {
  const ans = ["降るかもしれない"], also = ["降るかも"], close = [{ t: "降るでしょう", n: "でしょう is surer: probably." }];
  assert.equal(SK.grade("降るかも", ans, also, close), "alt");
  assert.equal(SK.grade("降るでしょう。", ans, also, close), "close");
  assert.equal(SK.closeNote("降るでしょう", close), "でしょう is surer: probably.");
  assert.equal(SK.grade("降る", ans, also, close), "no");
});

test("audio button only appears for a sentence with a recording", () => {
  assert.equal(SK.audio(undefined), "");
  assert.ok(SK.audio("_shikkuri_abc.mp3").includes("SK.play('_shikkuri_abc.mp3')"));
});

test("Tell apart shows two different items a day", () => {
  const item = { o: [{}, {}] };
  const pool = [item, item, item, item, item];
  for (let d = 0; d < 40; d++) {
    const st = SK.contrastSetup(pool, { key: "set" }, d);
    assert.equal(st.length, 2);
    assert.notEqual(st[0].i, st[1].i);
  }
  assert.equal(SK.contrastSetup([item], { key: "set" }, 3).length, 1);
});
