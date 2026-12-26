# Adapter دیوار

## اجزای فاز یک
- `backend/app/divar_adapter.py`: NormalizedAd، parser، client و collection service.
- `backend/app/persistence/postgres_ads.py`: ذخیره وضعیت جاری و تاریخچه تغییر محتوا.
- `backend/migrations/001_ads_and_history.sql`: جداول ads و ad_versions.

## قرارداد
ورودی client فقط URL جست‌وجوی عمومی HTTPS دیوار با مسیر `/s/` است. خروجی parser فهرستی از NormalizedAd شامل شناسه منبع، URL عمومی، عنوان، توضیحات، دسته، مکان عمومی، زمان مشاهده/جمع‌آوری و fingerprint است.

## رفتار ایمن
- نرخ پیش‌فرض: حداقل ۳ ثانیه بین درخواست‌ها.
- سقف پیش‌فرض: ۲۰ درخواست برای هر نمونه client.
- timeout: ۱۵ ثانیه؛ حداکثر پاسخ: ۳ مگابایت.
- در 429 و 401/403/451 کلاینت متوقف می‌شود؛ retry خودکار وجود ندارد.
- تغییرمسیر به میزبان غیر از divar.ir رد می‌شود.
- CAPTCHA، ورود، کنترل دسترسی و محدودیت منبع دور زده نمی‌شوند.
- داده تماس یا شناسه خصوصی استخراج و ذخیره نمی‌شود.

## PostgreSQL
برای اتصال runtime درایور psycopg 3 نصب شود:
```powershell
python -m pip install "psycopg[binary]>=3.2,<4"
```
اتصال از DATABASE_URL خوانده شود. سپس migration `backend/migrations/001_ads_and_history.sql` اجرا شود. هیچ credential واقعی در مخزن قرار نگیرد.

## Dedup و history
کلید یکتا `(source, source_record_id)` است. fingerprint از title، description، category_path و location ساخته می‌شود. مشاهده بدون تغییر فقط last_seen_at را تغییر می‌دهد؛ تغییر محتوا یک snapshot جدید در ad_versions ثبت می‌کند. نسخه‌های قبلی overwrite نمی‌شوند.

هیچ کد اجرایی از divar-browser کپی نشده است؛ پیاده‌سازی مستقل بر اساس قرارداد و ممیزی انجام شده است.
