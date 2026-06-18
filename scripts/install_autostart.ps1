# Adds LocalFlow to Windows startup (runs silently at login).
# Creates a shortcut in your Startup folder pointing at the silent launcher.
#
#   .\scripts\install_autostart.ps1
#
# Remove it later with scripts\uninstall_autostart.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

$pyw = Join-Path $root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $pyw)) {
    $pyw = "pythonw.exe"   # fall back to system pythonw
    Write-Host "Note: project .venv not found, using system pythonw." -ForegroundColor Yellow
}
$launcher = Join-Path $root "launcher.pyw"

$startup = [Environment]::GetFolderPath("Startup")
$lnk = Join-Path $startup "LocalFlow.lnk"

$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut($lnk)
$sc.TargetPath = $pyw
$sc.Arguments = "`"$launcher`""
$sc.WorkingDirectory = $root
$sc.WindowStyle = 7            # minimized / no window
$sc.Description = "LocalFlow dictation"
$sc.Save()

Write-Host "Installed: $lnk" -ForegroundColor Green
Write-Host "LocalFlow will now start automatically when you log in."
Write-Host "Toggle dictation with Ctrl+Alt+Space, quit with Ctrl+Alt+Q."
