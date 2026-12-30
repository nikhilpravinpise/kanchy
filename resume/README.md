# Chats that come back after a restart

**Experimental.** Proven only in simulated restarts (the engine stopped and started, with the agents killed), never in a real reboot. Windows only. The layout does not need it.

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

**2. Codex, OpenCode and Agy.** Add this to your PowerShell profile (`notepad $PROFILE`). Outside Herdr it does nothing.

```powershell
$resumeLauncher = 'C:\path\to\kanchy\resume\launcher.py'
$resumePython = 'C:\path\to\python.exe'
if ($env:OSC7577_TOKEN -and (Test-Path $resumeLauncher) -and (Test-Path $resumePython)) {
    $Host.UI.RawUI.WindowTitle = 'PowerShell'
    foreach ($agent in 'codex', 'opencode', 'agy') {
        Set-Item "function:global:$agent" ([scriptblock]::Create(@"
`$launch = @('-I', '$resumeLauncher', '$agent') + `$args
if (`$MyInvocation.ExpectingInput) { `$input | & '$resumePython' @launch }
else { & '$resumePython' @launch }
"@))
    }
}
```

**3. The shell, if yours is a shim.** The watcher only puts a chat back into a terminal whose shell is idle. If the `pwsh.exe` that Herdr starts is a shim, as with Scoop, the shim runs the real one as a child, so the terminal always looks busy. Check with `(Get-Command pwsh).Source`: a path with `shims` in it means you need this. Otherwise skip to step 4.

Name the real program in `%APPDATA%\herdr-core\config.toml`:

```toml
shell = ["C:\\path\\to\\the\\real\\pwsh.exe"]
restore_screen = true
```

With Scoop that is `...\\scoop\\apps\\pwsh\\current\\pwsh.exe`. `restore_screen` brings back what the terminal had on screen; it is optional.

With its own `shell` setting Herdr no longer adds its prompt hook, so workstream names and the folders of new tabs stop following `cd`. Put this at the end of your PowerShell profile, after anything that sets your prompt, to do that job:

```powershell
if ($env:OSC7577_TOKEN -and -not $global:__herdr_prompt) {
    $global:__herdr_prompt = $function:prompt
    function global:prompt {
        $text = & $global:__herdr_prompt
        $here = $ExecutionContext.SessionState.Path.CurrentLocation
        if ($here.Provider.Name -eq 'FileSystem') { try { [Environment]::CurrentDirectory = $here.ProviderPath } catch {} }
        $text
    }
}
```

Both take effect in terminals opened after the engine next starts.

**4. The watcher.** Press `Win+R`, run `shell:startup`, and make a shortcut there with this target:

```text
C:\path\to\pythonw.exe -I "C:\path\to\kanchy\resume\watch.py"
```

It starts at your next login. Start it once by double-clicking the shortcut.

## Good to know

- After a login the watcher opens Herdr if it is closed and there is something to bring back, waits a minute, then reopens what is missing.
- A background job that was working when Windows closed is stopped first with `claude stop`, so opening it does not set it working again. If that fails, you get the agents view instead of the job.
- An agent started with extra flags is reopened with the ones that matter, including those that skip permission questions.
- One-shot runs such as `codex exec` or `claude -p` are left alone.

## Take it out

Remove the hook, both profile blocks, the `shell` line in `config.toml` and the shortcut, end the `pythonw.exe` that runs `watch.py`, and delete `%LOCALAPPDATA%\kanchy`.
