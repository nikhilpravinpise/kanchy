// Aura's own pieces, chosen by props.part: "switch" (Sessions or Inbox), "now" (Spotify) and
// "agents" (the floating window of subagents and background jobs).
import { div, image, svg, View } from "gpui-kit";
import { h_flex, ScrollHandle, v_flex } from "gpui-base";
import * as fs from "fs/promises";
import {
  appHome, checking, closeOverlay, exec, home, layout, nextCommand, openOverlay, props, readTextFile, run, setShared, shared, theme,
  window,
} from "herdr";
import { attachCommands, byLikelihood, entries, parents, readerGone, subagentState } from "./model.js";

const DIR = "mods/aura-dock";
const WINDOW = { mod: "aura-dock", kind: "window", key: "aura-agents", width: 920, height: 560, props: { part: "agents" } };
const OPEN = "aura-dock.agents-window"; // the open window's id, so the key can close it
const stop = (_event, cx) => cx.stop_propagation();

function find(node, id) {
  if (!node) return null;
  if (node.id === id) return node;
  for (const child of node.children ?? []) {
    const hit = find(child, id);
    if (hit) return hit;
  }
  return null;
}

const colour = (t, state) => ({ working: t.working, "needs you": t.blocked, failed: t.blocked, done: t.done, idle: t.idle }[state] ?? t.dim);
const dot = (t, state) => div().w(7).h(7).flex_shrink_0().rounded(4).bg(colour(t, state))
  .when(state === "working", (el) => el.loop("opacity", { from: 0.35, to: 1, period: 1300 }));

export default class AuraDock extends View {
  init(given, cx) {
    // Read once: props() in a later callback can answer for another copy.
    const own = (given && Object.keys(given).length ? given : props()) || {};
    this.part = own.part ?? "now";
    this.overlay = own.overlay;
    this.width = 268;
    if (this.part === "now") this.startMusic(cx);
    if (this.part === "agents") this.startAgents(cx);
  }

  // ---- Spotify ----

  startMusic(cx) {
    this.data = `${appHome()}/data/aura-dock`;
    this.track = null;
    this.sent = 0;
    this.launched = 0;
    if (checking()) return;
    setShared(OPEN, null); // an id left by a restart would make the key close nothing
    cx.spawn(async (cx) => this.listen(cx));
    cx.timer.every(1000, (cx) => cx.spawn(async (cx) => this.listen(cx)));
    cx.spawn(async (cx) => {
      for (;;) {
        if ((await nextCommand()) !== "agents") continue;
        if (shared(OPEN)) closeOverlay(shared(OPEN));
        else openOverlay(WINDOW);
      }
    });
  }

  async listen(cx) {
    if (window()?.visible === false) return; // the reader stops by itself when not asked for
    await fs.mkdir(this.data, { recursive: true });
    await fs.writeFile(`${this.data}/active`, "on");
    const beat = await readTextFile(`${this.data}/alive`).catch(() => null);
    if (readerGone(beat, Date.now()) && Date.now() - this.launched > 10000) {
      this.launched = Date.now();
      exec("powershell.exe", ["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",
        "-File", `${appHome()}/${DIR}/now-playing.ps1`, "-Launch"]).catch(() => {});
    }
    const text = (await readTextFile(`${this.data}/track.json`)) ?? "";
    if (text === this.text) return;
    this.text = text;
    try {
      this.track = JSON.parse(text);
    } catch {
      return;
    }
    cx.notify();
  }

  ask(action) {
    return (_event, cx) => cx.spawn(async () => fs.writeFile(`${this.data}/request-${Date.now()}-${++this.sent}.txt`, action));
  }

  button(t, id, icon, onClick, strong) {
    return h_flex().id(id).w(26).h(26).flex_shrink_0().items_center().justify_center().rounded(13)
      .when(strong, (el) => el.bg(t.accent))
      .hover((s) => s.bg(strong ? t.accent : t.hover))
      .on_click(onClick)
      .child(svg(`${DIR}/${icon}.svg`).w(12).h(12).text_color(strong ? t.accent_foreground : t.muted));
  }

