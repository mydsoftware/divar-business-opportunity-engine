# سیاست نسخه و وابستگی‌ها

## نسخه‌های پشتیبانی‌شده
- Python: 3.12.x؛ نسخه پروژه در `pyproject.toml` محدود به `>=3.12,<3.13` است.
- Node.js: 22.x در CI و توسعه؛ npm همراه Node.js 22.
- PostgreSQL: image major نسخه 16؛ Redis: major نسخه 7.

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

## وضعیت ممیزی امنیت وابستگی‌ها
Lockfileها تولید و در مخزن commit شده‌اند. اولین اجرای npm install هشدار ۳ آسیب‌پذیری (۲ High و ۱ Critical) گزارش کرد. نام بسته‌ها و نسخه‌های آسیب‌پذیر در حال بررسی از خروجی دقیق `npm audit` هستند؛ تا رفع و ممیزی مجدد، این هشدار باز محسوب می‌شود و انتشار production مجاز نیست.
