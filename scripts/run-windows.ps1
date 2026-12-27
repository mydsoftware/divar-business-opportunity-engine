$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".venv")) { py -3.12 -m venv .venv }
& ".venv/Scripts/python.exe" -m pip install --upgrade pip
& ".venv/Scripts/python.exe" -m pip install -e .
$env:APP_HOST = "127.0.0.1"
$env:APP_PORT = "8000"
Write-Host "MYD Local Server: http://127.0.0.1:8000"
Start-Process "http://127.0.0.1:8000"
& ".venv/Scripts/python.exe" -m uvicorn app.main:app --app-dir backend --host $env:APP_HOST --port $env:APP_PORT
