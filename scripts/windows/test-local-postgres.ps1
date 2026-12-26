# Verifies the Windows service, PostgreSQL listener, Python driver and application-level query.
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$pgIsReady = "C:\Program Files\PostgreSQL\16\bin\pg_isready.exe"
if (-not (Test-Path $pgIsReady)) {
    $command = Get-Command pg_isready.exe -ErrorAction SilentlyContinue
    if ($command) { $pgIsReady = $command.Source }
}
if (-not (Test-Path $pgIsReady)) {
    throw "pg_isready.exe was not found. Ensure PostgreSQL 16 Command Line Tools are installed."
}

Write-Host "=== PostgreSQL listener ==="
& $pgIsReady -h "127.0.0.1" -p "5432" -U "app" -d "business_engine"
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL is not accepting connections for app/business_engine." }

Write-Host "=== Python psycopg connection ==="
Push-Location $repoRoot
try {
    & uv run --env-file .env python -c "import sys; sys.path.insert(0, 'backend'); from app.database import check_database_connection; check_database_connection(); print('PostgreSQL query SELECT 1: OK')"
    if ($LASTEXITCODE -ne 0) { throw "Python could not connect to PostgreSQL. Check .env and run uv sync --locked --extra dev." }
}
finally {
    Pop-Location
}

Write-Host "Native PostgreSQL verification passed."
