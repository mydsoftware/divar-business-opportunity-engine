# نمای کلی معماری

## اهداف معماری
- یک محصول مستقل از پروژه استخراج دیوار و سایر پروژه‌ها.
- Modular Monolith برای کاهش هزینه نگهداری تک‌نفره.
- جداسازی Adapter منبع داده از منطق کسب‌وکار.
- پردازش پس‌زمینه، قابل تکرار و idempotent.
- امکان تغییر درگاه پرداخت، ارائه‌دهنده مدل و Object Storage بدون بازنویسی دامنه.
- ثبت منشأ داده، رضایت، رخدادهای مالی و Audit Log.

## نمای منطقی
```text
Next.js (Customer Portal + Admin)
             |
          FastAPI
             |
  +----------+-----------+------------------+
  |          |           |                  |
Collector  Business   Service Engine    Orders/Payments
Adapters   Intelligence (3 products)    + Referrals
  |          |           |                  |
  +----------+-----------+------------------+
             |
       PostgreSQL
             |
       Redis + RQ (بعد از پیاده‌سازی Worker)
             |
     Background Workers
             |
       Object Storage
```

## ماژول‌های دامنه
- `integrations/divar`: اتصال منبع، استخراج کنترل‌شده و تبدیل به قرارداد داخلی.
- `businesses`: تجمیع فروشنده/کسب‌وکار و شواهد.
- `opportunities`: امتیازدهی توضیح‌پذیر و تطبیق خدمت.
- `services/ad_optimization`: محصول بهینه‌سازی آگهی.
- `services/product_content`: تولید محتوای محصولات.
- `services/website_builder`: تولید سایت قالب‌محور.
- `orders`: چرخه سفارش و وضعیت‌ها.
- `payments`: پیش‌پرداخت، تسویه، بازپرداخت و تطبیق تراکنش.
- `referrals`: ارجاع رضایت‌مندانه و کمیسیون.
- `automation`: گردش‌کارها، retry و dead-letter.
- `audit`: ثبت رخدادهای حساس و تغییرات مدیریتی.

## اصول طراحی
1. دامنه کسب‌وکار نباید به Playwright یا ساختار DOM دیوار وابسته باشد.
2. همه ورودی‌های خارجی از schema validation عبور می‌کنند.
3. عملیات پرداخت و تحویل باید سمت سرور و idempotent باشند.
4. فایل نهایی فقط بعد از تسویه کامل یا مجوز صریح مدیر قابل دریافت است.
5. مدل امتیازدهی باید score، feature values و دلایل را ذخیره کند.
6. خطای منبع یا پاسخ 429 باید موجب توقف/تعویق امن شود، نه افزایش فشار.
7. همه زمان‌ها در UTC ذخیره و در UI محلی نمایش داده می‌شوند.
8. پول به‌صورت عدد صحیح در کوچک‌ترین واحد پولی تعریف‌شده در سیستم ذخیره می‌شود؛ تبدیل تومان/ریال فقط در لایه پرداخت و نمایش و با قرارداد روشن انجام می‌شود.

## پشته پیشنهادی
- Backend: Python + FastAPI
- Frontend: Next.js + TypeScript
- Database: PostgreSQL 16
- Driver: psycopg 3
- Queue: Redis + RQ پس از پیاده‌سازی پردازش پس‌زمینه
- File storage: S3-compatible Object Storage
- Tests: pytest، تست API و تست یکپارچه با سرویس‌های mock
- Local development on Windows: native PostgreSQL service; Docker Compose remains optional for containerized environments.
- Deployment: سرویس‌های مستقل روی سرور آنلاین؛ Docker Compose فقط در صورت انتخاب استقرار کانتینری.
