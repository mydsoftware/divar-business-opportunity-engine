# گزارش فاز یک — دریافت و استانداردسازی داده

## پیاده‌سازی
- Adapter مستقل در `backend/app/divar_adapter.py` با NormalizedAd immutable و strict.
- parser برای کارت‌های /v/، Open Graph، JSON-LD، دسته و مکان عمومی.
- fingerprint قطعی SHA-256 پس از نرمال‌سازی متن.
- HTTP client مبتنی بر urllib با حداقل فاصله درخواست ۳ ثانیه، سقف ۲۰ درخواست، timeout پانزده ثانیه و سقف پاسخ ۳ مگابایت.
- توقف کلاینت در 429 و پاسخ‌های محدودکننده 401/403/451؛ بدون retry خودکار.
- PostgreSQL repository و migration شامل ads و ad_versions.
- سرویس ingestion برای اتصال client/parser به repository و ارائه شمارنده‌های collected/created/updated/unchanged.
- Dedup بر اساس (source, source_record_id) و history فقط هنگام تغییر fingerprint.
- fixtureهای HTML و تست‌های parser/client/repository.

## محدودیت‌های صریح
- تست زنده روی دیوار و اتصال واقعی به PostgreSQL در CI اجرا نمی‌شود.
- تست repository هم با DB-API fake و هم با PostgreSQL 16 واقعی در workflow قفل وابستگی‌ها اجرا می‌شود.
- درایور psycopg 3 در extra اختیاری `postgres` تعریف شده و workflow قفل وابستگی‌ها، `uv.lock` را روی شاخه همین PR تولید می‌کند. نصب محیط دیتابیس: `uv sync --locked --extra dev --extra postgres`.
- هر اجرای CLI یک صفحه جست‌وجو و جزئیات آگهی‌های یافت‌شده را به‌صورت ترتیبی پردازش می‌کند؛ pagination و زمان‌بندی در این فاز نیست.
- ساختار HTML ممکن است تغییر کند؛ fixtureهای عمومی مجاز باید به‌روز نگه داشته شوند.

## امنیت
شماره تماس، اطلاعات پشت login و داده خصوصی در مدل یا parser وجود ندارد. فقط میزبان HTTPS دیوار پذیرفته می‌شود. CAPTCHA، کنترل دسترسی یا محدودیت حفاظتی دور زده نمی‌شود. داده عمومی آگهی به‌تنهایی مجوز تماس تبلیغاتی نیست.

## معیار پذیرش
parser، fingerprint، سقف درخواست، توقف دستی، dedup و ثبت history با تست‌های خودکار پوشش داده شده‌اند. CI شاخه PR: Ruff و ۲۸ تست Backend موفق؛ npm audit، TypeScript و Next.js production build نیز موفق. اتصال واقعی PostgreSQL 16 در CI آزمایش شده است؛ scraping زنده اجرا نشده است.
