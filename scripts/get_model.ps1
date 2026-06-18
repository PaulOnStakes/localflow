# Downloads a Whisper GGML model for the whisper.cpp server.
# Default: large-v3-turbo (best accuracy that still runs fast on a 6 GB GPU).
#
# Usage:
#   .\scripts\get_model.ps1                 # large-v3-turbo (recommended)
#   .\scripts\get_model.ps1 -Model large-v3
#   .\scripts\get_model.ps1 -Model medium

param(
    [string]$Model = "large-v3-turbo"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$modelsDir = Join-Path $root "models"
New-Item -ItemType Directory -Force -Path $modelsDir | Out-Null

$file = "ggml-$Model.bin"
$dest = Join-Path $modelsDir $file
$url  = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/$file"

if (Test-Path $dest) {
    Write-Host "Model already present: $dest" -ForegroundColor Green
    exit 0
}

Write-Host "Downloading $file ..." -ForegroundColor Cyan
Write-Host "From $url"
Invoke-WebRequest -Uri $url -OutFile $dest
Write-Host "Saved to $dest" -ForegroundColor Green
