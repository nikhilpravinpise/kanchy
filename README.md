<div align="center">

# Kanchy

**Your agents, your code, your limits and your music. One dark window.**

A layout for the [Herdr](https://herdr.dev) desktop app, tested on Windows.

![The Kanchy window: a dark sidebar with workstreams, sessions, usage bars and a song, beside three terminals](preview.png)

</div>

> Built on **[Factory](https://github.com/realtonypark/herdr-factory)** by Tony Park: the sidebar, home screen, dusk artwork and colours are theirs. The code tools come from **[Herdr Power Tools](https://github.com/stefanoginella/herdr-powertools)** by Stefano Ginella. Kanchy puts them together with a few others and adds an agents window, a music strip and a 5-hour usage meter. [Everyone who made this](#credits).

## Get it

Tell your agent:

```text
Read ~/.config/herdr-app/AGENTS.md, then add herdr.dev/layouts/nikhilpravinpise/kanchy
```

If that page is not up yet, give it `https://github.com/nikhilpravinpise/kanchy` instead. The layout is called `aura`.

Or do it yourself. Open Herdr once first, so it has written its own keys, then:

```sh
git clone https://github.com/nikhilpravinpise/kanchy
cd kanchy
python install.py
herdr-app do layout.switch --name aura
```

The installer never overwrites. If you already have a different mod under one of these names it copies nothing and tells you which; `--replace` moves yours aside first. A key you already use keeps its binding.

**Go back any time:** `herdr-app do layout.switch --name main`

## What you get

### See what every agent is doing

`Ctrl+Shift+A` opens the agents window: Claude Code sessions, background jobs, and the subagents under each one. Pick a subagent to read its log as it works, or open a background job in a tab.

![The agents window, with one subagent's log open](docs/agents.png)

### Know when you will hit the limit

The bars in the sidebar are your **5-hour** quotas for Claude, Codex and Agy. The white mark is where even use would put you by now, and the line below says where Claude is heading.

<img src="docs/dock.png" width="420" alt="Three usage bars, a forecast, and a song with its controls">

`Alt+Shift+U` opens the full picture: weekly limits, forecasts, projects, models and cost at API prices.

![The usage dialog](docs/usage.png)

### Review and edit without leaving

Files, Changes and Search share one panel on the right. Diffs, an editor and a preview for PDFs, Markdown, images, tables and JSON open beside your terminals.

![A diff next to the Git panel](docs/changes.png)

| Editor | PDF preview |
| --- | --- |
| ![The editor](docs/editor.png) | ![A PDF in the preview](docs/pdf.png) |

### Start from a calm screen

`Ctrl+Shift+H` brings up Factory's home screen. Type a task, choose an agent and a folder, press Enter.

![The home screen](docs/home.png)

### Switch to an inbox when it gets busy

One click swaps the session list for cards, with the agents that want something at the top.

<details><summary>Show the inbox</summary>

![The inbox in the sidebar](docs/inbox.png)

</details>

### Put your face on it

Click the circle beside your name, at the bottom of the sidebar, and pick a picture. Right-click it to get your initial back.

Everything in these pictures is made up: the projects, the numbers, the sessions and the song.

## Keys

| Key | Does |
| --- | --- |
| `Ctrl+Shift+A` | agents window |
| `Ctrl+Shift+H` / `Ctrl+Shift+J` | home / back to work |
| `Ctrl+Shift+B` | fold the sidebar |
| `Alt+Shift+G` | go to a space, tab, agent or terminal |
| `Alt+Shift+O` | go to a file |
| `Alt+Shift+F` | search the project |
| `F4` / `Shift+F4` | next / previous search result |
| `Alt+Q` | quick actions |
| `Alt+Shift+U` | usage |
| `Alt+Shift+Z` | undo the last file operation in Files |

The editor, Files and Search have keys of their own while they are focused; [`keys.json`](keys.json) has them all.

## What you need

- Windows and the Herdr desktop app. Built and tested on Windows 11 with Herdr 0.1.21. Anything else is untested, and the music strip is Windows only.
- Git for Windows, Node.js (usage) and Python 3 (the installer and the restart helper).
- Claude Code for the agents window. Codex and Agy only if you want their bars. `gh` for pull requests in the Git panel.

## The usage bars

Nothing goes online for the bars unless you turn it on. Without that, you see what is already on your computer:

| Agent | Without online checks | Live figure |
| --- | --- | --- |
| Codex | from its session files, so as fresh as your last turn | `agent-usage.codexQuotaNetwork` |
| Claude | only with the status line helper, [`claude-statusline.mjs`](mods/agent-usage/claude-statusline.mjs) | `agent-usage.claudeQuotaNetwork` |
| Agy | none | `agent-usage.agyQuotaNetwork` |

These are Herdr shared settings and are off by default. To turn one on, close Herdr and add it to `~/.config/herdr-app/shared.json`, for example `"agent-usage.claudeQuotaNetwork": true`. They ask through the agent you are already signed in to. An agent without a 5-hour limit shows its weekly bar.

## What it runs and reads

Mods run with your rights, so here is what these do:

- **Agents window:** runs `claude agents` every 3 seconds while it is open and reads the subagent logs in `~/.claude/projects`. "Open in a tab" runs `claude attach`, and `claude stop` first if the job's process is already gone.
- **Music strip:** starts a hidden PowerShell script with `-ExecutionPolicy Bypass` that reads Spotify through Windows' own media controls. No login and no network. It stops when the strip is not showing.
- **Your photo:** when you pick one, a PowerShell script (also with `-ExecutionPolicy Bypass`) saves a small square copy in `~/.config/herdr-app/data/factory-sidebar`. Your original is left alone, and nothing is uploaded.
- **Usage:** Node reads the local logs of Claude Code, Codex and other agents to add up tokens and cost.
- **Git panel:** runs `git`, runs `gh` for pull requests if you have it, and can ask an agent to write a commit message when you click for one.
- **Quick actions:** run the commands you save there.

## Chats that come back after a restart (experimental)

[`resume/`](resume/README.md) tries to reopen your Claude, Codex, OpenCode and Agy chats after Windows restarts, when you next open Herdr. Nothing of it starts at login. You set it up by hand, and the layout works without it. This way of starting has been through simulated restarts only; an earlier version went through one real one.

## Known limits

- The music buttons (previous, play, next) have not been tested against a real player.
- To hide an agent you don't use from the New menu, override it in Herdr's `programs.json`. The installer leaves that file alone.

## Credits

| Part | By | Licence |
| --- | --- | --- |
| [Factory](https://github.com/realtonypark/herdr-factory): layout base, theme, home, sidebar, status line | Tony Park | MIT |
| [Herdr Power Tools](https://github.com/stefanoginella/herdr-powertools): usage, editor, files, Git, search, go to | Stefano Ginella | Apache-2.0 |
| [Quick Actions](https://github.com/dougcunha/herdr-mods), by way of Power Tools | Douglas Cunha | MIT |
| [Cria](https://github.com/gsydler/herdr-cria): the preview | gsydler | Apache-2.0 |
| [T3 Inbox](https://github.com/JinJieBeWater/herdr-t3-inbox): the inbox | JinJieBeWater | Apache-2.0 |
| [Hatchery](https://github.com/jccidc/hatchery-for-herdr): the Spotify reader ours is adapted from | Hatchery contributors | MIT |
| [Material Icon Theme](https://github.com/material-extensions/vscode-material-icon-theme), [Lucide](https://lucide.dev): icons | their contributors | MIT, ISC |

18 of the 19 mods here are other people's work, some with small changes. [`SOURCES.md`](SOURCES.md) lists every source, commit and change; the licences are in [`licenses/`](licenses). Agent names and logos belong to their owners.

Kanchy's own parts (`aura-dock`, `install.py`, `resume/`, `tests/` and the changes) are [MIT](LICENSE).
