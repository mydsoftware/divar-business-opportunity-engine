#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -m pip install --upgrade pip
python -m pip install -e .
export APP_HOST=127.0.0.1
export APP_PORT=8000
echo "MYD Local Server: http://127.0.0.1:8000"
echo "در Chrome باز کنید: http://127.0.0.1:8000"
python -m uvicorn app.main:app --app-dir backend --host "$APP_HOST" --port "$APP_PORT"
