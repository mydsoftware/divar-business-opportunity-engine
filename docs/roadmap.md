# نقشه راه و معیارهای پذیرش

## فاز صفر — پایه‌گذاری و طراحی
- [x] مخزن مستقل ایجاد و دسترسی نوشتن تأیید شد.
- [x] تصمیم‌های کسب‌وکار و سه محصول در Idea Hub ثبت شد.
- [x] README، معماری اولیه و قراردادهای دامنه بازبینی شد.
- [x] ممیزی ساختار و فایل‌های کلیدی divar-browser؛ اجرای تست مبدأ انجام نشده و انتقال کد صورت نگرفته است.
- [x] ثبت commit مبنا و ماتریس قابلیت‌های قابل اقتباس.
- [x] قرارداد API نسخه v1 و DTOهای Pydantic با سیاست رد فیلدهای ناشناخته تعریف شد.
- [x] تست‌های اعتبارسنجی DTO شامل زمان timezone-aware، امتیاز، پذیرش شرایط و جلوگیری از مبلغ کلاینت اضافه شد.
- [x] نسخه‌های پشتیبانی‌شده Python 3.12، Node 22، PostgreSQL 16 و Redis 7 تعیین شد.
- [x] lockfileهای uv.lock و frontend/package-lock.json تولید، اعتبارسنجی و در مخزن commit شدند.
- [x] بازبینی امنیتی طراحی پرداخت، callback، مجوز مالکیت سفارش و تحویل فایل مستند شد.
- [x] ممیزی npm audit و رفع آسیب‌پذیری‌ها؛ خروجی نهایی ۰ آسیب‌پذیری شد.
- [x] skeleton backend/frontend، Docker Compose و CI اولیه وجود دارد.

### معیار پایان فاز صفر
مستندات و قراردادها بازبینی شده باشند؛ مخزن ساختار اجرایی، lint/test و CI داشته باشد؛ lockfileها در مخزن باشند، CI نصب lockfile-based را با موفقیت اجرا کند و هیچ آسیب‌پذیری High/Critical شناخته‌شده در وابستگی‌ها باقی نماند؛ هیچ کد مبدأ بدون ممیزی وارد نشده باشد.

## فاز یک — دریافت و استانداردسازی داده
- [x] Divar Adapter مستقل با URL validation و parser fixture-based
- [x] NormalizedAd immutable و fingerprint قطعی
- [x] کنترل نرخ، سقف تعداد، timeout و توقف امن در 429/محدودیت دسترسی
- [x] PostgreSQL schema برای ads و ad_versions
- [x] Deduplication بر اساس شناسه منبع و fingerprint محتوا
- [x] تاریخچه نسخه‌ای فقط هنگام تغییر محتوا
- [x] تست parser، client و repository با fixture/fake
- [x] مستندسازی محدودیت‌ها و گزارش فاز

### محدودیت پذیرش فاز یک
تست زنده دیوار در CI اجرا نمی‌شود؛ PostgreSQL 16 واقعی در CI برای تست integration بالا می‌آید. درایور psycopg 3 باید در محیط اجرا نصب و migration روی PostgreSQL توسعه اعمال شود. Pagination و scheduler در این فاز نیستند. اجرای workflow تولید lockfile با نصب psycopg، Ruff، ۲۲ تست Backend، npm audit، TypeScript و build موفق انجام شده است.

## فاز دو — تشخیص کسب‌وکار و فرصت
- [ ] Business grouping با evidence
- [ ] Scoring نسخه‌دار و توضیح‌پذیر
- [ ] Service matching
- [ ] Admin opportunity queue

## فاز سه — محصولات محتوایی
- [ ] Ad Optimizer
- [ ] Product Content Generator
- [ ] ورودی CSV/XLSX و خروجی قابل دانلود
- [ ] quality gates و نسخه‌بندی خروجی

## فاز چهار — Website Builder
- [ ] سه سطح قالب: معرفی، شرکتی، فروشگاهی
- [ ] فرم ورودی کسب‌وکار و asset manager
- [ ] preview و بازبینی مشتری
- [ ] export/deploy کنترل‌شده

## فاز پنج — سفارش و پرداخت
- [ ] Customer portal
- [ ] Service catalog و snapshot قیمت
- [ ] deposit/balance
- [ ] verify سمت سرور و idempotency
- [ ] delivery authorization

## فاز شش — اتوماسیون و ارجاع
- [ ] job orchestration و retry امن
- [ ] human review برای استثناها
- [ ] consent-aware referral
- [ ] commission ledger و گزارش

## فاز هفت — ممیزی و پایلوت
- [ ] تست یکپارچه و end-to-end
- [ ] تست امنیت و مجوزها
- [ ] backup/restore drill
- [ ] observability و alerting
- [ ] پایلوت محدود و سپس گسترش مرحله‌ای ملی

## معیارهای پذیرش کلی
- داده هر آگهی دارای source و observed_at باشد.
- انتساب آگهی به کسب‌وکار همراه evidence و confidence باشد.
- score به همراه reasons و score_version ذخیره شود.
- سه محصول خروجی معتبر تولید کنند.
- callback پرداخت بدون verify سمت سرور سفارش را paid نکند.
- webhook/callback تکراری موجب تراکنش مضاعف نشود.
- فایل نهایی فقط با مجوز تحویل قابل دریافت باشد.
- opt-out مشتری اجرای ارتباط/پیگیری بعدی را متوقف کند.
- تست‌ها در CI اجرا شوند و نتایج واقعی گزارش شوند.
