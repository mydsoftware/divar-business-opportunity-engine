# موتور فرصت‌یابی تجاری و فروش خدمات دیجیتال

> نام محصول و برند فعلاً موقت است. نام فنی مخزن: `divar-business-opportunity-engine`.

سامانه‌ای تک‌نفره و مبتنی بر اتوماسیون برای شناسایی کسب‌وکارهای حرفه‌ای از داده‌های عمومی آگهی، تحلیل فرصت‌های احتمالی و فروش خدمات دیجیتال استاندارد در سطح ایران.

## محصولات MVP
1. **بهینه‌سازی آگهی** — بازنویسی عنوان و متن آگهی و تحویل خروجی قابل استفاده.
2. **تولید محتوای محصولات** — تولید عنوان، ویژگی‌ها و توضیحات دسته‌ای از ورودی فرم/CSV/XLSX.
3. **طراحی سایت** — ساخت سایت معرفی، شرکتی یا فروشگاهی با قالب‌های تأییدشده، پیش‌نمایش و فرایند تحویل.

کاتالوگ دیجیتال جزو سه محصول اولیه نیست و ممکن است بعداً به‌عنوان قابلیت جانبی اضافه شود.

## مدل کسب‌وکار
- درآمد ترکیبی: فروش مستقیم سه محصول + ارجاع رضایت‌مندانه سفارش‌های تخصصی به همکاران.
- اجرا: تک‌نفره و Automation-first؛ سفارش‌های عادی خودکار و استثناها نیازمند بازبینی مدیر.
- بازار هدف: سراسر ایران.
- پرداخت: پیش‌پرداخت و تسویه پس از تأیید خروجی؛ درصد پیش‌پرداخت قابل تنظیم.
- برند: موقت تا اعتبارسنجی بازار.
- توسعه و تست محلی؛ بهره‌برداری نهایی روی سرور آنلاین.

## معماری
Modular Monolith با Python/FastAPI، Next.js، PostgreSQL، Redis/RQ و Object Storage. جزئیات در [معماری](docs/architecture/overview.md)، [قراردادهای داده](docs/architecture/data-contracts.md) و [قرارداد API](docs/architecture/api-contracts.md) آمده است.

## استفاده مجدد از divar-browser
این مخزن Fork پروژه `mydsoftware/divar-browser` نیست. مخزن مبدأ مستقل باقی می‌ماند. قابلیت‌های عمومی و قابل اقتباس پس از ممیزی، در یک Adapter مستقل در این پروژه پیاده‌سازی می‌شوند. رابط Tkinter، منطق پیام‌رسانی و مدیریت پروفایل‌های ارسال منتقل نمی‌شوند. جزئیات در [سیاست اقتباس](docs/architecture/divar-adapter.md).

## اصول داده و ارتباط
- دریافت داده فقط از مسیر عمومی و مجاز و با رعایت شرایط منبع انجام می‌شود.
- منشأ و زمان مشاهده داده ثبت می‌شود.
- امتیاز فرصت، نیاز قطعی یا قصد خرید محسوب نمی‌شود.
- داده تماس خصوصی یا بانک شماره خام محصول قابل فروش نیست.
- ارتباط بازاریابی فقط از مسیر مجاز و با رضایت مخاطب انجام می‌شود.
- CAPTCHA، کنترل دسترسی یا محدودیت حفاظتی منبع دور زده نمی‌شود؛ در پاسخ 429 جمع‌آوری متوقف می‌شود.

## امنیت پرداخت و فایل
طراحی پرداخت، callback، مجوز دانلود، ذخیره‌سازی خصوصی و تهدیدهای اصلی در [بازبینی امنیتی](docs/security/payment-and-files.md) ثبت شده است. این کنترل‌ها تا زمان پیاده‌سازی و اجرای تست‌های منفی، کنترل عملیاتی محسوب نمی‌شوند.

## فاز یک: دریافت و استانداردسازی
- Adapter مستقل با parser HTML/JSON-LD، مدل NormalizedAd و سرویس ingestion متصل به PostgreSQL.
- کنترل نرخ درخواست، سقف تعداد، timeout و توقف fail-closed.
- PostgreSQL tables: ads و ad_versions.
- Dedup شناسه منبع و تاریخچه fingerprint محتوا.
- گزارش فاز: [docs/phase-reports/phase-1.md](docs/phase-reports/phase-1.md).

### نصب درایور PostgreSQL
در محیط اجرای Backend:
```powershell
uv sync --locked --extra dev --extra postgres
```
اتصال با DSN استاندارد `postgresql://...` از متغیر DATABASE_URL انجام می‌شود؛ هیچ credential واقعی در مخزن قرار ندهید. برای اجرای محلی:
```powershell
docker compose up -d postgres
$env:DATABASE_URL = "postgresql://app:app@localhost:5432/business_engine"
uv run --locked --extra postgres python -m app.commands.collect_divar --url "https://divar.ir/s/..."
```
این فرمان schema را به‌شکل idempotent آماده، یک صفحه جست‌وجوی عمومی را می‌خواند و جزئیات آگهی‌های همان صفحه را به‌صورت ترتیبی دریافت و ذخیره می‌کند. سقف پیش‌فرض ۲۰ درخواست و فاصله حداقل ۳ ثانیه است. برای اجرای migration مستقل:
```powershell
Get-Content .\backend\migrations\001_ads_and_history.sql -Raw | docker compose exec -T postgres psql -U app -d business_engine
```


## نسخه‌ها و تست
- Python 3.12.16، Node.js 22.24.0/npm 10.9.9، uv 0.14.0، PostgreSQL 16 و Redis 7.
- قراردادهای API نسخه v1 و DTOهای Pydantic در `backend/app/schemas.py`.
- راهنمای وابستگی‌ها در [dependency policy](docs/architecture/dependency-policy.md)؛ lockfileهای Python و npm در مخزن ثبت شده‌اند.
- اجرای Backend: `uv sync --locked --extra dev --extra postgres && uv run --locked ruff check backend && uv run --locked pytest`.
- اجرای Frontend: `cd frontend && npm ci && npm run lint && npm run build`.

درایور psycopg 3 به‌صورت extra اختیاری postgres در pyproject.toml تعریف و در uv.lock قفل می‌شود. نصب محیط توسعه/دیتابیس با دستور بالا انجام می‌شود. تست‌های parser و ingestion با HTML fixtures اجرا می‌شوند؛ scraping زنده بخشی از CI نیست. تست persistence روی PostgreSQL 16 واقعی در CI اجرا می‌شود.

## اسناد
- [نمای کلی معماری](docs/architecture/overview.md)
- [قراردادهای داده](docs/architecture/data-contracts.md)
- [قرارداد API v1](docs/architecture/api-contracts.md)
- [سیاست نسخه و وابستگی‌ها](docs/architecture/dependency-policy.md)
- [بازبینی امنیتی پرداخت و فایل](docs/security/payment-and-files.md)
- [Adapter دیوار و سیاست استفاده مجدد](docs/architecture/divar-adapter.md)
- [نقشه راه و معیارهای پذیرش](docs/roadmap.md)
- [گزارش فاز یک](docs/phase-reports/phase-1.md)
- [Idea Hub — IDEA-0049](https://github.com/mydsoftware/idea-hub/blob/main/ideas/business/IDEA-0049-divar-business-opportunity-engine.md)
