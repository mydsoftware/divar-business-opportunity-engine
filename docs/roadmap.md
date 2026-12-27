# نقشه راه و معیارهای پذیرش

## فاز صفر — پایه‌گذاری و طراحی
- [x] مخزن مستقل ایجاد و دسترسی نوشتن تأیید شد.
- [x] تصمیم‌های کسب‌وکار و سه محصول در Idea Hub ثبت شد.
- [x] README، معماری اولیه و قراردادهای دامنه بازبینی شد.
- [x] ممیزی ساختار و فایل‌های کلیدی divar-browser؛ اجرای تست مبدأ انجام نشده و انتقال کد صورت نگرفته است.
- [x] ثبت commit مبنا و ماتریس قابلیت‌های قابل اقتباس.
- [x] قرارداد API نسخه v1 و DTOهای Pydantic با سیاست رد فیلدهای ناشناخته تعریف شد.
- [x] تست‌های اعتبارسنجی DTO شامل زمان timezone-aware، امتیاز، پذیرش شرایط و جلوگیری از مبلغ کلاینت اضافه اضافه شد.
- [x] lockfileهای Python و npm ثبت شدند.
- [x] بازبینی امنیتی طراحی پرداخت، callback، مجوز مالکیت سفارش و تحویل فایل مستند شد.
- [x] CI اصلی روی commit مبنای فعلی موفق است.
- [x] معماری Local-First و مدل «یک سرور محلی + یک داشبورد مرورگر روی هر دستگاه» تصویب و مستند شد.
- [x] SQLite به‌عنوان دیتابیس محلی؛ صف پایدار SQLite؛ Worker محلی؛ Static Web UI و same-origin API انتخاب شدند.
- [x] امنیت loopback، استقلال داده هر دستگاه، backup و محدودیت‌های Android/Termux مستند شدند.
- [ ] CI نسخه‌های Python 3.12 و 3.14 و بازه جدید Python را با lockfile نهایی تأیید کند.
- [ ] Next.js Static Export در CI build شود.
- [ ] معیارهای نصب/اجرای محلی Windows و Android/Termux با smoke test در فازهای اجرایی بعدی تأیید شوند.

### معیار پایان فاز صفر
مستندات و قراردادهای Local-First بازبینی شده باشند؛ lockfileها با بازه Python سازگار باشند؛ CI روی Python 3.12 و 3.14، lint/test Backend، audit و build وب را با موفقیت اجرا کند؛ سرور پیش‌فرض فقط روی loopback تعریف شده باشد؛ هیچ کد مبدأ بدون ممیزی وارد نشده باشد. اجرای واقعی Windows و Android در فاز پیاده‌سازی و smoke test انجام می‌شود، نه اینکه صرفاً از روی مستندات موفق اعلام شود.

## فاز یک — هسته اجرای محلی و دریافت داده
- [ ] SQLite database layer و migrationها
- [ ] Local Server lifecycle و سرو فایل‌های Static
- [ ] Job Queue پایدار و Worker محلی
- [ ] Windows/Termux launcher و health/readiness
- [ ] Divar Adapter با محدودیت نرخ و توقف امن
- [ ] NormalizedAd و persistence
- [ ] Deduplication و history
- [ ] تست parser و fixtures

## فاز دو — تشخیص کسب‌وکار و فرصت
- [ ] Business grouping با evidence
- [ ] Scoring نسخه‌دار و توضیح‌پذیر
- [ ] Service matching
- [ ] داشبورد صف فرصت‌ها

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
- [ ] Customer portal محلی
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
- داشبورد روی localhost هر دستگاه اجرا شود و برای اجرای عادی به سرور مرکزی نیاز نداشته باشد.
