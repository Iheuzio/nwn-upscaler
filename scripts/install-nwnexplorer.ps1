$ErrorActionPreference = "Stop"

$version = "1.8.5"
$asset = "nwnexplorer-185.zip"
$sha256 = "bdcfc0807fc4e28fc50ec3f442258c9685e4550e1ce369e34692f039ffba9257"
$url = "https://github.com/virusman/nwnexplorer/releases/download/$version/$asset"
$root = Split-Path -Parent $PSScriptRoot
$downloadDir = Join-Path $root "tools\external\downloads"
$installDir = Join-Path $root "tools\external\nwnexplorer"
$zipPath = Join-Path $downloadDir $asset

New-Item -ItemType Directory -Force -Path $downloadDir | Out-Null
New-Item -ItemType Directory -Force -Path $installDir | Out-Null

Invoke-WebRequest -Uri $url -OutFile $zipPath
$actual = (Get-FileHash -Algorithm SHA256 -Path $zipPath).Hash.ToLowerInvariant()
if ($actual -ne $sha256) {
    throw "SHA256 mismatch for $asset. Expected $sha256, got $actual."
}

Expand-Archive -Path $zipPath -DestinationPath $installDir -Force
$exe = Get-ChildItem -Path $installDir -Recurse -Filter "nwnexplorer.exe" | Select-Object -First 1
if (-not $exe) {
    throw "Downloaded archive did not contain nwnexplorer.exe."
}

Write-Host "Installed NWN Explorer $version at $($exe.FullName)"
