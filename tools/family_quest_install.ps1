# Install ONE verified build on EVERY connected Quest (family arena: 2-4 headsets).
#
#   powershell -ExecutionPolicy Bypass -File tools\family_quest_install.ps1
#       newest build session of this checkout, all authorized headsets plugged in by USB
#   ... -ManifestPath <session>\manifest.json     a specific build
#   ... -Launch                                    start the game on each headset afterwards
#
# One cable? Run it once per headset: plug in, put the headset on, accept USB debugging, run again.
# Each install goes through quest_install.ps1 (hash-checked against the build manifest, keeps saves: -r).
param(
    [string]$ManifestPath = "",
    [string]$AdbExe = "",
    [switch]$Launch,
    # Family QA builds (ZIPTIDE_FAMILY_QA=1, what Terry plays) install as ziptest beside the main app.
    [string]$Package = 'com.terrymaloney.ziptest'
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/quest_common.ps1"

if (-not $ManifestPath) {
    $sessions = Join-Path (Split-Path $PSScriptRoot -Parent) 'Ziptide/Builds/sessions'
    $latest = Get-ChildItem $sessions -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path (Join-Path $_.FullName 'manifest.json') } |
        Sort-Object Name -Descending | Select-Object -First 1
    if (-not $latest) { throw "No build session with manifest.json under $sessions. Build first." }
    $ManifestPath = Join-Path $latest.FullName 'manifest.json'
}
$AdbExe = Resolve-QuestAdb $AdbExe
$list = Invoke-QuestAdb $AdbExe @('devices')
$ready = @($list -split '\r?\n' | ForEach-Object { if ($_ -match '^(\S+)\s+device\s*$') { $Matches[1] } })
$waiting = @($list -split '\r?\n' | ForEach-Object { if ($_ -match '^(\S+)\s+unauthorized\s*$') { $Matches[1] } })
foreach ($w in $waiting) { Write-Warning "Headset $w is waiting: put it on and tap Allow USB debugging, then run again." }
if ($ready.Count -eq 0) { throw "No authorized headset connected.`n$list" }

Write-Host "Build: $ManifestPath"
Write-Host "Headsets: $($ready -join ', ')"
$failed = @()
foreach ($serial in $ready) {
    Write-Host "--- installing on $serial"
    & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot/quest_install.ps1" -ManifestPath $ManifestPath -AdbExe $AdbExe -Serial $serial
    if ($LASTEXITCODE -ne 0) { $failed += $serial; continue }
    if ($Launch) {
        Invoke-QuestAdb $AdbExe @('-s',$serial,'shell','am','force-stop',$Package) | Out-Null
        $out = Invoke-QuestAdb $AdbExe @('-s',$serial,'shell','monkey','-p',$Package,'-c','android.intent.category.LAUNCHER','1')
        if ($out -match 'Events injected:\s*1') { Write-Host "launched $Package on $serial" } else { Write-Warning "launch on $serial not confirmed: $out" }
    }
}
if ($failed.Count) { Write-Error "Install failed on: $($failed -join ', ')"; exit 1 }
Write-Host "DONE: same build on $($ready.Count) headset(s). In the game: everyone goes to the SAME arena and presses GO ONLINE."
exit 0
