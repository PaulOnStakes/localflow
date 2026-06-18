# Fetches a prebuilt whisper.cpp Windows build with Vulkan GPU support
# (works on AMD Radeon, Intel Arc, and Nvidia via Vulkan).
#
# This pulls a community-maintained Vulkan binary because the official
# whisper.cpp releases do not yet ship a Vulkan Windows zip.
# Source: https://github.com/jerryshell/whisper.cpp-windows-vulkan-bin
#
# If you'd rather build from source (always newest), see the README section
# "Building whisper.cpp yourself".

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$binDir = Join-Path $root "whispercpp"
New-Item -ItemType Directory -Force -Path $binDir | Out-Null

$api = "https://api.github.com/repos/jerryshell/whisper.cpp-windows-vulkan-bin/releases/latest"
Write-Host "Looking up latest Vulkan build..." -ForegroundColor Cyan
$release = Invoke-RestMethod -Uri $api -Headers @{ "User-Agent" = "localflow" }
$asset = $release.assets | Where-Object { $_.name -like "*.zip" } | Select-Object -First 1

if (-not $asset) {
    Write-Host "Could not find a zip asset automatically." -ForegroundColor Yellow
    Write-Host "Download manually from:" -ForegroundColor Yellow
    Write-Host "  https://github.com/jerryshell/whisper.cpp-windows-vulkan-bin/releases"
    Write-Host "and extract into: $binDir"
    exit 1
}

$zip = Join-Path $env:TEMP $asset.name
Write-Host "Downloading $($asset.name) ..." -ForegroundColor Cyan
Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip
Write-Host "Extracting to $binDir ..." -ForegroundColor Cyan
Expand-Archive -Path $zip -DestinationPath $binDir -Force
Remove-Item $zip -Force

$server = Get-ChildItem -Path $binDir -Recurse -Filter "whisper-server.exe" | Select-Object -First 1
if ($server) {
    Write-Host "whisper-server.exe ready at: $($server.FullName)" -ForegroundColor Green
} else {
    Write-Host "Extracted, but whisper-server.exe not found - check $binDir" -ForegroundColor Yellow
}
