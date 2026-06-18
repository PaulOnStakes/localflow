# Creates a tagged GitHub Release for LocalFlow.
# GitHub automatically attaches a downloadable source .zip to the release.
#
# Prereq: the repo is already pushed (run scripts\publish_to_github.ps1 first)
# and GitHub CLI is installed + logged in (gh auth login).
#
#   .\scripts\release.ps1                 # releases v1.0.0
#   .\scripts\release.ps1 -Version v1.1.0

param(
    [string]$Version = "v1.0.0"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "git is not installed." -ForegroundColor Red
    exit 1
}

# Commit and push anything outstanding.
git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -m "Release $Version" | Out-Null
}
git push 2>$null

# Create and push the tag (skip if it already exists).
$exists = git tag --list $Version
if (-not $exists) {
    git tag -a $Version -m "LocalFlow $Version"
}
git push origin $Version

if (Get-Command gh -ErrorAction SilentlyContinue) {
    Write-Host "Publishing GitHub Release $Version..." -ForegroundColor Cyan
    if (Test-Path "CHANGELOG.md") {
        gh release create $Version --title "LocalFlow $Version" --notes-file CHANGELOG.md
    } else {
        gh release create $Version --title "LocalFlow $Version" --generate-notes
    }
    Write-Host ""
    Write-Host "Release published! View it with:  gh release view $Version --web" -ForegroundColor Green
}
else {
    Write-Host ""
    Write-Host "GitHub CLI (gh) not found. Finish in the browser:" -ForegroundColor Yellow
    Write-Host "  1. Open your repo on github.com and click 'Releases' > 'Draft a new release'."
    Write-Host "  2. Choose the existing tag '$Version' (already pushed)."
    Write-Host "  3. Title it 'LocalFlow $Version', paste notes from CHANGELOG.md, and Publish."
    Write-Host "  (GitHub attaches the source zip automatically.)"
}
