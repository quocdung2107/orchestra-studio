# Run on Windows from this folder: powershell -ExecutionPolicy Bypass -File run_special.ps1
$ErrorActionPreference = "Stop"
$cli = "$env:LOCALAPPDATA\Programs\ArtCraft\EffectCraft\effectcraft-cli.exe"
if (-not (Test-Path $cli)) { $cli = "C:\Program Files\ArtCraft\EffectCraft\effectcraft-cli.exe" }
Set-Location $PSScriptRoot
& $cli --version
$t = [Diagnostics.Stopwatch]::StartNew()
& $cli script build.jsx --save-as special.ecproj
"build: {0:N1} s" -f $t.Elapsed.TotalSeconds
$t.Restart()
& $cli render special.ecproj --comp Special --out special.mp4
"render: {0:N1} s" -f $t.Elapsed.TotalSeconds
