# Launches the LocalFlow dictation app using the project's virtual env.
# Usage:  .\scripts\run_app.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Virtual env missing. Run scripts\setup_python.ps1 first." -ForegroundColor Red
    exit 1
}
& $py app.py
