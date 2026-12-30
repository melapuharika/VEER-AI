# VEER AI Phase 1 - Windows PowerShell local development helper
param(
    [Parameter(Position = 0)]
    [ValidateSet("setup", "db-up", "db-down", "migrate", "backend", "frontend", "stack-up", "stack-down")]
    [string]$Task = "setup"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

switch ($Task) {
    "setup" {
        if (-not (Test-Path "$Root\.env")) {
            Copy-Item "$Root\.env.example" "$Root\.env"
            Write-Host "Created .env from .env.example. Update secrets before production use."
        } else {
            Write-Host ".env already exists; leaving untouched."
        }
        Push-Location "$Root\backend"
        uv sync --group dev
        Pop-Location
        Push-Location "$Root\frontend"
        npm ci
        Pop-Location
    }
    "db-up" {
        Push-Location $Root
        docker compose up -d postgres
        Pop-Location
    }
    "db-down" {
        Push-Location $Root
        docker compose down
        Pop-Location
    }
    "migrate" {
        Push-Location "$Root\backend"
        uv run alembic upgrade head
        Pop-Location
    }
    "backend" {
        Push-Location "$Root\backend"
        uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
        Pop-Location
    }
    "frontend" {
        Push-Location "$Root\frontend"
        npm run dev
        Pop-Location
    }
    "stack-up" {
        Push-Location $Root
        docker compose up --build -d
        Pop-Location
    }
    "stack-down" {
        Push-Location $Root
        docker compose down
        Pop-Location
    }
}
