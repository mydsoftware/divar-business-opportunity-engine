from __future__ import annotations

import os
import sys
from pathlib import Path


def default_data_dir() -> Path:
    if value := os.getenv("APP_DATA_DIR"):
        return Path(value).expanduser().resolve()
    if sys.platform == "win32":
        return Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData/Local")) / "MYD" / "BusinessOpportunityEngine"
    if os.getenv("PREFIX"):
        return Path.home() / ".local" / "share" / "myd-business-engine"
    return Path.home() / ".local" / "share" / "myd-business-engine"


DATA_DIR = default_data_dir()
DATABASE_PATH = DATA_DIR / "engine.sqlite3"
STORAGE_DIR = DATA_DIR / "storage"
WEB_DIR = Path(__file__).parent / "static"
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
if APP_HOST not in {"127.0.0.1", "localhost"}:
    raise ValueError("APP_HOST must be loopback-only")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
MAX_AD_RESPONSE_BYTES = 2 * 1024 * 1024
JOB_LEASE_SECONDS = 180
