// The sidebar meter's bars show each agent's 5-hour quota (a change to the agent-usage mod).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { widgetRows, limitRows } from "../mods/agent-usage/limits.js";
import { quotaPrefs, beginClaudeCheck } from "../mods/agent-usage/subscriptions.js";

const HOUR = 3_600_000;
const NOW = Date.UTC(2026, 11, 30, 17, 0, 0);
const window = (pct, hours) => ({ pct, resets: NOW + hours * HOUR });
const settings = (data) => (key) => data[key];

// Claude's reading comes from the online check, Codex's from its session file, Agy's from its server.
// The week is deliberately the more urgent window everywhere: the bars must still show 5 hours.
function inputs({ claudeFive = window(40, 2), codexFive = window(10, 3), agyFive = window(5, 4) } = {}) {
  const prefs = quotaPrefs(settings({
    "agent-usage.claudeQuotaNetwork": true,
    "agent-usage.agyQuotaNetwork": true,
    "agent-usage.claudeSources": [{ machine: null, at: NOW, week: window(95, 100), fiveHour: claudeFive }],
  }));
  const short = codexFive && { ...codexFive, windowMs: 5 * HOUR };
  const codex = { at: NOW, week: { ...window(90, 100), windowMs: 168 * HOUR }, shorts: short ? [short] : [], short };
  const agy = { gemini: { at: NOW, shortAt: NOW, label: "Agy Gemini", week: window(85, 100), fiveHour: agyFive } };
  return [null, codex, NOW, null, agy, [], prefs];
}
const percents = (rows) => Object.fromEntries(rows.map((r) => [r.agent, r.pct]));

test("every bar shows the 5-hour window, not the more urgent week", () => {
  assert.deepEqual(percents(widgetRows(...inputs())), { claude: 40, codex: 10, "agy:gemini": 5 });
});

test("the usage dialog still has the weekly windows", () => {
  const claude = limitRows(...inputs()).filter((r) => r.agent === "claude").map((r) => r.pct).sort();
  assert.deepEqual(claude, [40, 95]);
});

test("after a 5-hour reset the row waits for a reading and does not fall back to the week", () => {
  const codex = widgetRows(...inputs({ codexFive: window(60, -1) })).find((r) => r.agent === "codex");
  assert.equal(codex.pct, null);
  assert.equal(codex.words, "Awaiting reading");
});

test("a 5-hour window that has not started is 0%", () => {
  const claude = widgetRows(...inputs({ claudeFive: { pct: 0, resets: null } })).find((r) => r.agent === "claude");
  assert.equal(claude.pct, 0);
  assert.equal(claude.words, "not started");
});

test("an agent with no 5-hour window keeps its weekly bar", () => {
  assert.equal(percents(widgetRows(...inputs({ codexFive: null }))).codex, 90);
});

const source = readFileSync(new URL("../mods/agent-usage/collect.mjs", import.meta.url), "utf8");
const claudeObservation = new Function(`${source.match(/function claudeObservation[\s\S]*?\r?\n}\r?\n/)[0]}return claudeObservation;`)();
const reply = (five) => ({ rate_limits: { five_hour: five, seven_day: { utilization: 28, resets_at: new Date(NOW + 20 * HOUR).toISOString() } } });

test("Claude Code's reply keeps the 5-hour window", () => {
  const reading = claudeObservation(reply({ utilization: 68, resets_at: new Date(NOW + HOUR).toISOString() }), NOW);
  assert.deepEqual(reading.fiveHour, { pct: 68, resets: NOW + HOUR });
  assert.equal(reading.week.pct, 28);
});

test("Claude Code's reply with no 5-hour window running is 0% with no reset", () => {
  assert.deepEqual(claudeObservation(reply({ utilization: 0, resets_at: null }), NOW).fiveHour, { pct: 0, resets: null });
});

test("an unreadable 5-hour window keeps the last reading", () => {
  const data = { "agent-usage.claudeQuotaNetwork": true };
  const shared = settings(data), set = (key, value) => { data[key] = value; };
  beginClaudeCheck(shared, set)({ at: NOW, week: window(20, 100), fiveHour: window(30, 2) });
  beginClaudeCheck(shared, set)({ at: NOW + 1000, week: window(21, 100), fiveHour: null });
  assert.equal(data["agent-usage.claudeSources"][0].fiveHour.pct, 30);
});
