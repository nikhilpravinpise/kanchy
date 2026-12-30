# Kanchy

A near-black window for running several coding agents at once, with 5-hour usage bars, live subagent logs, an inbox, files, Git, search and your music around the terminals. Built on Factory by Tony Park and Herdr Power Tools by Stefano Ginella.

![Kanchy](preview.png)

The layout is named `aura`. Besides `layouts/aura.json` and `mods/`, copy **`layouts/aura.svg`** (its picture in the layout list) and **`themes/factory.json`** (without it the colours fall back to yours), and merge `keys.json`. `python install.py` does all of it and never overwrites. Nearly all the mods are other people's work: keep `licenses/`, `SOURCES.md` and the notices in the files with any copy you pass on.

## What you see

Left to right: the sidebar (268px, `#0a0a0a`), the work area (`#050505`), and a panel (368px) that starts hidden. Labels are Geist, numbers Geist Mono, terminals JetBrains Mono. The accent is `#ee6018`.

**The sidebar, top to bottom**

- **Top row**, 46px: the fold button on the left; back, forward and the window buttons on the right.
- **Actions**, 156px: Home, New session, Agents (with how many are working, and an orange count when some need you), Search, More.
- **Switch**, 34px: a two-part pill, Sessions and Inbox, 11px text. The shown one sits on `#202020`.
- **The list**, all the room left. *Sessions*: `WORKSTREAMS` with an 18px coloured initial, name, branch, status dot and age for each space; then sessions grouped by age. *Inbox*: a card per agent with its project, title, branch, icon and state, the ones asking for something first.
- **Usage**, 62px and growing with the rows: a line each for "Claude 5h", "Codex 5h" and "Agy Gemini 5h", with a bar, a white mark where even use would be now, and the percentage. Under them, where Claude is heading by the reset.
- **Music**, 56px: a 38px cover, title (12px), artist (11px), then previous, a round orange play or pause button, and next. With nothing playing it says "Open Spotify".
- **Foot**, 60px: your initial and name, an update dot when one waits, the settings gear.

**The work area** shows one of two things.

- **Work**: the tab's terminals as cards (`#0e0e0e`, 1px `#1f1f1f` border, radius 10, 8px gap, 10px inset). The focused card has an orange border. A 30px header is always there: icon, name, folder, status, and buttons to split, zoom and close.
- **Home**: Factory's dusk, a field of orange dots rising from the bottom right, with "What should we work on?" and a box to type a task into.

**The panel** is a card with Files, Changes or Search. **The status line**, 28px along the bottom, has the machine, branch, agent count, the Files and Changes switch, the palette's key and a Quick Actions button.

**The agents window** is a floating 920 x 560. On the left (320px) each agent has a 30px row with a dot, name and state, and its subagents are indented under it in 26px rows. On the right is the picked one: a subagent's task on a raised card, its messages, its tools as dim `→ Read src/limits.ts` lines, and its report in a green outline.

## How it behaves

**Every status**

| Status | Sidebar | Inbox | Agents window |
| --- | --- | --- | --- |
| working | `#d8b64a` dot, fading between 35% and 100% every 1.3s | on its own Working shelf | same dot, "working" |
| blocked | flat `#e2695a` dot, counted in orange beside Agents | "Approval" or "Input", at the top | same dot, "needs you" |
| done | flat `#8fd18f` dot, counted until you look | "Done" | green dot, dim name |
| idle | flat dim dot | no label | grey dot, "idle" |

**Clicks and keys**

- Agents, or `Ctrl+Shift+A`, opens the agents window; the key again, `Esc` or the cross closes it. Clicking a row shows it. It refreshes every 3 seconds.
- "Open in a tab" shows a background job in a new tab. A job whose process is gone is stopped first, so that opening it does not start it working again.
- Sessions and Inbox swap the list, and the choice stays.
- Clicking the word `WORKSTREAMS` folds that list.
- `Ctrl+Shift+H` shows Home, `Ctrl+Shift+J` goes back to work, `Ctrl+Shift+B` folds the sidebar to a rail. On the rail the switch reads S and I, and the music strip is only its play button.
- Files and Changes in the status line show the panel, and hide it when pressed again. `Alt+Shift+F` shows Search in the same place.
- A file opens in the editor beside the terminal. A PDF gets a preview tab of its own.
- `Alt+Shift+U`, or a click on the bars, opens the usage dialog with weekly limits, forecasts, projects and cost.
- `Alt+Shift+G` goes to anything open, `Alt+Shift+O` to a file, `Alt+Q` to Quick Actions.
- Dragging the sidebar's edge resizes it from 44 to 460px.

**The usage bars** show the 5-hour window, never the week, for an agent that has one. After a reset the row says "Awaiting reading" until there is a new figure.

## Built from

**`layouts/aura.json`**: a root row with `"titlebar": "none"`, `"theme": "factory"`, `"terminal_padding": [16, 20]` and `"link_handlers": ["editor-links"]`.

