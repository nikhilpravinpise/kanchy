# Inside a Herdr terminal, start codex, opencode and agy through the resume launcher so
# their chat comes back after a restart. Dot-sourced by the PowerShell profile.
# The names point at real programs (see shims.py), so arguments, pipes and exit codes are untouched.
param($Bin = (Join-Path $PSScriptRoot '..\bin'))

if ($env:OSC7577_TOKEN) {
    # Without this a bare tab is titled with the whole path of pwsh.exe.
    $Host.UI.RawUI.WindowTitle = 'PowerShell'
    foreach ($agent in 'codex', 'opencode', 'agy') {
        $exe = Join-Path $Bin "$agent.exe"
        $shim = Join-Path $Bin "$agent.shim"
        if (-not ((Test-Path $exe) -and (Test-Path $shim))) { continue }
        # If its Python or the launcher is gone, leave the agent alone so it still starts.
        $needed = [regex]::Matches((Get-Content $shim -Raw), '"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
        if (@($needed | Where-Object { -not (Test-Path $_) }).Count) { continue }
        Set-Alias -Name $agent -Value $exe -Scope Global
    }
}