  renderMusic(t) {
    const track = this.track, narrow = this.width < 120;
    const play = this.button(t, "toggle", track?.playing ? "pause" : "play", this.ask("toggle"), true);
    const root = h_flex().size_full().items_center().bg(t.chrome).gap(8).px(narrow ? 0 : 12)
      .on_size_change((size, cx) => { this.width = size.width; cx.notify(); });
    if (!track?.title) {
      return root.justify_center().child(
        h_flex().id("open-spotify").h(28).px(10).items_center().rounded(8).text_size(12).text_color(t.dim)
          .hover((s) => s.bg(t.hover).text_color(t.foreground))
          .on_click((_e, cx) => cx.spawn(async () => exec("explorer.exe", ["spotify:"]).catch(() => {})))
          .child(narrow ? "♪" : "Open Spotify"));
    }
    if (narrow) return root.justify_center().child(play);
    const cover = track.cover
      ? image(`data/aura-dock/${track.cover}`).w(38).h(38).rounded(8)
      : div().w(38).h(38).rounded(8).bg(t.raised);
    return root.child(div().flex_shrink_0().child(cover))
      .child(v_flex().flex_1().min_w(0)
        .child(div().text_size(12).text_color(t.foreground).truncate().child(track.title))
        .child(div().text_size(11).text_color(t.dim).truncate().child(track.artist ?? "")))
      .child(h_flex().flex_shrink_0().gap(2).items_center()
        .child(this.button(t, "previous", "previous", this.ask("previous")))
        .child(play)
        .child(this.button(t, "next", "next", this.ask("next"))));
  }

  // ---- Sessions / Inbox ----

  renderSwitch(t) {
    const active = find(layout(), "lists-stack")?.active ?? "sidebar-lists";
    const narrow = this.width < 120;
    const segment = (child, label, short) => h_flex().id(`show-${child}`).flex_1().h(24).items_center().justify_center()
      .rounded(6).text_size(11)
      .text_color(active === child ? t.foreground : t.dim)
      .when(active === child, (el) => el.bg(t.selected))
      .hover((s) => s.bg(t.hover))
      .on_click(() => run("layout.select", { stack: "lists-stack", child }))
      .child(narrow ? short : label);
    return h_flex().size_full().items_center().bg(t.chrome).px(narrow ? 4 : 10)
      .on_size_change((size, cx) => { this.width = size.width; cx.notify(); })
      .child(h_flex().flex_1().gap(2).p(2).rounded(8).border(1).border_color(t.border)
        .child(segment("sidebar-lists", "Sessions", "S"))
        .child(segment("inbox", "Inbox", "I")));
  }

  // ---- the agents window ----

  startAgents(cx) {
    this.list = [];
    this.subs = {};
    this.picked = null;
    this.log = [];
    this.error = null;
    this.metas = new Map();
    this.folders = new Map();
    this.scroll = ScrollHandle.new();
    this.handle = cx.focus_handle();
    if (checking()) return;
    this.handle.focus(); // Esc closes
    setShared(OPEN, this.overlay);
    cx.spawn(async (cx) => this.refresh(cx));
    cx.timer.every(3000, (cx) => cx.spawn(async (cx) => this.refresh(cx)));
  }

  async close() {
    if (this.part === "agents" && shared(OPEN) === this.overlay) setShared(OPEN, null);
  }

  /** Where this session's subagents are recorded (a worktree job files them elsewhere), or null. */
  async folder(parent, dirs) {
    let found = this.folders.get(parent.sessionId);
    if (found) return found;
    for (const dir of byLikelihood(dirs, parent.cwd)) {
      found = `${home()}/.claude/projects/${dir}/${parent.sessionId}/subagents`;
      if (await fs.exists(found)) {
        this.folders.set(parent.sessionId, found);
        return found;
      }
    }
    return null;
  }

  async refresh(cx) {
    if (shared(OPEN) !== this.overlay) setShared(OPEN, this.overlay); // a reload of the dock cleared it
    if (this.busy || window()?.visible === false) return;
    this.busy = true;
    try {
      const result = await exec("claude", ["agents", "--json", "--all"], { timeout: 20000 });
      if (result.code !== 0) throw new Error(result.stderr.trim() || "claude agents failed");
      this.list = parents(JSON.parse(result.stdout), 12);
      const subs = {};
      const dirs = await fs.readdir(`${home()}/.claude/projects`);
      await Promise.all(this.list.map(async (parent) => { subs[parent.key] = await this.subagents(parent, dirs); }));
      this.subs = subs;
      this.error = null;
      await this.readPicked();
    } catch (error) {
      this.error = String(error.message ?? error);
    } finally {
      this.busy = false;
      cx.notify();
    }
  }

