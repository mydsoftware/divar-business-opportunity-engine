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
- Node.js در زمان اجرای سرور لازم نیست؛ Next.js موجود در مخزن برای توسعه/build نسخه‌های توسعه‌یافته UI حفظ شده است.
- PostgreSQL، Redis، Docker و سرور مرکزی وابستگی اجرای MVP نیستند.

## اجرای Windows
در PowerShell:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\run-windows.ps1
```
سرور فقط روی loopback اجرا می‌شود و مرورگر را باز می‌کند. برای توقف، Ctrl+C بزنید.

## اجرای Android / Termux
```bash
pkg update
pkg install python
bash scripts/run-termux.sh
```
سپس در Chrome نشانی `http://127.0.0.1:8000` را باز کنید. اجرای پس‌زمینه ممکن است تحت تأثیر مدیریت باتری Android قرار گیرد.

## توسعه و تست
```bash
python -m pip install -e ".[dev]"
ruff check backend
pytest
```
برای تغییر مسیر داده:
```bash
APP_DATA_DIR=/path/to/private/data
```
در Windows از متغیر محیطی `APP_DATA_DIR` استفاده کنید.

## دریافت آگهی
در داشبورد، URL صفحه جزئیات عمومی آگهی با الگوی `https://divar.ir/v/...` وارد می‌شود. دریافت در Worker محلی انجام می‌شود. Adapter فقط میزبان دقیق Divar، HTTPS و پاسخ HTML محدودشده را می‌پذیرد؛ redirect را دنبال نمی‌کند و IPهای غیرعمومی را رد می‌کند. در 401/403/429/451 عملیات متوقف می‌شود. فقط metadata عمومی آگهی ذخیره می‌شود؛ داده تماس خصوصی جمع‌آوری نمی‌شود.

## وضعیت فاز یک
هسته SQLite، صف پایدار، Worker، API داشبورد، UI پایه و Adapter محدودشده پیاده‌سازی شده‌اند. نتیجه CI و اجرای واقعی روی دستگاه‌های کاربر باید جداگانه تأیید شود؛ تا قبل از آن سازگاری runtime روی هر دو سیستم‌عامل قطعی اعلام نمی‌شود.

## مستندات
- [معماری](docs/architecture/overview.md)
- [Local Runtime](docs/architecture/local-runtime.md)
- [گزارش فاز یک](docs/phase-1-implementation.md)
- [نقشه راه](docs/roadmap.md)
