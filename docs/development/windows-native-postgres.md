# محیط توسعه ویندوز بدون Docker

این راهنما برای اجرای محلی پروژه با PostgreSQL 16 بومی ویندوز است. Docker برای این مسیر لازم نیست. Redis تا زمان پیاده‌سازی Queue/Worker نصب نمی‌شود.

## پیش‌نیازها

- Windows 10 یا 11 با دسترسی Administrator هنگام نصب سرویس.
- Python 3.12، uv نسخه 0.14.0 و Node.js 22.
- WinGet (App Installer).
- مخزن در مسیر محلی قابل دسترس.

## ۱. نصب PostgreSQL 16

از ریشه مخزن، PowerShell را باز کن:

```powershell
Set-Location D:\Projects\divar-business-opportunity-engine
.\scripts\windows\install-postgresql.ps1
```

اسکریپت بسته رسمی WinGet با شناسه `PostgreSQL.PostgreSQL.16` را اجرا می‌کند. در Wizard:

- PostgreSQL Server و Command Line Tools را انتخاب کن.
- pgAdmin اختیاری است.
- پورت را روی `5432` نگه دار.
- برای کاربر مدیریتی `postgres` یک رمز قوی تعیین کن و آن را نگه دار.
- رمز کاربر مدیریتی را با رمز اپلیکیشن یکسان انتخاب نکن.

اگر WinGet در شبکه در دسترس نبود، نصب‌کننده Windows را از [صفحه رسمی PostgreSQL برای Windows](https://www.postgresql.org/download/windows/) دریافت کن. نسخه Major باید 16 باشد.

## ۲. ساخت دیتابیس محلی و تنظیم Secret

پس از پایان نصب:

```powershell
.\scripts\windows\initialize-local-database.ps1
```

اسکریپت:
- سرویس `postgresql-x64-16` را بررسی و در صورت نیاز اجرا می‌کند؛ اگر سرویس متوقف است، PowerShell را با دسترسی Administrator اجرا کن.
- رمز مدیریتی `postgres` را به‌صورت Secure Prompt می‌گیرد.
- نقش محدود `app` و دیتابیس `business_engine` را ایجاد یا به‌روزرسانی می‌کند.
- برای `app` رمز تصادفی قوی تولید می‌کند.
- فقط مقدار `DATABASE_URL` را در فایل محلی `.env` می‌نویسد؛ رمز در ترمینال چاپ نمی‌شود.
- اگر `REDIS_URL` فعال در `.env` وجود داشته باشد، آن را کامنت می‌کند؛ Redis در این مرحله استفاده نمی‌شود.

فایل `.env` در Git نادیده گرفته شده و نباید commit شود.

## ۳. نصب وابستگی‌های Backend

```powershell
uv sync --locked --extra dev
uv run --locked ruff check backend
uv run --locked pytest
```

در این نسخه درایور `psycopg[binary]` برای اتصال مستقیم به PostgreSQL استفاده می‌شود. هنوز ORM یا Migration و مدل‌های Persistence دامنه پیاده‌سازی نشده‌اند.

## ۴. تست اتصال

```powershell
.\scripts\windows\test-local-postgres.ps1
```

این تست ابتدا سرویس و پورت PostgreSQL را بررسی می‌کند و سپس با Python یک اتصال واقعی برقرار کرده و `SELECT 1` اجرا می‌کند.

## ۵. اجرای Backend و Frontend

Backend را در ترمینال اول اجرا کن:

```powershell
uv run --env-file .env uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

در ترمینال دوم:

```powershell
Set-Location D:\Projects\divar-business-opportunity-engine\frontend
npm run dev
```

آدرس‌ها:
- Frontend: http://127.0.0.1:3000
- API docs: http://127.0.0.1:8000/docs
- Liveness: http://127.0.0.1:8000/health
- Readiness وابسته به PostgreSQL: http://127.0.0.1:8000/health/ready

`/health` فقط زنده بودن فرایند API را گزارش می‌کند. `/health/ready` اتصال PostgreSQL و اجرای `SELECT 1` را می‌سنجد و در صورت نبود تنظیم یا قطع دیتابیس HTTP 503 می‌دهد.

## امنیت و دامنه این پیاده‌سازی

- PostgreSQL فقط روی Loopback ویندوز در دسترس برنامه قرار می‌گیرد؛ برای این راهنما پورت را روی شبکه LAN باز نکن.
- کاربر `app` مالک دیتابیس پروژه است و برای اجرای روزمره به superuser نیاز ندارد.
- رمز تولیدشده فقط در `.env` محلی قرار می‌گیرد.
- این پیاده‌سازی صرفاً اتصال و readiness را اضافه می‌کند؛ هنوز schema دامنه، migration، repository و persistence آگهی‌ها پیاده‌سازی نشده‌اند.
- Redis و RQ تا فاز پیاده‌سازی پردازش پس‌زمینه به تعویق افتاده‌اند.
- `docker-compose.yml` برای مسیرهای کانتینری آینده باقی می‌ماند، اما در اجرای بومی ویندوز استفاده نمی‌شود.
