<#
.SYNOPSIS
  Reproducibly builds the moat-water packages from the local game install.
.DESCRIPTION
  1. Creates _research\venv (Python 3) with pinned UnityPy / Pillow / numpy if missing.
  2. Extracts the vanilla water tiles from the game's resources.assets into _extracted\ (gitignored)
     unless already present (-Reextract forces it).
  3. Generates packages\<variant>\Override\Atlas\<group>\atlas.png + atlas.json (gitignored, derived).
  4. Writes dist\preview_<variant>.png for offline review.
  Never writes to the game folder; use scripts\install.ps1 for that.
.EXAMPLE
  pwsh scripts\build.ps1                     # sea + river + diagnostic
  pwsh scripts\build.ps1 -Variants sea
#>
param(
    [string[]]$Variants = @('sea', 'river', 'diagnostic'),
    [switch]$Reextract
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $repo '_research\venv'
$py = Join-Path $venv 'Scripts\python.exe'

if (-not (Test-Path $py)) {
    Write-Host 'Creating venv...'
    & py -3 -m venv $venv
    & $py -m pip install -q 'UnityPy==1.25.3' 'Pillow==12.3.0' 'numpy==2.5.3'
    if ($LASTEXITCODE) { throw 'pip install failed' }
}

$extracted = Join-Path $repo '_extracted\sprites\tile_sea8.json'
if ($Reextract -or -not (Test-Path $extracted)) {
    Write-Host 'Extracting vanilla water tiles from resources.assets...'
    & $py (Join-Path $PSScriptRoot 'extract.py') tile_sea8 tile_sea_new_01 tile_sea_shore
    if ($LASTEXITCODE) { throw 'extract failed' }
}

& $py (Join-Path $PSScriptRoot 'build_variants.py') @Variants
if ($LASTEXITCODE) { throw 'build failed' }

foreach ($v in $Variants | Where-Object { $_ -ne 'diagnostic' }) {
    & $py (Join-Path $PSScriptRoot 'preview.py') $v
    if ($LASTEXITCODE) { throw "preview $v failed" }
}
Write-Host 'Done. Packages in packages\<variant>\ (install with scripts\install.ps1).'
