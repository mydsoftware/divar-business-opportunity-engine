# نقشه راه و معیارهای پذیرش

## فاز صفر — پایه‌گذاری و طراحی
- [x] مخزن مستقل و معماری Local-First
- [x] قراردادهای داده و API و CI
- [x] SQLite، صف محلی و امنیت loopback به‌عنوان تصمیم معماری
- [x] CI روی Python 3.12 و 3.14 و build وب در PR فاز صفر

## فاز یک — هسته اجرای محلی و دریافت داده
- [x] SQLite database layer، WAL، Foreign Keys و migration نسخه‌دار
- [x] Local Server، health/readiness و ارائه داشبورد Static
- [x] Job Queue پایدار SQLite و Worker محلی با بازیابی lease
- [x] اسکریپت راه‌اندازی Windows و Termux (نیازمند smoke test روی دستگاه واقعی)
- [x] Divar Adapter محدودشده: HTTPS، host allowlist، DNS/IP public validation، TLS pinning، عدم redirect و سقف پاسخ
- [x] NormalizedAd و persistence metadata عمومی
- [x] Deduplication و history تغییر محتوا
- [x] تست parser، fixture، API و repository
- [x] CI شاخه فاز یک روی Python 3.12.16 و 3.14 و Frontend سبز شد (Commit `b2b212b`).
- [ ] Smoke test واقعی Windows و Android/Termux اجرا و ثبت شود.
- [ ] دریافت یک آگهی عمومی واقعی و صحت Parser تأیید شود.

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
- [ ] قالب معرفی، شرکتی و فروشگاهی
- [ ] فرم ورودی کسب‌وکار و asset manager
- [ ] preview و بازبینی مشتری
- [ ] export/deploy کنترل‌شده

## فاز پنج — سفارش و پرداخت
- [ ] Service catalog و snapshot قیمت
- [ ] deposit/balance و verify سمت سرور
- [ ] idempotency و delivery authorization

## فاز شش — اتوماسیون و ارجاع
- [ ] job orchestration و retry امن
- [ ] human review برای استثناها
- [ ] consent-aware referral و commission ledger

## فاز هفت — ممیزی و پایلوت
- [ ] تست یکپارچه و end-to-end
- [ ] تست امنیت و مجوزها
- [ ] backup/restore drill
- [ ] پایلوت محدود و سپس گسترش مرحله‌ای ملی