  async subagents(parent, dirs) {
    const folder = await this.folder(parent, dirs);
    if (!folder) return [];
    const out = [];
    for (const name of await fs.readdir(folder)) {
      if (!name.endsWith(".meta.json")) continue;
      const id = name.slice(0, -".meta.json".length), path = `${folder}/${name}`;
      let meta = this.metas.get(path);
      if (!meta?.finished) {
        try {
          meta = JSON.parse((await readTextFile(path)) ?? "{}");
        } catch {
          continue; // being written
        }
        this.metas.set(path, meta);
      }
      out.push({ id, name: meta.description ?? meta.agentType ?? id, type: meta.agentType, state: subagentState(meta, parent.shows), log: `${folder}/${id}.jsonl` });
    }
    return out.sort((a, b) => (a.state === "working" ? 0 : 1) - (b.state === "working" ? 0 : 1) || a.name.localeCompare(b.name));
  }

  selected() {
    const [key, sub] = this.picked ?? [this.list[0]?.key, null];
    const parent = this.list.find((p) => p.key === key) ?? this.list[0];
    return [parent, (this.subs[parent?.key] ?? []).find((s) => s.id === sub)];
  }

  /** Is the log scrolled to its newest entry? */
  atEnd() {
    const top = this.scroll.offset().y, height = this.scroll.viewport_size().height;
    return top + height >= this.scroll.content_size().height - 24;
  }

  async readPicked(follow = this.atEnd()) {
    const [, sub] = this.selected();
    if (!sub) return void (this.log = []);
    // fs.readFile: readTextFile refuses files over 1 MiB, which a busy agent's log passes.
    this.log = await fs.readFile(sub.log, "utf8").then(entries, (error) => [{ kind: "task", text: `Cannot read the log: ${error.message ?? error}` }]);
    if (follow && this.log.length) this.scroll.scroll_to_item(this.log.length - 1);
  }

  pick(key, sub = null) {
    return (_event, cx) => {
      this.picked = [key, sub];
      this.log = [];
      cx.notify();
      cx.spawn(async (cx) => { await this.readPicked(true); cx.notify(); });
    };
  }

  open(parent) {
    return (_event, cx) => cx.spawn(async () => {
      // Asked again now: the list on screen is seconds old, and a job that came back must not be stopped.
      const now = await exec("claude", ["agents", "--json", "--all"], { timeout: 20000 })
        .then((r) => JSON.parse(r.stdout).find((a) => a.id === parent.id), () => null);
      const { stop: before, argv } = attachCommands(now ?? { ...parent, status: "unknown" });
      if (before) await exec("claude", before, { timeout: 20000 }).catch(() => {});
      run("tab.new", { folder: parent.cwd, argv, name: parent.name, focus: true });
      closeOverlay(this.overlay);
    });
  }

  row(t, id, on, indent) {
    return h_flex().id(id).w_full().h(indent ? 26 : 30).flex_shrink_0().items_center().gap(8).rounded(7)
      .pl(indent ? 26 : 10).pr(8)
      .when(on, (el) => el.bg(t.selected))
      .hover((s) => s.bg(on ? t.selected : t.hover))
      .on_mouse_down("left", stop);
  }

