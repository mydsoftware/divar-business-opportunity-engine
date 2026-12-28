# موتور فرصت‌یابی تجاری و فروش خدمات دیجیتال

سامانه Local-First برای تحلیل داده‌های عمومی آگهی و ارائه خدمات دیجیتال استاندارد در بازار ایران.

## محصولات MVP
1. بهینه‌سازی آگهی
2. تولید محتوای محصولات
3. طراحی سایت قالب‌محور

## معماری اجرا
هر دستگاه Windows یا Android/Termux یک سرور محلی مستقل اجرا می‌کند. داشبورد وب در مرورگر همان دستگاه و روی `http://127.0.0.1:8000` باز می‌شود. SQLite، صف Job، Worker و فایل‌ها در همان دستگاه قرار دارند. همگام‌سازی خودکار بین دستگاه‌ها وجود ندارد.

- Backend: Python 3.12–3.14 + FastAPI/Uvicorn
- Database/Queue: SQLite WAL
- UI: داشبورد Static فارسی که توسط FastAPI ارائه می‌شود
- Node.js در زمان اجرای سرور لازم نیست.
- PostgreSQL، Redis، Docker و سرور مرکزی وابستگی اجرای MVP نیستند.

## اجرای Windows
در PowerShell:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\run-windows.ps1
```
سرور فقط روی loopback اجرا می‌شود و مرورگر را باز می‌کند. برای توقف Ctrl+C بزنید.

## اجرای Android / Termux
```bash
pkg update
pkg install python rust
bash scripts/run-termux.sh
```
Rust برای build وابستگی باینری `pydantic-core` در محیط‌هایی که wheel سازگار Android در دسترس نیست استفاده می‌شود. سپس در Chrome نشانی `http://127.0.0.1:8000` را باز کنید. اجرای پس‌زمینه ممکن است تحت تأثیر مدیریت باتری Android قرار گیرد.

## توسعه و تست
```bash
python -m pip install -e ".[dev]"
ruff check backend
pytest
```
برای تغییر مسیر داده، متغیر محیطی `APP_DATA_DIR` را تنظیم کنید.

## دریافت آگهی
در داشبورد URL صفحه جزئیات عمومی آگهی با الگوی `https://divar.ir/v/...` وارد می‌شود. دریافت در Worker محلی انجام می‌شود. Adapter فقط میزبان دقیق Divar، HTTPS و پاسخ HTML محدودشده را می‌پذیرد؛ DNS را به IP عمومی resolve و TLS را به همان IP pin می‌کند؛ redirect دنبال نمی‌شود. فاصله حداقل ۵ ثانیه بین درخواست‌های Worker اعمال می‌شود. در 401/403/429/451 عملیات متوقف می‌شود. فقط metadata عمومی آگهی ذخیره می‌شود؛ داده تماس خصوصی جمع‌آوری نمی‌شود.

## وضعیت فاز یک
هسته SQLite، صف پایدار، Worker، API داشبورد، UI پایه و Adapter محدودشده پیاده‌سازی شده‌اند. CI روی Python 3.12.16 و 3.14 و Frontend برای Commit `b2b212b` سبز است. نصب و smoke test واقعی روی دستگاه‌های Windows و Android/Termux و دریافت یک آگهی واقعی هنوز باید انجام شود.

## مستندات
- [معماری](docs/architecture/overview.md)
- [Local Runtime](docs/architecture/local-runtime.md)
- [گزارش فاز یک](docs/phase-1-implementation.md)
- [نقشه راه](docs/roadmap.md)
