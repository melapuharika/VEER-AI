# VEER AI Phase 1 - Full local verification gate (PowerShell)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "==> Backend: ruff lint & format check"
Push-Location "$Root\backend"
uv run ruff check .
uv run ruff format --check .
Write-Host "==> Backend: mypy"
uv run mypy app
Write-Host "==> Backend: pytest"
uv run pytest
Pop-Location

Write-Host "==> Frontend: eslint, typecheck, test, build"
Push-Location "$Root\frontend"
npm run lint
npm run typecheck
npm test
npm run build
Pop-Location

Write-Host "All local verification gates passed."
