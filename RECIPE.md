# Kanchy

A near-black window for running several coding agents at once, with 5-hour usage bars, live subagent logs, an inbox, files, Git, search and your music around the terminals. Built on Factory by Tony Park and Herdr Power Tools by Stefano Ginella.

![Kanchy](preview.png)

## What you see

The layout is named `aura`. Left to right: the sidebar (268px, `#0a0a0a`), the work area (`#050505`), and a panel (368px) that starts hidden. Labels are Geist, numbers Geist Mono, terminals JetBrains Mono. The accent is `#ee6018`.

**The sidebar, top to bottom**

- **Top row**, 46px: the fold button on the left; previous and next workstream arrows and the window buttons on the right.
- **Actions**, 156px: Home, New session, Agents (with how many are working, and an orange count when some need you), Search, More.
- **Switch**, 34px: a two-part pill, Sessions and Inbox, 11px text. The shown one sits on `#202020`.
- **The list**, all the room left.
  - *Sessions*: under `WORKSTREAMS`, a 30px row for each space with an 18px coloured initial, its name, its branch (unless it is main or master), a status dot and an age. Then sessions in 28px rows, grouped by age, with a Settled group at the end.
  - *Inbox*: a card per agent with its project, title, branch, icon and state, the ones asking for something first.
- **Usage**, 62px and growing with the rows: a line each for "Claude 5h", "Codex 5h" and "Agy Gemini 5h", with a bar, a white mark where even use would be now, and the percentage. Under them, where Claude is heading by the reset.
- **Music**, 56px: a 38px cover, title (12px), artist (11px), then previous, a round orange play or pause button, and next. With nothing playing it says "Open Spotify".
- **Foot**, 60px: a 22px circle (your photo, or your initial in `#08120f` on `#6fd1b8`), your home folder's name, an orange dot when an agent needs you, and the settings gear with its own dot when an update waits.

**The work area** shows one of two things.

- **Work**: the tab's terminals as cards (`#0e0e0e`, 1px `#1f1f1f` border, radius 10, 8px gap, 10px inset). The focused card has an orange border. A 30px header is always there: icon, name, folder, status, and buttons to split, zoom and close.
- **Home**: Factory's dusk, a field of orange dots rising from the bottom right, with "What should we work on?" and a box to type a task into.

**The panel** is a card with Files, Changes or Search. **The status line**, 28px along the bottom, has the machine, branch, agent count, the Files and Changes switch, the palette's key and a Quick Actions button.

**The agents window** is a floating 920 x 560. On the left (320px) each agent has a 30px row with a dot, name and state, and its subagents are indented under it in 26px rows. On the right is the picked one: a subagent's task on a raised card, its messages, its tools as dim `→ Read src/limits.ts` lines, and its report in a green outline.

## How it behaves

**Every status**

| Status | Sidebar | Inbox | Agents window |
| --- | --- | --- | --- |
| working | `#d8b64a` dot, fading between 35% and 100% every 1.3s | "Working" and how long, the card at 70% until hovered or in view | same dot, "working" |
| blocked | flat `#e2695a` dot, counted in orange beside Agents | "Approval", "Input", "Failed" or "Needs you", at the top | same dot, "needs you" |
| done | flat `#8fd18f` dot, counted until you look | "Done" | green dot, dim name |
| idle | flat dim dot | the time since it last changed | grey dot, "idle" |

**The agents window**

- Agents, or `Ctrl+Shift+A`, opens it; the key again, `Esc` or the cross closes it. Clicking a row shows it. It refreshes every 3 seconds.
- "Open in a tab" shows a background job in a new tab. A job whose process is gone is stopped first, so that opening it does not start it working again.

**The sidebar**

- Rows and buttons lighten on hover, and most buttons say what they do in a tooltip.
- Sessions and Inbox swap the list, and the choice stays.
- Clicking the word `WORKSTREAMS` folds that list, and it stays folded.
- A click selects a workstream. Dragging one reorders them, with a 2px orange line where it will land. Right-click opens its menu. The `+` makes a new one.
- Hovering a session swaps its age for buttons to settle and close it. Double-click renames it; right-click opens its menu. The heading's filter switches between every workstream and this one.
- In the Inbox, hovering a card shows its details and offers Settle and Snooze; right-click opens a menu; cards can be dragged to reorder or pin them, and slide into place.
- Click the foot's circle to choose a photo from a file picker. Right-click it to get the initial back.
- Dragging the sidebar's edge resizes it from 44 to 460px. `Ctrl+Shift+B` folds it to a rail, where the switch reads S and I, the music strip is only its play button, and `»` unfolds it.

**Everywhere else**

