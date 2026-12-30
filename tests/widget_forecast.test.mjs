// The sidebar meter's bottom line is Claude's forecast (a change to the agent-usage mod).
import { test } from "node:test";
import assert from "node:assert/strict";
import { widgetForecast } from "../mods/agent-usage/limits.js";

const row = (agent, extra = {}) => ({ agent, level: "ok", old: false, order: 1, words: `${agent} words`, ...extra });

test("the bottom line is Claude's even when every row will last", () => {
  const rows = [row("codex", { order: 0 }), row("claude"), row("agy:gemini")];
  assert.equal(widgetForecast(rows, null).agent, "claude");
});

test("hovering another row previews that row", () => {
  const rows = [row("claude"), row("codex")];
  assert.equal(widgetForecast(rows, "codex").agent, "codex");
});

test("without a Claude reading the other rows decide", () => {
  const rows = [row("codex"), row("agy:gemini")];
  assert.equal(widgetForecast(rows, null).words, "both will last");
});

test("a stale Claude reading does not hide the others", () => {
  const rows = [row("claude", { old: true }), row("codex", { level: "tight" })];
  assert.equal(widgetForecast(rows, null).agent, "codex");
});
