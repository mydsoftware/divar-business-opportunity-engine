# موتور فرصت‌یابی تجاری و فروش خدمات دیجیتال

سامانه‌ای مستقل برای شناسایی فرصت‌های احتمالی کسب‌وکار از داده عمومی آگهی و ارائه خدمات دیجیتال. مدل اجرا تک‌نفره و Automation-first است.

## محصولات MVP
1. بهینه‌سازی آگهی
2. تولید محتوای محصولات
3. طراحی سایت قالب‌محور

## اصول داده
داده عمومی آگهی برای کشف فرصت است، نه اثبات نیاز یا قصد خرید. ارتباط بازاریابی فقط از مسیر مجاز و با رضایت مخاطب انجام می‌شود. داده تماس خصوصی یا بانک شماره خام محصول قابل فروش نیست. CAPTCHA، کنترل دسترسی یا محدودیت حفاظتی منبع دور زده نمی‌شود.

## فاز یک
- Adapter مستقل Divar و parser HTML/JSON-LD
- مدل NormalizedAd و fingerprint SHA-256
- کنترل نرخ، سقف تعداد، timeout و توقف در 429/محدودیت دسترسی
- PostgreSQL tables: ads و ad_versions
- Deduplication و history تغییر محتوا

گزارش: [فاز یک](docs/phase-reports/phase-1.md)

### درایور PostgreSQL
در محیط اجرای Backend:
```powershell
python -m pip install "psycopg[binary]>=3.2,<4"
```
اتصال فقط از DATABASE_URL خوانده شود. migration `backend/migrations/001_ads_and_history.sql` روی دیتابیس توسعه اجرا شود.

## تست
```powershell
uv sync --locked --extra dev
uv run --locked ruff check backend
uv run --locked pytest
```
تست‌های فاز یک با HTML fixtures اجرا می‌شوند؛ scraping زنده بخشی از CI نیست.
