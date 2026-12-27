# سیاست نسخه و وابستگی‌ها

## نسخه‌های پشتیبانی‌شده
- Python runtime: `>=3.12,<3.15`؛ CI نسخه‌های 3.12 و 3.14 را پوشش می‌دهد تا سازگاری با Windows و Android/Termux بررسی شود.
- Node.js: 22.x فقط برای توسعه، lint و build فایل‌های Static وب؛ در دستگاه مقصد runtime لازم نیست.
- FastAPI/Uvicorn و وابستگی‌های Python در `pyproject.toml` تعریف و با `uv.lock` قفل می‌شوند.
- Web UI با Next.js و `output: "export"` build می‌شود.

## وابستگی‌های زمان اجرا
- Python و کتابخانه‌های Backend
- SQLite که در کتابخانه استاندارد Python وجود دارد.
- فایل‌سیستم محلی دستگاه
- مرورگر برای نمایش داشبورد

PostgreSQL، Redis، Docker و Object Storage در اجرای مستقل MVP لازم نیستند. Queue اولیه با جدول SQLite و Worker محلی پیاده‌سازی می‌شود.

## قواعد وابستگی
- وابستگی مستقیم در manifest تعریف و نسخه حل‌شده در lockfile ثبت می‌شود.
- Backend با `uv sync --locked --extra dev` نصب می‌شود.
- Frontend با `npm ci` نصب می‌شود.
- تغییر dependency باید همراه manifest، lockfile، تست و بازبینی امنیتی باشد.
- نصب package از URL یا Git ref شناور در محیط release ممنوع است؛ hash/commit ثابت لازم است.
- به‌روزرسانی عمده به‌صورت تغییر مستقل و با اجرای کامل CI انجام می‌شود.

## Lockfiles
- `uv.lock`: وابستگی‌های Python.
- `frontend/package-lock.json`: وابستگی‌های npm.
- تغییر بازه Python باید با تولید مجدد uv.lock و تست روی نسخه‌های هدف همراه باشد.

## امنیت وابستگی‌ها
- CI اجرای `npm audit --audit-level=high` را انجام می‌دهد.
- هر آسیب‌پذیری High/Critical موجب شکست gate می‌شود.
- نتیجه audit فقط برای lockfile و زمان اجرای مشخص معتبر است و باید در CI تکرار شود.
