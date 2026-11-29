const test = require("node:test");
const assert = require("node:assert/strict");
const { validate, gamesFor, summarize } = require("../app.js");
global.window = {};
require("../data.js");
const historical = window.MACRO_DATA;

function match(id, seconds, owner = "A", observedUntil = 1200) {
  return { id, observedUntil, teams: ["A", "B"],
    events: seconds === null ? [] : [{ objective: "dragon", team: owner, seconds }] };
}
function file(matches) {
  return { schemaVersion: 1, source: { label: "Example", objectives: ["dragon"] }, matches };
}

test("include the exact cutoff, preserve no-takes, and exclude incomplete coverage", () => {
  const data = validate(file([match("at", 900), match("after", 901), match("lost", 850, "B"),
    match("none", null), match("incomplete", null, "A", 899)]));
  const g = gamesFor(data.matches, "A", "blue", "all");
  const s = summarize(g, "A", "dragon");
  assert.deepEqual([s.total, s.won, s.lost, s.none, s.median, s.rate], [4, 1, 1, 2, 900, 25]);
  assert.equal(gamesFor(data.matches, "A", "red", "all").length, 0);
});

test("first objective uses event time and team perspective", () => {
  const game = match("one", 850, "A");
  game.events.push({ objective:"dragon", team:"B", seconds:740 });
  const report = summarize([game], "B", "dragon");
  assert.deepEqual([report.won, report.rows[0].first.seconds], [1, 740]);
});

test("ambiguous games and malformed events are rejected", () => {
  assert.throws(() => validate(file([match("x", 100),match("x", 120)])));
  assert.throws(() => validate(file([match("y", 800, "Unknown")])));
  assert.throws(() => validate(file([match("z", 950, "A", 910)])));
});

test("archived cohort and Cloud9 evidence reconcile", () => {
  validate(historical);
  assert.equal(historical.matches.length, 226);
  const games = gamesFor(historical.matches, "Cloud9", "all", "all");
  const stat = summarize(games, "Cloud9", "dragon");
  assert.deepEqual([stat.won, stat.lost, stat.none, stat.total, stat.median], [23,16,6,45,675]);
  const split = ["red","blue"].map(side => gamesFor(games, "Cloud9", side, "all").length);
  assert.equal(split[0] + split[1], stat.total);
  const olaf = gamesFor(games, "Cloud9", "blue", "Olaf");
  assert.ok(olaf.length > 0 && olaf.length < games.length);
  assert.ok(olaf.every(m => m.teams[0] === "Cloud9" && m.picks[0].jungle === "Olaf"));
});

test("subsecond cutoff includes exactly 15:00.000 and excludes 15:00.840", () => {
  const at = match("at", 900), late = match("late", 900);
  at.events[0].milliseconds = 900000;
  late.events[0].milliseconds = 900840;
  validate(file([at, late]));
  const s = summarize([at, late], "A", "dragon");
  assert.deepEqual([s.won, s.none], [1, 1]);
  late.events[0].milliseconds = 899999;
  assert.throws(() => validate(file([late])));
});
