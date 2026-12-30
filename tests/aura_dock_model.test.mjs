import assert from "node:assert/strict";
import { test } from "node:test";
import { agentState, attachCommands, byLikelihood, entries, parents, projectSlug, readerGone, subagentState } from "../mods/aura-dock/model.js";

const job = (over) => ({ id: "a1", sessionId: "s1", kind: "background", name: "one", cwd: "C:\\Work", startedAt: 1, ...over });

test("claude's project folder name for a working folder", () => {
  assert.equal(projectSlug("C:\\Users\\Me\\My Project.v2"), "C--Users-Me-My-Project-v2");
});

test("a job's state is told from what claude reports", () => {
  assert.equal(agentState(job({ status: "busy", state: "working" })), "working");
  assert.equal(agentState(job({ status: "waiting", state: "blocked" })), "needs you");
  assert.equal(agentState(job({ status: "idle", state: "blocked" })), "needs you");
  assert.equal(agentState(job({ status: "idle", state: "done" })), "idle");
  assert.equal(agentState(job({ state: "done" })), "done");
  assert.equal(agentState(job({ state: "failed" })), "failed");
});

test("live agents come first, working before waiting before idle, then the newest finished ones", () => {
  const list = [
    job({ id: "old", state: "done", startedAt: 1 }),
    job({ id: "idle", status: "idle", startedAt: 9 }),
    job({ id: "new", state: "done", startedAt: 5 }),
    job({ id: "busy", status: "busy", startedAt: 2 }),
    job({ id: "wait", status: "waiting", startedAt: 3 }),
    job({ id: undefined, sessionId: "tab", kind: "interactive", status: "busy", startedAt: 1 }),
  ];
  assert.deepEqual(parents(list, 1).map((p) => p.key), ["busy", "tab", "wait", "idle", "new"]);
});

test("a subagent is done, still working, or stopped with its parent", () => {
  assert.equal(subagentState({ finished: true }, "working"), "done");
  assert.equal(subagentState({}, "working"), "working");
  assert.equal(subagentState({}, "idle"), "working");
  assert.equal(subagentState({}, "done"), "stopped");
});

test("a transcript reads as its task, what it said, and what it ran", () => {
  const line = (type, content) => JSON.stringify({ type, message: { role: type, content } });
  const text = [
    line("user", "Find the bug"),
    line("assistant", [{ type: "thinking", thinking: "hidden" }, { type: "text", text: "Looking." }]),
    line("assistant", [{ type: "tool_use", name: "Bash", input: { command: "rg foo\nrg bar" } }]),
    line("user", [{ type: "tool_result", content: "noise" }]),
    line("assistant", [{ type: "tool_use", name: "SubagentHandback", input: { report: "Fixed it." } }]),
    "{half a li",
  ].join("\n");
  assert.deepEqual(entries(text), [
    { kind: "task", text: "Find the bug" },
    { kind: "text", text: "Looking." },
    { kind: "tool", text: "Bash  rg foo" },
    { kind: "result", text: "Fixed it." },
  ]);
  assert.equal(entries(text, 2).length, 2);
  assert.deepEqual(entries(text, 2)[0], { kind: "tool", text: "Bash  rg foo" });
});

test("opening a job whose process is gone stops it first, so attaching does not set it working again", () => {
  assert.deepEqual(attachCommands(job({ status: "idle" })), { stop: null, argv: ["claude", "attach", "a1"] });
  assert.deepEqual(attachCommands(job({ state: "working" })), { stop: ["stop", "a1"], argv: ["claude", "attach", "a1"] });
});

test("a session's folder is looked for under its working folder first, then its worktrees, then anywhere", () => {
  const dirs = ["other", "C--Work-app--claude-worktrees-fix", "c--Work-app", "C--Work-apple"];
  assert.deepEqual(byLikelihood(dirs, "C:\\Work\\app"), ["c--Work-app", "C--Work-app--claude-worktrees-fix", "other", "C--Work-apple"]);
});

test("a tool line says what was run, past comment lines, and reads fastsh's commands", () => {
  const use = (input) => JSON.stringify({ type: "assistant", message: { content: [{ type: "tool_use", name: "Bash", input }] } });
  const lines = entries([use({ command: "# allow-shell\nls -l" }), use({ cmd: "rg foo" }), use({ cmds: ["git status", "git log"] })].join("\n"));
  assert.deepEqual(lines.map((l) => l.text), ["Bash  ls -l", "Bash  rg foo", "Bash  git status"]);
});

test("a job that still has a process is never stopped, and a stale reader is told from a live one", () => {
  assert.equal(attachCommands(job({ pid: 41, state: "working" })).stop, null);
  assert.equal(readerGone("1000", 5000), false);
  assert.equal(readerGone("1000", 20000), true);
  assert.equal(readerGone(null, 20000), true);
});
