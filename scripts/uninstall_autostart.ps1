# Removes LocalFlow from Windows startup.
#   .\scripts\uninstall_autostart.ps1

$ErrorActionPreference = "Stop"
$startup = [Environment]::GetFolderPath("Startup")
$lnk = Join-Path $startup "LocalFlow.lnk"

if (Test-Path $lnk) {
    Remove-Item $lnk -Force
    Write-Host "Removed autostart shortcut: $lnk" -ForegroundColor Green
} else {
    Write-Host "No autostart shortcut found." -ForegroundColor Yellow
}
