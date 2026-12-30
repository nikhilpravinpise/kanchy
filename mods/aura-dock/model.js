// What the agents window shows, worked out from what Claude Code records. No Herdr calls here,
// so `node --test` covers it.

export const projectSlug = (cwd) => String(cwd ?? "").replace(/[^a-zA-Z0-9]/g, "-");

/** Claude's project folders, the likeliest for a session in `cwd` first. */
export function byLikelihood(dirs, cwd) {
  const slug = projectSlug(cwd).toLowerCase();
  const rank = (dir) => {
    const name = dir.toLowerCase();
    return name === slug ? 0 : name.startsWith(`${slug}--claude-worktrees-`) ? 1 : 2;
  };
  return [...dirs].sort((a, b) => rank(a) - rank(b));
}

/** Has the Spotify reader stopped writing the time (ms) it was last alive? */
export const readerGone = (beat, now) => now - (Number(beat) || 0) > 10_000;

/** One word for a row of `claude agents --json --all`. */
export function agentState(a) {
  if (a.status === "busy") return "working";
  if (a.status === "waiting" || a.state === "blocked") return "needs you";
  if (a.status) return "idle";
  return a.state === "failed" ? "failed" : "done";
}

const RANK = { working: 0, "needs you": 1, idle: 2 };

/** Every live agent, working first, then the newest `finished` ones that are over. */
export function parents(list, finished = 8) {
  const all = list.filter((a) => a.sessionId).map((a) => ({ ...a, key: a.id ?? a.sessionId, shows: agentState(a) }));
  const newest = (a, b) => (b.startedAt ?? 0) - (a.startedAt ?? 0);
  const live = all.filter((a) => a.shows in RANK).sort((a, b) => RANK[a.shows] - RANK[b.shows] || newest(a, b));
  return [...live, ...all.filter((a) => !(a.shows in RANK)).sort(newest).slice(0, finished)];
}

export function subagentState(meta, parentState) {
  if (meta.finished) return "done";
  return parentState === "done" || parentState === "failed" ? "stopped" : "working";
}

const clip = (text, max) => (text.length > max ? text.slice(0, max) + "…" : text);

function toolLine(name, input = {}) {
  const what = input.command ?? input.cmd ?? input.cmds?.[0] ?? input.file_path ?? input.pattern ?? input.query ?? input.url
    ?? input.description ?? "";
  const line = String(what).split("\n").find((l) => l.trim() && !l.trim().startsWith("#")) ?? "";
  return clip(`${name}  ${line}`.trim(), 160);
}

/** The last `limit` things of a subagent transcript (JSON lines). */
export function entries(jsonl, limit = 60) {
  const out = [];
  for (const line of jsonl.split("\n")) {
    let record;
    try {
      record = JSON.parse(line);
    } catch {
      continue; // blank, or a line still being written
    }
    const content = record.message?.content;
    if (record.type === "user" && typeof content === "string" && !out.length) {
      out.push({ kind: "task", text: clip(content, 600) });
    }
    if (record.type !== "assistant" || !Array.isArray(content)) continue;
    for (const block of content) {
      if (block.type === "text" && block.text.trim()) out.push({ kind: "text", text: clip(block.text.trim(), 1500) });
      else if (block.type === "tool_use" && block.name === "SubagentHandback") {
        const report = block.input?.report ?? Object.values(block.input ?? {})[0] ?? "";
        out.push({ kind: "result", text: clip(String(report), 3000) });
      } else if (block.type === "tool_use") out.push({ kind: "tool", text: toolLine(block.name, block.input) });
    }
  }
  return out.slice(-limit);
}

/** How to show a background job without setting it working again. */
export function attachCommands(job) {
  return { stop: job.status || job.pid ? null : ["stop", job.id], argv: ["claude", "attach", job.id] };
}
