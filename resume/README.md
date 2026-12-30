# Chats that come back after a restart

**Experimental.** Tried in simulated restarts and in one real Windows restart (Claude background chats and the agents view); its current timing only in simulated ones. Windows only. The layout does not need it.

Herdr can start a command again in each terminal after a restart. These scripts tell it which command reopens each chat. Reopening shows the chat; it sends nothing to the agent.

| Part | For |
| --- | --- |
| `claude_hook.py` | Claude Code chats started directly in a Herdr terminal |
| `launcher.py` | Codex, OpenCode and Agy, which have no hook that can do this |
| `watch.py` | Claude background jobs and the agents view; looks every 15 seconds, and reopens what is missing after a login |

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

**3. The watcher.** Press `Win+R`, run `shell:startup`, and make a shortcut there with this target:

```text
C:\path\to\pythonw.exe -I "C:\path\to\kanchy\resume\watch.py"
```

It starts at your next login. Start it once by double-clicking the shortcut.

## Good to know

- After a login the watcher opens Herdr if it is closed and there is something to bring back, then reopens each view as soon as its shell is ready, usually within seconds. Anything with no terminal to go into waits up to a minute, so Herdr can bring it back itself first.
- A background job that was working when Windows closed is stopped first with `claude stop`, so opening it does not set it working again. If that fails, you get the agents view instead of the job.
- An agent started with extra flags is reopened with the ones that matter, including those that skip permission questions.
- One-shot runs such as `codex exec` or `claude -p` are left alone.

## Take it out

Remove the hook, the profile lines and the shortcut, end the `pythonw.exe` that runs `watch.py`, and delete `%LOCALAPPDATA%\kanchy`.
