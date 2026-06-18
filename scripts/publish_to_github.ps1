# Publishes LocalFlow to GitHub as a public repository.
#
# Easiest path (recommended): install GitHub CLI from https://cli.github.com,
# run "gh auth login" once, then run this script:
#
#   .\scripts\publish_to_github.ps1
#
# Options:
#   -Name <repo-name>   repository name (default: localflow)
#   -Private            make it private instead of public

param(
    [string]$Name = "localflow",
    [switch]$Private
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "git is not installed. Get it from https://git-scm.com/download/win" -ForegroundColor Red
    exit 1
}

# Initialize the repo on first run.
if (-not (Test-Path ".git")) {
    git init | Out-Null
    git branch -M main
}

git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -m "LocalFlow: free local realtime dictation (Whisper + Vulkan)" | Out-Null
    Write-Host "Committed current files." -ForegroundColor Green
} else {
    Write-Host "Nothing new to commit." -ForegroundColor DarkGray
}

$visibility = "--public"
if ($Private) {
    $visibility = "--private"
}

if (Get-Command gh -ErrorAction SilentlyContinue) {
    Write-Host "Creating GitHub repo '$Name' and pushing via GitHub CLI..." -ForegroundColor Cyan
    gh repo create $Name $visibility --source . --remote origin --push
    Write-Host ""
    Write-Host "Done! View it with:  gh repo view --web" -ForegroundColor Green
}
else {
    Write-Host ""
    Write-Host "GitHub CLI (gh) was not found. Two ways to finish:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "  A) Install GitHub CLI (recommended):" -ForegroundColor Cyan
    Write-Host "     1. Install from https://cli.github.com"
    Write-Host "     2. Run:  gh auth login"
    Write-Host "     3. Re-run this script."
    Write-Host ""
    Write-Host "  B) Manual (no CLI):" -ForegroundColor Cyan
    Write-Host "     1. Create an EMPTY repo named '$Name' at https://github.com/new"
    Write-Host "        (do not add a README, gitignore, or license; we already have them)"
    Write-Host "     2. Run these two commands (use your GitHub username):"
    Write-Host "          git remote add origin https://github.com/YOUR-USERNAME/$Name.git"
    Write-Host "          git push -u origin main"
}
