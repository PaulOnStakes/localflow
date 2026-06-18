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

# NOTE: keep this as "Continue" - git prints normal status to stderr, and
# "Stop" would treat that as a fatal error. We check exit codes ourselves.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "git is not installed." -ForegroundColor Red
    exit 1
}

# Commit anything outstanding (a "nothing to commit" exit is fine).
git add -A
git commit -m "Release $Version" | Out-Null

# Push the branch.
git push
if ($LASTEXITCODE -ne 0) {
    Write-Host "git push failed - is the repo created and remote set? Run scripts\publish_to_github.ps1 first." -ForegroundColor Red
    exit 1
}

# Create the tag if it does not already exist, then push it.
if (-not (git tag --list $Version)) {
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
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "Release published! View it with:  gh release view $Version --web" -ForegroundColor Green
    } else {
        Write-Host "gh release create failed (the tag was still pushed; you can publish from the website)." -ForegroundColor Yellow
    }
}
else {
    Write-Host ""
    Write-Host "GitHub CLI (gh) not found. Finish in the browser:" -ForegroundColor Yellow
    Write-Host "  1. Open your repo on github.com and click 'Releases' > 'Draft a new release'."
    Write-Host "  2. Choose the existing tag '$Version' (already pushed)."
    Write-Host "  3. Title it 'LocalFlow $Version', paste notes from CHANGELOG.md, and Publish."
    Write-Host "  (GitHub attaches the source zip automatically.)"
}
