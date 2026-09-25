<#
.SYNOPSIS
  Installs ONE built variant into the game's BepInEx\plugins folder, removing the other variants' folders
  first (renamed to plugins_archive\<folder>.bak.<timestamp>, never deleted). Refuses while the game runs.
.EXAMPLE
  pwsh scripts\install.ps1 -Variant sea
  pwsh scripts\install.ps1 -Uninstall
#>
param(
    [ValidateSet('sea', 'river', 'diagnostic')][string]$Variant,
    [switch]$Uninstall,
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition'
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
# Sea and river share one GUID/folder so they can never be installed together; the diagnostic has its own.
$folders = @{ sea = 'CrusaderDEMoats'; river = 'CrusaderDEMoats'; diagnostic = 'CrusaderDEMoats_Diagnostic' }
# Folders from 0.1.0 (per-variant GUIDs), archived too.
$legacy = @('CrusaderDEMoats_Sea', 'CrusaderDEMoats_River')

if (Get-Process | Where-Object { $_.Name -like 'Stronghold*' }) { throw 'Stronghold is running; close it first.' }
$plugins = Join-Path $GameDir 'BepInEx\plugins'
$archive = Join-Path $GameDir 'BepInEx\plugins_archive'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'

foreach ($f in @($folders.Values | Select-Object -Unique) + $legacy) {
    $p = Join-Path $plugins $f
    if (Test-Path $p) {
        New-Item -ItemType Directory -Force $archive | Out-Null
        Move-Item $p (Join-Path $archive "$f.bak.$stamp")
        Write-Host "Archived $f -> plugins_archive\$f.bak.$stamp"
    }
}
if ($Uninstall) { return }
if (-not $Variant) { throw 'Pass -Variant sea|river|diagnostic or -Uninstall.' }

$src = Join-Path $repo "packages\$Variant"
if (-not (Test-Path (Join-Path $src 'Override\Atlas'))) { throw "Not built: run scripts\build.ps1 -Variants $Variant" }
$dst = Join-Path $plugins $folders[$Variant]
New-Item -ItemType Directory -Force $dst | Out-Null
Copy-Item (Join-Path $src 'info.json') $dst
Copy-Item (Join-Path $src 'Override') $dst -Recurse
Write-Host "Installed $Variant -> $dst"