- `Ctrl+Shift+H` shows Home and `Ctrl+Shift+J` goes back to work. Picking a tab while Home shows also goes back. Type a task, choose an agent and a folder, press Enter.
- Files and Changes in the status line show the panel, and hide it when pressed again. `Alt+Shift+F` shows Search in the same place.
- The agent count in the status line opens Herdr's own list of agents.
- A file opens in the editor beside the terminal. A PDF gets a preview tab of its own.
- `Alt+Shift+U`, or a click on the bars, opens the usage dialog with weekly limits, forecasts, projects and cost. Hovering a bar says how much is used and how old the reading is.
- `Alt+Shift+G` goes to anything open, `Alt+Shift+O` to a file, `Alt+Q` to Quick Actions.

**The usage bars** show the 5-hour window, never the week, for an agent that has one. After a reset the row says "Awaiting reading" until there is a new figure.

## Built from

### Start from these

| Take | From | Commit |
| --- | --- | --- |
| `mods/factory-*`, `themes/factory.json`, `layouts/aura.svg`, the base of the layout | `github.com/realtonypark/herdr-factory` (MIT) | `e87c964` |
| `agent-usage`, `editor-links`, `file-editor`, `file-explorer`, `git-diff`, `git-panel`, `go-to`, `go-to-file`, `project-search`, and `quick-actions` (Douglas Cunha's, MIT), from `packages/` | `github.com/stefanoginella/herdr-powertools` (Apache-2.0) | `ac48316` |
| `cria-file-preview`, renamed to `mods/preview` | `github.com/gsydler/herdr-cria` (Apache-2.0) | `382ec64` |
| `mods/t3-inbox` | `github.com/JinJieBeWater/herdr-t3-inbox` (Apache-2.0) | `cb0282d` |
| the Spotify reader behind `aura-dock/now-playing.ps1` | `github.com/jccidc/hatchery-for-herdr` (MIT) | `40356bf` |

Keep each one's licence and notices with any copy you pass on. `aura-dock` is Kanchy's own.

### Change these

- **`factory-sidebar`**: the Agents row opens `{ mod: "aura-dock", kind: "window", key: "aura-agents", width: 920, height: 560, props: { part: "agents" } }`. The Workstreams heading folds its list and remembers it in `localStorage`. The foot's circle takes a photo: `pickFiles`, then `powershell.exe -NoProfile -ExecutionPolicy Bypass -File avatar.ps1 -Source <picture> -Folder <app home>/data/factory-sidebar`. The script turns the picture upright by its EXIF orientation, crops the middle square, saves it at 88px under a new name each time, deletes the older copy and prints the name. The mod keeps the path in `shared("factory.avatar")`, draws it with `image(path).size(22).rounded_full()`, and sets the key to `null` on right-click.
- **`file-editor`**: a PDF opens in its own `preview` tab.
- **`preview`**: rename the folder and every mention of `cria-file-preview`, because the pane header shows the folder's name.
- **`t3-inbox`**: run `sh` through Git's copy, since Windows has none, and set `"place": "none"`.
- **`agent-usage`**: read Claude's five-hour window as well as its week, and show only each agent's 5-hour window in the sidebar, with Claude's forecast below. The dialog keeps the weekly figures.

### The layout

`layouts/aura.json` is a root row with `"titlebar": "none"`, `"theme": "factory"`, `"terminal_padding": [16, 20]` and `"link_handlers": ["editor-links"]`.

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

Not named in the layout but needed: `factory-more` (the More popup), `factory-agents` and `factory-machines` (Home's pickers), `file-editor` (opened by `editor-links` and Files), `preview`, `git-diff` (from the Git panel), `go-to` and `go-to-file` (from their keys). Herdr's own `agents`, `menu`, `picker` and `new-menu` are used as they ship, and icons come from its `workspace-chrome`, `tabs`, `files` and `pane`.

**`aura-dock`** is one class whose `props.part` picks what it draws.

- `switch` reads `layout()` for the stack's shown child and runs `layout.select`.
- `now` writes `data/aura-dock/active` every second and reads `track.json` there. When the reader's `alive` time is over 10 seconds old it starts `now-playing.ps1`, which reads Spotify through Windows' `GlobalSystemMediaTransportControlsSessionManager`, saves the cover, and stops 20 seconds after `active` was last written. A button writes a `request-*.txt` file. It also listens for the `aura-dock.agents` command.
- `agents` runs `claude agents --json --all` and reads `~/.claude/projects/<project>/<session>/subagents/*.meta.json` and `.jsonl`. `model.js` turns those into rows and log entries; it has no Herdr calls, so `node --test` covers it.
- Its art is four small SVG icons.

### Theme

`themes/factory.json`:

```json
{
  "background": "#0e0e0e", "foreground": "#e8e6e3", "selection": "#2a2420", "cursor": "#ee6018",
  "ansi": ["#3d3a39", "#e2695a", "#8fd18f", "#d8b64a", "#7aa7d6", "#c39ac9", "#6fd1b8", "#d6d3d2",
           "#5c5855", "#f2826d", "#a6dfa6", "#e7ca6a", "#93b9e4", "#d6b0dc", "#8be0c8", "#f5f3f1"],
  "colors": {
    "background": "#0e0e0e", "canvas": "#050505", "chrome": "#0a0a0a", "surface": "#121212",
    "popover": "#151515", "raised": "#1a1a1a", "hover": "#191919", "selected": "#202020",
    "border": "#1f1f1f", "input": "#2e2e2e", "foreground": "#f2f2f2", "muted": "#a49d9a",
    "dim": "#918b86", "accent": "#ee6018", "accent_foreground": "#0a0a0a", "solid": "#ee6018",
    "solid_foreground": "#0a0a0a", "selection": "#2a2420", "working": "#d8b64a",
    "blocked": "#e2695a", "done": "#8fd18f", "idle": "#8a8380", "unknown": "#8a8380"
  }
}
```

### Keys

- Everywhere: `alt-shift-g` `mod.open:go-to`, `alt-shift-o` `mod.open:go-to-file`, `alt-shift-f` `project-search.toggle`, `f4` and `shift-f4` `project-search.next` and `prev`, `alt-q` `mod.open:quick-actions`, `alt-shift-u` `mod.open:agent-usage`, `alt-shift-z` `file-explorer.undo`, `ctrl-shift-a` `aura-dock.agents`.
- While `aura` shows: `ctrl-shift-h` and `ctrl-shift-j` run `layout.select` on `main-stack` (`home`, `work`), `ctrl-shift-b` is `factory-status.toggle-sidebar`.
- The editor, Files, Search, Quick Actions and the two go-to mods have keys of their own; take theirs.

### What it calls and runs

- **From `herdr`:** `agents`, `appHome`, `checking`, `closeOverlay`, `exec`, `focused`, `hc`, `home`, `keys`, `knownAgents`, `layout`, `layoutOptions`, `machines`, `nextCommand`, `notify`, `openOverlay`, `panes`, `pickFiles`, `pickFolder`, `props`, `readTextFile`, `run`, `setAgentOrder`, `setShared`, `settings`, `shared`, `spaces`, `terminals`, `theme`, `updates`, `watchFolder`, `window`, `writeTextFile`.
- **Commands:** `agent.focus`, `app.help`, `app.palette`, `app.settings`, `app.whats_new`, `layout.hide`, `layout.resize`, `layout.select`, `layout.show`, `mod.open`, `pane.close`, `pane.focus`, `pane.go`, `pane.rename`, `pane.split`, `pane.zoom`, `space.move`, `space.new`, `space.next`, `space.prev`, `space.select`, `tab.close`, `tab.new`, `tab.rename`, `tab.select`, `tab.settle`, `tab.unsettle`, `terminal.open`, `window.close`, `window.maximize`, `window.minimize`.
- **Programs on Windows:** `claude`, `powershell.exe` (music and photo), `explorer.exe spotify:`, `node`, `git`, Git's `sh`, `gh` if you have it, `herdr-app`, `codex` or `copilot` if you pick one to write a commit message, and whatever you save in Quick Actions. The preview and Files can also open a file in another program when you ask.
- **The network:** off for the usage bars unless you set `agent-usage.claudeQuotaNetwork`, `agent-usage.codexQuotaNetwork` or `agent-usage.agyQuotaNetwork` to true in Herdr's shared settings. `gh`, and fetch, pull and push in the Git panel, use it when they run.

## Watch out

- **Installing this copy:** besides `layouts/aura.json` and `mods/`, copy `layouts/aura.svg` (its picture in the layout list) and `themes/factory.json` (without it the colours fall back to yours), and merge `keys.json`. `python install.py` does all of it and never overwrites.
- **Windows only so far.** The music strip and the photo use `powershell.exe`, and nothing else was tried elsewhere.
- **Never write a new `keys.json` with only these keys.** Herdr takes an edited file as yours and stops adding its own shortcuts. Merge into the one that is there, and open Herdr once if there is none.
- **A mod without `"place": "none"` docks itself.** Herdr adds a column for it and writes that into the layout file. Every mod here has it.
- **Pane headers must be `reveal: "always"`.** One that appears on hover covers the editor's and the preview's own buttons.
- **`props()` in a later callback can answer for another copy of the mod**, so `aura-dock` reads it once in `init`.
- **A picture can only be drawn from inside Herdr's folder**, and there is no way to crop one while drawing it. That is why the photo is copied and cut square first.
- **`herdr-app check` writes `gpui-kit.d.ts` and `jsconfig.json` into the mod's folder.** Leave them out of what you share.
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
- Clicking the circle beside your name opens a file picker, and the chosen picture shows round; right-click brings the initial back.
- `herdr-app do layout.switch --name main` brings the old window back.
