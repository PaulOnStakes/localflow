# Creates a Python virtual environment and installs LocalFlow's dependencies.
# Run once.  Usage:  .\scripts\setup_python.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Python not found. Install Python 3.10+ from python.org first." -ForegroundColor Red
    exit 1
}

Write-Host "Creating virtual environment (.venv) ..." -ForegroundColor Cyan
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "Done. Activate with:  .\.venv\Scripts\Activate.ps1" -ForegroundColor Green
