# سیاست نسخه و وابستگی‌ها

## نسخه‌های پشتیبانی‌شده
- Python: 3.12.16؛ نسخه پروژه در `pyproject.toml` محدود به `>=3.12,<3.13` است.
- Node.js: 22.24.0؛ npm 10.9.9 (نسخه همراه Node.js در CI).
- uv: 0.14.0 برای تولید و بررسی lockfile؛ PostgreSQL: image major نسخه 16؛ Redis: major نسخه 7.

## قواعد وابستگی
- وابستگی مستقیم در manifest تعریف و نسخه حل‌شده در lockfile ثبت می‌شود.
- Backend با `uv sync --locked --extra dev` و Frontend با `npm ci` نصب می‌شود.
- تغییر dependency باید همراه manifest، lockfile، تست و بازبینی امنیتی باشد.
- نصب package از URL یا Git ref شناور در محیط production ممنوع است؛ hash/commit ثابت لازم است.
- به‌روزرسانی عمده به‌صورت تغییر مستقل و با اجرای کامل CI انجام می‌شود.
- ابزار تولید lockfile در workflow جداگانه اجرا می‌شود؛ GITHUB_TOKEN فقط در مرحله نهایی commit/push در دسترس است.

## Lockfiles ثبت‌شده
- `uv.lock`: وابستگی‌های Python و گروه dev.
- `frontend/package-lock.json`: وابستگی‌های مستقیم و transitives npm.
- CI نصب lockfile-based را اجباری کرده و در صورت نبود lockfile شکست می‌خورد.

## نتیجه ممیزی امنیت وابستگی‌ها
- Next.js به نسخه patch امن `15.5.31` ارتقا یافت.
- PostCSS با override نسخه امن `8.5.23` قفل شد.
- Sharp به نسخه امن `0.35.6` به‌روزرسانی شد.
- `uv.lock` و `frontend/package-lock.json` در مخزن commit شده‌اند.
- اجرای واقعی `npm audit` روی lockfile نهایی: **۰ آسیب‌پذیری**.
- CI و workflow تولید lockfile هر دو `npm audit --audit-level=high` را اجرا می‌کنند؛ هر آسیب‌پذیری High/Critical موجب شکست می‌شود.


## PostgreSQL driver
درایور psycopg 3 در extra اختیاری `postgres` تعریف شده است. برای نصب محیط دیتابیس:
```powershell
uv sync --locked --extra dev --extra postgres
```
CI نیز این extra را نصب می‌کند تا نصب reproducible آن اعتبارسنجی شود.