```text
root (row)
  sidebar (column, 268, min 44, max 460)
    sidebar-head     factory-sidebar { part: "head" }    46, drags the window
    sidebar-nav      factory-sidebar { part: "nav" }     156
    dock-switch      aura-dock { part: "switch" }        34
    lists-stack (stack, weight 1)
      sidebar-lists  factory-sidebar { part: "list" }
      inbox          t3-inbox
    usage-side       agent-usage { role: "side" }        62
    dock-now         aura-dock { part: "now" }           56
    sidebar-footer   factory-sidebar { part: "foot" }    60
  work-column (column)
    work-body (row)
      main-stack (stack)
        work         the active tab, header "pane" with reveal "always"
        home         factory-home on halftone.png
      panel (column, 368, hidden)
        panel-body (stack): files, changes, search
                     file-explorer, git-panel, project-search
    status-row       factory-status, quick-actions { part: "status" }   28
    search-keys-row  project-search { keys: true }       0, only takes a key
```

**The mods.** `aura-dock` is Kanchy's own. `factory-sidebar`, `factory-home`, `factory-agents`, `factory-machines`, `factory-more` and `factory-status` are Factory's. `agent-usage`, `editor-links`, `file-editor`, `file-explorer`, `git-diff`, `git-panel`, `go-to`, `go-to-file`, `project-search` and `quick-actions` come with Herdr Power Tools. `preview` is Cria's, `t3-inbox` is JinJieBeWater's. Commits and changes are in `SOURCES.md`. Herdr's own `pane`, `menu`, `picker` and `new-menu` are used as they ship.

**`aura-dock`** is one class whose `props.part` picks what it draws.

- `switch` reads `layout()` for the stack's shown child and runs `layout.select`.
- `now` writes `data/aura-dock/active` every second and reads `track.json` there. When the reader's `alive` time is over 10 seconds old it starts `now-playing.ps1`, which reads Spotify through Windows' `GlobalSystemMediaTransportControlsSessionManager`, saves the cover, and stops 20 seconds after `active` was last written. A button writes a `request-*.txt` file. It also listens for the `aura-dock.agents` command.
- `agents` runs `claude agents --json --all` and reads `~/.claude/projects/<project>/<session>/subagents/*.meta.json` and `.jsonl`. `model.js` turns those into rows and log entries; it has no Herdr calls, so `node --test` covers it.
- From `herdr`: `appHome`, `checking`, `closeOverlay`, `exec`, `home`, `layout`, `nextCommand`, `openOverlay`, `props`, `readTextFile`, `run`, `setShared`, `shared`, `theme`, `window`.
- Art: four small SVG icons.

**Programs it runs:** `claude`, `powershell.exe`, `explorer.exe spotify:`, `node`, `git`, Git's `sh`, `gh` if you have it, and whatever you save in Quick Actions. The preview and Files can also open a file in another program when you ask.

**The network:** off for the usage bars unless you set `agent-usage.claudeQuotaNetwork`, `agent-usage.codexQuotaNetwork` or `agent-usage.agyQuotaNetwork` to true in Herdr's shared settings. `gh`, and fetch, pull and push in the Git panel, use it when they run.

## Watch out

- **Windows only so far.** The music strip cannot work elsewhere, and nothing else was tried there.
- **Copy the theme.** The usual steps for adding a layout copy `layouts/` and `mods/` only.
- **Never write a new `keys.json` with only these keys.** Herdr takes an edited file as yours and stops adding its own shortcuts. Merge into the one that is there, and open Herdr once if there is none.
- **A mod without `"place": "none"` docks itself.** Herdr adds a column for it and writes that into the layout file. Every mod here has it.
- **Pane headers must be `reveal: "always"`.** One that appears on hover covers the editor's and the preview's own buttons.
- **`props()` in a later callback can answer for another copy of the mod**, so `aura-dock` reads it once in `init`.
- **Claude's bar needs a source:** the online check, or `mods/agent-usage/claude-statusline.mjs` as Claude Code's status line. Without either there is no Claude bar. Agy only has the online check. Codex reads its session files.
- **The music buttons are not tested** against a real player.
- **Limits:** the agents window lists every live agent and the newest 12 finished ones, and shows the last 60 entries of a log. Covers over 4 MB are skipped.
- `resume/` is a separate, experimental helper for bringing chats back after a restart. The layout does not use it; don't set it up unless asked.

## Done when

- `herdr-app check` passes for each of the 19 mods.
- After `herdr-app do layout.switch --name aura`, `herdr-app status` says `"layout": "aura"` and `"errors": []`.
- The sidebar shows, in order: actions, the Sessions and Inbox switch, the list, usage, music, your name.
- `Ctrl+Shift+A` opens the agents window and closes it again.
- Clicking Inbox swaps the list for cards, and Sessions brings it back.
- Files and Changes open the panel on the right, with no empty column beside it.
- `Ctrl+Shift+H` shows the dots and the task box; `Ctrl+Shift+J` returns to the terminals.
- `herdr-app do layout.switch --name main` brings the old window back.