  renderAgents(t) {
    const [parent, sub] = this.selected();
    const count = (state) => this.list.filter((p) => p.shows === state).length;
    const summary = [["working", "working"], ["needs you", "need you"]]
      .filter(([state]) => count(state)).map(([state, word]) => `${count(state)} ${word}`).join(" · ");
    const header = h_flex().w_full().h(44).flex_shrink_0().items_center().gap(10).px(14).border_b(1).border_color(t.border)
      .child(div().text_size(14).font_semibold().text_color(t.foreground).child("Agents"))
      .child(div().flex_1().text_size(12).text_color(t.dim).child(summary))
      .child(h_flex().id("close").w(26).h(26).items_center().justify_center().rounded(7).text_size(16).text_color(t.muted)
        .hover((s) => s.bg(t.hover).text_color(t.foreground))
        .on_mouse_down("left", stop)
        .on_click(() => closeOverlay(this.overlay))
        .child("×"));

    const rows = [];
    for (const p of this.list) {
      rows.push(this.row(t, `job-${p.key}`, parent?.key === p.key && !sub, false)
        .on_click(this.pick(p.key))
        .child(dot(t, p.shows))
        .child(div().flex_1().min_w(0).text_size(12.5).text_color(p.status ? t.foreground : t.muted).truncate().child(p.name ?? p.key))
        .child(div().flex_shrink_0().text_size(10.5).text_color(t.dim).child(p.kind === "interactive" ? "tab" : p.shows)));
      for (const s of this.subs[p.key] ?? []) {
        rows.push(this.row(t, `sub-${p.key}-${s.id}`, parent?.key === p.key && sub?.id === s.id, true)
          .on_click(this.pick(p.key, s.id))
          .child(dot(t, s.state))
          .child(div().flex_1().min_w(0).text_size(12).text_color(s.state === "working" ? t.foreground : t.muted).truncate().child(s.name)));
      }
    }

    const style = {
      task: (e) => div().p(10).rounded(8).bg(t.raised).text_size(12).text_color(t.muted).child(e.text),
      text: (e) => div().text_size(12.5).text_color(t.foreground).child(e.text),
      tool: (e) => div().text_size(11.5).font_family("JetBrains Mono").text_color(t.dim).truncate().child(`→ ${e.text}`),
      result: (e) => div().p(10).rounded(8).border(1).border_color(t.done).text_size(12.5).text_color(t.foreground).child(e.text),
    };
    let detail;
    if (!parent) {
      detail = [div().text_size(12.5).text_color(t.dim).child(this.error ?? "No agents yet.")];
    } else if (sub) {
      detail = this.log.map((e) => style[e.kind](e));
    } else {
      const own = this.subs[parent.key] ?? [];
      detail = [
        div().text_size(12).text_color(t.dim).child(parent.cwd),
        div().text_size(12.5).text_color(t.muted)
          .child(own.length ? `${own.length} subagent${own.length === 1 ? "" : "s"}, listed under it` : "No subagents"),
      ];
      if (parent.id) {
        detail.push(h_flex().child(h_flex().id("open").h(30).px(14).items_center().rounded(8).bg(t.accent)
          .text_size(12.5).text_color(t.accent_foreground)
          .on_mouse_down("left", stop)
          .on_click(this.open(parent))
          .child("Open in a tab")));
      }
    }

    return v_flex().size_full().bg(t.popover)
      .track_focus(this.handle)
      .on_key_down((event, cx) => {
        if (event.key !== "escape") return;
        cx.stop_propagation();
        closeOverlay(this.overlay);
      })
      .child(header)
      .child(h_flex().flex_1().min_h(0).w_full()
        .child(v_flex().w(320).h_full().flex_shrink_0().border_r(1).border_color(t.border)
          .child(v_flex().id("rows").size_full().p(6).gap(1).overflow_y_scrollbar().children(rows)))
        .child(v_flex().flex_1().min_w(0).h_full()
          .child(v_flex().w_full().px(16).py(10).gap(2).border_b(1).border_color(t.border)
            .child(div().text_size(13).font_semibold().text_color(t.foreground).truncate().child(sub?.name ?? parent?.name ?? "Agents"))
            .child(div().text_size(11).text_color(t.dim).child(sub ? `${sub.type ?? "subagent"} · ${sub.state}` : parent?.shows ?? "")))
          .child(v_flex().id(`detail-${parent?.key}-${sub?.id}`).flex_1().min_h(0).p(16).gap(10).overflow_y_scrollbar()
            .track_scroll(this.scroll)
            .on_mouse_down("left", stop)
            .children(detail))));
  }

  render() {
    const t = theme();
    if (this.part === "switch") return this.renderSwitch(t);
    if (this.part === "agents") return this.renderAgents(t);
    return this.renderMusic(t);
  }
}
