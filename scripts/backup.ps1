# VEER AI Phase 1 - Independent Git bundle backup helper (PowerShell)
param(
    [string]$OutputDir = "$env:USERPROFILE\VEER-AI-Backups"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir | Out-Null
}

$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$BundlePath = Join-Path $OutputDir "veer-ai-$Timestamp.bundle"

Push-Location $Root
git bundle create $BundlePath --all
git bundle verify $BundlePath
Pop-Location

Write-Host "Verified Git bundle backup written to: $BundlePath"
Write-Host "Note: .env files and database volumes are intentionally excluded from Git bundles."
