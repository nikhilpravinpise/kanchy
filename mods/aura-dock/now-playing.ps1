# Spotify through Windows' own media controls: no login, no network. Writes the track to
# data/aura-dock/track.json, the time it is alive to data/aura-dock/alive, and obeys request-*.txt files (toggle, next, previous). It stops on
# its own once the mod no longer refreshes data/aura-dock/active.
# Adapted from now-playing.ps1 in github.com/jccidc/hatchery-for-herdr (MIT, Copyright (c) 2026 Hatchery
# contributors; see licenses/hatchery-for-herdr/LICENSE).
param([switch]$Launch)
$ErrorActionPreference = "Stop"
if ($Launch) {
    Start-Process powershell.exe -WindowStyle Hidden -ArgumentList @("-NoLogo", "-NoProfile", "-NonInteractive",
        "-ExecutionPolicy", "Bypass", "-File", ('"' + $PSCommandPath + '"'))
    return
}
$dir = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "../../data/aura-dock"))
[IO.Directory]::CreateDirectory($dir) | Out-Null
try { $guard = [IO.File]::Open((Join-Path $dir "reader.lock"), "OpenOrCreate", "Write", "None") } catch { return }

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$manager = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime]
$properties = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties, Windows.Media.Control, ContentType = WindowsRuntime]
$stream = [Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType = WindowsRuntime]
$randomAccess = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq "AsTask" -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq ("IAsyncOperation" + [char]96 + "1")
} | Select-Object -First 1
function Wait-Result($operation, [type]$kind) {
    $task = $asTask.MakeGenericMethod($kind).Invoke($null, @($operation))
    if (!$task.Wait(5000)) { throw "media controls timed out" }
    $task.GetAwaiter().GetResult()
}
function Save-Cover($thumbnail) {
    if (!$thumbnail) { return }
    $source = Wait-Result ($thumbnail.OpenReadAsync()) $stream
    $size = $randomAccess.GetProperty("Size").GetValue($source)
    if ($size -gt 4194304 -or $size -lt 8) { return }
    $at = $randomAccess.GetMethod("GetInputStreamAt").Invoke($source, @([uint64]0))
    $reader = [IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($at)
    $copy = [IO.MemoryStream]::new()
    try { $reader.CopyTo($copy); $bytes = $copy.ToArray() } finally { $reader.Dispose(); $copy.Dispose() }
    $extension = if ($bytes[0] -eq 137) { "png" } else { "jpg" }
    # A new name per track: a picture already shown under a name is not read again.
    $name = "cover-$([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()).$extension"
    Get-ChildItem -LiteralPath $dir -Filter "cover-*" | Remove-Item -Force -ErrorAction SilentlyContinue
    [IO.File]::WriteAllBytes((Join-Path $dir $name), $bytes)
    $name
}

$source = Wait-Result ($manager::RequestAsync()) $manager
$track = Join-Path $dir "track.json"
$lease = Join-Path $dir "active"
$utf = [Text.UTF8Encoding]::new($false)
$seen = ""; $cover = $null; $written = ""
try {
    while ((Test-Path -LiteralPath $lease) -and ([DateTime]::UtcNow - [IO.File]::GetLastWriteTimeUtc($lease)).TotalSeconds -lt 20) {
        [IO.File]::WriteAllText((Join-Path $dir "alive"), "$([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())", $utf)
        $data = [ordered]@{ playing = $false }
        try {
            $session = $source.GetSessions() | Where-Object {
                $_.SourceAppUserModelId -match '^(Spotify(\.exe)?|SpotifyAB\.SpotifyMusic_[a-z0-9]+!Spotify)$' } | Select-Object -First 1
            foreach ($request in Get-ChildItem -LiteralPath $dir -Filter "request-*.txt" | Sort-Object Name) {
                $action = [IO.File]::ReadAllText($request.FullName)
                $fresh = ([DateTime]::UtcNow - $request.LastWriteTimeUtc).TotalSeconds -lt 8
                Remove-Item -LiteralPath $request.FullName
                if (!$session -or !$fresh) { continue }
                switch -Exact ($action) {
                    "toggle" { Wait-Result ($session.TryTogglePlayPauseAsync()) ([bool]) | Out-Null }
                    "next" { Wait-Result ($session.TrySkipNextAsync()) ([bool]) | Out-Null }
                    "previous" { Wait-Result ($session.TrySkipPreviousAsync()) ([bool]) | Out-Null }
                }
            }
            if ($session) {
                $info = Wait-Result ($session.TryGetMediaPropertiesAsync()) $properties
                $data.title = $info.Title
                $data.artist = $info.Artist
                $data.playing = $session.GetPlaybackInfo().PlaybackStatus.ToString() -eq "Playing"
                $key = "$($info.Title)|$($info.Artist)"
                if ($key -ne $seen) {
                    $cover = $null
                    try { $cover = Save-Cover $info.Thumbnail; if ($cover) { $seen = $key } } catch {}
                }
                $data.cover = $cover
            } else { $seen = "" }
        } catch {}
        $json = $data | ConvertTo-Json -Compress
        if ($json -ne $written) {
            [IO.File]::WriteAllText("$track.new", $json, $utf)
            Move-Item -LiteralPath "$track.new" -Destination $track -Force
            $written = $json
        }
        Start-Sleep -Milliseconds 800
    }
} finally { $guard.Dispose() }
