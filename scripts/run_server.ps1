# Starts the whisper.cpp Vulkan server (GPU inference for your Radeon).
# Leave this window open while you dictate.
#
# Usage:
#   .\scripts\run_server.ps1
#   .\scripts\run_server.ps1 -Model large-v3   -Port 8910

param(
    [string]$Model = "large-v3-turbo",
    [int]$Port = 8910
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

$server = Get-ChildItem -Path (Join-Path $root "whispercpp") -Recurse -Filter "whisper-server.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $server) {
    Write-Host "whisper-server.exe not found. Run scripts\get_whispercpp_vulkan.ps1 first." -ForegroundColor Red
    exit 1
}

$modelPath = Join-Path $root "models\ggml-$Model.bin"
if (-not (Test-Path $modelPath)) {
    Write-Host "Model not found: $modelPath" -ForegroundColor Red
    Write-Host "Run:  .\scripts\get_model.ps1 -Model $Model" -ForegroundColor Yellow
    exit 1
}

Write-Host "Starting whisper.cpp server (Vulkan/GPU) on port $Port ..." -ForegroundColor Cyan
Write-Host "Model: $modelPath"
Write-Host "Keep this window open. Ctrl+C to stop." -ForegroundColor DarkGray

# -ng would force CPU; we WANT the GPU, so we omit it. Vulkan device is auto-selected.
& $server.FullName --model $modelPath --host 127.0.0.1 --port $Port --language en
