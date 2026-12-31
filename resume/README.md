# Chats that come back after a restart

**Experimental.** The way it starts now (with Herdr, not at login) has been tried in simulated restarts only. An earlier version went through one real Windows restart. Windows only. The layout does not need it.

Herdr can start a command again in each terminal after a restart. These scripts tell it which command reopens each chat. Reopening shows the chat; it sends nothing to the agent.

| Part | For |
| --- | --- |
| `claude_hook.py` | Claude Code chats started directly in a Herdr terminal |
| `launcher.py` | Codex, OpenCode and Agy, which have no hook that can do this |
| `watch.py` | Claude background jobs and the agents view; runs while a Herdr window is open, looks every 15 seconds, and reopens what a restart closed |
| `session-keeper/`, `start.py` | a small mod that starts `watch.py` each time Herdr opens |

It keeps folders, session ids and launch flags in `%LOCALAPPDATA%\kanchy`, with a log in `watch.log`. Nothing leaves your computer.

## Set it up

There is no installer, because this touches your own settings. Replace `C:\path\to\kanchy` and `C:\path\to\python.exe` with yours, and keep the folder where it is afterwards.

**1. Claude Code.** Add this to the `SessionStart` list under `hooks` in `~/.claude/settings.json`, beside what is already there:

```json
{
  "hooks": [
    {
      "type": "command",
      "command": "\"C:/path/to/python.exe\" -I \"C:/path/to/kanchy/resume/claude_hook.py\"",
      "timeout": 20
    }
  ]
}
```

**2. Codex, OpenCode and Agy.** This needs [Scoop](https://scoop.sh), for its small `shim.exe`. Build the three starter programs once, and again if Python or this folder moves:

```powershell
& 'C:\path\to\python.exe' -I 'C:\path\to\kanchy\resume\shims.py'
```

Then add this to your PowerShell profile (`notepad $PROFILE`). Outside Herdr it does nothing.

```powershell
$herdrAgents = 'C:\path\to\kanchy\resume\agents.ps1'
if (Test-Path $herdrAgents) { . $herdrAgents }
```

Inside Herdr, `codex`, `opencode` and `agy` then point at those programs. They pass your arguments, pipes and exit codes through unchanged. It takes effect in new terminals.

Leave Herdr's `shell` setting alone: with a shell of your own in `config.toml`, Herdr stops adding the hook that follows `cd`. A Scoop `pwsh` works as it is. Adding `restore_screen = true` to `%APPDATA%\herdr-core\config.toml` brings back what each terminal had on screen; that is optional.

**3. The watcher.** Herdr starts it when it opens. Nothing starts at login.

Copy the whole `resume\session-keeper` folder into `%USERPROFILE%\.config\herdr-app\mods\` in one go, and set the two paths at the top of the copied `main.js`. If an empty column appears beside your panes, Herdr saw `main.js` before `mod.json`: delete the wide `session-keeper` block it added to `layouts\aura.json`.

A mod only runs while it has a block in the layout, so give it an empty one. In `%USERPROFILE%\.config\herdr-app\layouts\aura.json`, find the row with the id `search-keys-row` and add this to its `children`, after the block that is there:

```json
{ "id": "session-keeper", "type": "block", "content": { "mod": "session-keeper" }, "size": { "px": 0 } }
```

Close Herdr and open it again. After a few seconds `%LOCALAPPDATA%\kanchy\state.json` has a fresh `heartbeat`: the watcher is saving.

If you set up an earlier version, delete the shortcut you made in `shell:startup` and end the `pythonw.exe` that runs `watch.py`.

## Good to know

- The watcher runs while a Herdr window is open. It saves every 15 seconds and once more when you close the window, then ends. It never opens Herdr.
- After a restart, open Herdr. Each view is reopened as soon as its shell is ready, usually within seconds. Anything with no terminal to go into waits up to a minute, so Herdr can bring it back itself first. If you close Herdr before that is done, the rest comes back the next time.
- Closing only the window restores nothing, because the terminals and agents are still running.
- You get back what was saved while Herdr was open. A background job or agents view started after you close it is not recorded.
- It starts only if the layout with the block is showing.
- After a restart, a saved background job that is no longer running is stopped first with `claude stop`, so opening it does not set it working again. If that fails for a job that was working, you get the agents view instead of the job. A job you open somewhere else before opening Herdr may carry on by itself.
- An agent started with extra flags is reopened with the ones that matter, including those that skip permission questions.
- One-shot runs such as `codex exec` or `claude -p` are left alone.
- Running `install.py --replace` again moves your layout aside, so add the block again.
- If you run Herdr with its own `HERDR_APP_HOME`, the watcher starts only when `RESUME_STATE_FILE` and `HC_SESSION` are set too, so a second copy of Herdr cannot overwrite the record.

## Take it out

Remove the hook, the profile lines, the `session-keeper` block and mod folder, end any `pythonw.exe` that runs `watch.py`, and delete `%LOCALAPPDATA%\kanchy`.
