# نمای کلی معماری

## تصمیم معماری اصلی
محصول یک **Local Web Application** است. روی هر دستگاه میزبان (Windows یا Android/Termux) یک سرور محلی اجرا می‌شود؛ سرور، داشبورد وب و API را از همان Origin ارائه می‌کند. کاربر فقط مرورگر را باز می‌کند.

هر نصب مستقل است:
- یک فرایند Local Server
- یک دیتابیس SQLite محلی
- یک صف پایدار و Worker محلی
- فضای فایل و تنظیمات محلی
- یک Web Dashboard مشترک

هیچ سرور مرکزی یا همگام‌سازی اجباری وجود ندارد. داده دو دستگاه جداست، مگر اینکه در فاز آینده قابلیت همگام‌سازی اختیاری و امن جداگانه طراحی شود.

## نمای اجرایی
```text
Windows Host                         Android / Termux Host
     |                                         |
  Start Server                              Start Server
     |                                         |
  127.0.0.1:8000                            127.0.0.1:8000
     |                                         |
  Browser                                   Chrome
     |                                         |
     +----------- Web Dashboard ---------------+
                         |
                  Same-Origin API
                         |
                  FastAPI Local Server
                         |
        +----------------+----------------+
        |                |                |
     SQLite          Job Queue       Local Files
    (WAL mode)      (SQLite table)    (private)
                         |
                  Local Worker
                         |
              Divar / Business Adapters
```

این دو ستون دو نصب جداگانه‌اند؛ خطوط مشترک فقط نشان می‌دهند که از یک کد و قرارداد نرم‌افزاری استفاده می‌کنند، نه از یک سرور یا دیتابیس مشترک.

## ساختار منطقی ماژول‌ها
- `integrations/divar`: دریافت کنترل‌شده داده عمومی و تبدیل به قرارداد داخلی.
- `businesses`: تجمیع آگهی‌ها و شواهد کسب‌وکار.
- `opportunities`: امتیازدهی توضیح‌پذیر و تطبیق خدمت.
- `services/ad_optimization`: محصول بهینه‌سازی آگهی.
- `services/product_content`: محصول تولید محتوای محصولات.
- `services/website_builder`: تولید سایت قالب‌محور.
- `orders`: چرخه سفارش و وضعیت‌ها.
- `payments`: پیش‌پرداخت، تسویه، بازپرداخت و تطبیق تراکنش.
- `referrals`: ارجاع رضایت‌مندانه و کمیسیون.
- `automation`: گردش‌کارها، retry و dead-letter.
- `audit`: ثبت رخدادهای حساس و تغییرات مدیریتی.

## اصول طراحی
1. منطق دامنه از UI، سیستم‌عامل و Adapter منبع مستقل می‌ماند.
2. Web UI به شکل Static Export ساخته می‌شود؛ SSR، Server Actions و وابستگی به Node در زمان اجرا نداریم.
3. FastAPI فایل‌های UI و API را از یک Origin ارائه می‌کند؛ CORS در حالت پیش‌فرض لازم نیست.
4. سرور به‌صورت پیش‌فرض فقط روی loopback یعنی `127.0.0.1` bind می‌شود.
5. API ورودی خارجی را با schema validation بررسی می‌کند.
6. عملیات طولانی از طریق Job Queue پایدار محلی اجرا می‌شود؛ بسته‌شدن تب مرورگر نباید Job را متوقف کند.
7. وضعیت Job و داده دامنه در SQLite ذخیره می‌شوند تا پس از restart قابل بازیابی باشند.
8. تراکنش‌های SQLite کوتاه هستند؛ WAL، foreign_keys و busy_timeout فعال می‌شوند.
9. فایل‌های خصوصی خارج از پوشه Static و با نام تصادفی/شناسه داخلی ذخیره می‌شوند.
10. پرداخت و تحویل سمت سرور و idempotent هستند.
11. همه زمان‌ها در UTC ذخیره و در UI محلی نمایش داده می‌شوند.
12. در پاسخ 429 یا نشانه محدودسازی منبع، جمع‌آوری متوقف می‌شود.

## پشته فنی
- Local Server/API: Python + FastAPI + Uvicorn
- Web UI اجرایی فاز یک: فایل Static فارسی (HTML/CSS/JS) که FastAPI مستقیماً سرو می‌کند.
- Next.js + React + TypeScript در پوشه `frontend` برای توسعه رابط پیشرفته‌تر حفظ شده و در CI با Static Export بررسی می‌شود؛ در runtime فعلی لازم نیست.
- Runtime Database: SQLite
- Job Queue: جدول پایدار SQLite و Worker محلی
- Local Storage: فایل‌سیستم دستگاه
- Tests: pytest، تست API و تست E2E مرورگر در فازهای مربوطه

Node.js فقط برای توسعه و build رابط Next.js استفاده می‌شود. داشبورد عملیاتی فعلی به Node.js وابسته نیست؛ در دستگاه مقصد فقط Python Local Server و مرورگر لازم است.

## خارج از دامنه نسخه مستقل
- الزام به سرور آنلاین، PostgreSQL، Redis یا Object Storage
- همگام‌سازی خودکار بین دستگاه‌ها
- Microservices و معماری چندعاملی
- ارسال پیام انبوه یا تماس سرد خودکار
- فروش بانک اطلاعات تماس
- Website Builder آزاد با کدنویسی دلخواه؛ فقط قالب‌های کنترل‌شده
