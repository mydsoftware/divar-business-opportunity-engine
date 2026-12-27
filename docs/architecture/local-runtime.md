# معماری اجرای محلی

هر میزبان Windows یا Android/Termux یک سرور مستقل اجرا می‌کند:
- Python/FastAPI روی همان دستگاه و فقط روی `127.0.0.1:8000`.
- داشبورد وب در مرورگر همان دستگاه.
- SQLite، Job Queue و فایل‌های هر نصب مستقل هستند.
- سرور مرکزی، PostgreSQL و Redis برای اجرای عادی لازم نیستند.
- بستن تب مرورگر Job را متوقف نمی‌کند؛ Worker در فرایند سرور اجرا می‌شود.

## مسیر داده
`Browser -> FastAPI -> SQLite Repository -> Local Worker -> Divar Adapter`

FastAPI داشبورد فارسی را از `backend/app/static/index.html` ارائه می‌کند. این UI مستقل از Node.js است؛ Node در runtime لازم نیست.

## ذخیره‌سازی
- Windows: `%LOCALAPPDATA%/MYD/BusinessOpportunityEngine/engine.sqlite3`
- Termux: `$HOME/.local/share/myd-business-engine/engine.sqlite3`
- مسیر قابل override با `APP_DATA_DIR`.
- SQLite WAL، Foreign Keys و busy timeout فعال است.
- Jobهای running با lease/heartbeat بعد از crash قابل بازیابی‌اند.
- backup باید با SQLite Online Backup API یا توقف کنترل‌شده گرفته شود، نه کپی خام DB فعال.

## دریافت داده دیوار
Adapter فقط HTTPS و host دقیق `divar.ir` یا `www.divar.ir` را می‌پذیرد و مسیر `/v/*` را لازم دارد. DNS به IP عمومی resolve و اتصال TLS به همان IP pin می‌شود؛ نام میزبان برای SNI و اعتبارسنجی گواهی حفظ می‌شود. Redirect دنبال نمی‌شود. سقف پاسخ ۲ مگابایت، timeout برابر ۱۲ ثانیه و فاصله حداقل ۵ ثانیه بین درخواست‌های Worker است. در پاسخ 401/403/429/451 عملیات متوقف می‌شود. فقط metadata عمومی آگهی ذخیره می‌شود.

## محدودیت نسخه اول
- Parser از metadata/JSON-LD عمومی استفاده می‌کند و ممکن است با تغییرات Divar نیازمند به‌روزرسانی باشد.
- URL صفحه جزئیات را کاربر وارد می‌کند؛ جستجوی خودکار دسته‌ها و pagination در فاز بعدی طراحی می‌شود.
- Android ممکن است Worker را هنگام توقف Termux توسط سیستم‌عامل متوقف کند؛ اجرای پس‌زمینه نامحدود تضمین نمی‌شود.
- سرور فقط loopback است؛ دسترسی از دستگاه دیگر در شبکه محلی فعال نیست.
