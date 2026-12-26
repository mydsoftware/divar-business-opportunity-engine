# Installs the project's supported PostgreSQL 16 release through WinGet.
$ErrorActionPreference = "Stop"

$service = Get-Service -Name "postgresql-x64-16" -ErrorAction SilentlyContinue
if ($service) {
    Write-Host "PostgreSQL 16 service already exists: $($service.Status)"
    exit 0
}

$winget = Get-Command winget.exe -ErrorAction SilentlyContinue
if (-not $winget) {
    throw "WinGet was not found. Install App Installer or use the official PostgreSQL Windows installer: https://www.postgresql.org/download/windows/"
}

Write-Host "Installing PostgreSQL 16. The vendor installer will ask you to set the postgres superuser password."
& $winget.Source install --id PostgreSQL.PostgreSQL.16 --exact --accept-package-agreements --accept-source-agreements
if ($LASTEXITCODE -ne 0) {
    throw "WinGet installation failed with exit code $LASTEXITCODE."
}

Write-Host "PostgreSQL installer completed. If the setup wizard is still open, finish it with port 5432 and Command Line Tools selected."
