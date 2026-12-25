# نقشه راه و معیارهای پذیرش

## فاز صفر — پایه‌گذاری و طراحی
- [x] مخزن مستقل ایجاد و دسترسی نوشتن تأیید شد.
- [x] تصمیم‌های کسب‌وکار و سه محصول در Idea Hub ثبت شد.
- [x] README، معماری اولیه و قراردادهای دامنه ثبت شد.
- [x] ممیزی ساختار و فایل‌های کلیدی divar-browser؛ اجرای تست مبدأ هنوز انجام نشده
- [x] ثبت commit مبنا و ماتریس قابلیت‌های قابل اقتباس
- [ ] تعریف schema نهایی API و مدل‌های Pydantic
- [ ] انتخاب نسخه‌های پشتیبانی‌شده Python/Node و ایجاد lockfile
- [x] ایجاد skeleton اولیه backend/frontend، Docker Compose و workflow CI (اجرای نهایی CI هنوز در انتظار است)
- [ ] بازبینی امنیتی طراحی پرداخت و فایل‌ها

### معیار پایان فاز صفر
مستندات و قراردادها بازبینی شده باشند؛ مخزن ساختار اجرایی، lint/test و CI اولیه داشته باشد؛ هیچ کد مبدأ بدون ممیزی وارد نشده باشد.

## فاز یک — دریافت و استانداردسازی داده
- [ ] Divar Adapter با محدودیت نرخ و توقف امن
- [ ] NormalizedAd و persistence
- [ ] Deduplication و history
- [ ] تست parser و fixtures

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
