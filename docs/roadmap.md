# نقشه راه

## فاز صفر — پایه‌گذاری و طراحی
- [x] مخزن، معماری، قراردادهای API و DTOها
- [x] lockfileها، CI و ممیزی امنیت وابستگی‌ها
- [x] ممیزی divar-browser بدون انتقال کد اجرایی

## فاز یک — دریافت و استانداردسازی داده
- [x] Adapter مستقل و parser fixture-based
- [x] NormalizedAd و fingerprint قطعی
- [x] محدودیت نرخ، سقف درخواست و توقف امن در 429/محدودیت دسترسی
- [x] PostgreSQL schema برای ads و ad_versions
- [x] Deduplication و تاریخچه نسخه‌ای
- [x] تست‌های parser، client و repository
- [x] مستندسازی محدودیت‌ها و گزارش فاز

**محدودیت پذیرش:** تست زنده دیوار و PostgreSQL واقعی در CI اجرا نمی‌شوند. درایور psycopg 3 باید در محیط اجرا نصب شود. Pagination و scheduler خارج از دامنه این فاز هستند.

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
- [ ] قالب معرفی، شرکتی و فروشگاهی
- [ ] فرم ورودی و asset manager
- [ ] preview و بازبینی مشتری
- [ ] export/deploy کنترل‌شده

## فاز پنج — سفارش و پرداخت
- [ ] Customer portal، Service catalog و snapshot قیمت
- [ ] deposit/balance، verify سمت سرور و idempotency
- [ ] delivery authorization

## فاز شش — اتوماسیون و ارجاع
- [ ] job orchestration، retry امن و human review
- [ ] consent-aware referral و commission ledger

## فاز هفت — ممیزی و پایلوت
- [ ] E2E، امنیت، backup/restore، observability و پایلوت
