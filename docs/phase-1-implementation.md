# گزارش پیاده‌سازی فاز یک

## موارد پیاده‌سازی‌شده در شاخه
- SQLite Database با WAL، Foreign Keys و migration نسخه‌دار
- Repository برای آگهی‌ها، تاریخچه تغییرات و عملیات
- صف Job پایدار با claim اتمیک و بازیابی leaseهای منقضی
- Local Worker با چرخه start/stop، فاصله حداقل ۵ ثانیه بین درخواست‌های دیوار و اجرای Job دریافت آگهی
- FastAPI Local Server با health/readiness و API داشبورد
- داشبورد فارسی واکنش‌گرا با شمارنده‌ها، لیست آگهی‌ها و ثبت URL
- Divar Adapter محدود به HTTPS، host مجاز، DNS/IP public validation و اتصال pin شده TLS
- عدم دنبال‌کردن redirect، سقف پاسخ ۲ مگابایت و timeout محدود
- توقف عملیات در 401/403/429/451
- ذخیره metadata عمومی آگهی؛ بدون جمع‌آوری داده تماس خصوصی
- اسکریپت راه‌اندازی Windows و Termux
- تست‌های migration، queue، recovery، deduplication، parser و API

## اعتبارسنجی CI
- [x] Python 3.12.16: نصب وابستگی‌های قفل‌شده، Ruff و Pytest موفق.
- [x] Python 3.14: نصب وابستگی‌های قفل‌شده، Ruff و Pytest موفق.
- [x] Frontend: npm audit، TypeScript check و Static Export موفق.
- [x] Push و Pull Request CI برای Commit `b2b212b` موفق.

## موارد نیازمند تأیید عملی
- تست واقعی دریافت آگهی از Divar در محیط کاربر انجام نشده است.
- نصب و اجرای واقعی روی Windows و Samsung/Termux کاربر هنوز smoke test نشده است.
- صحت Parser روی HTML جاری Divar نیازمند fixture واقعی و بازبینی است.

## مرزبندی
در نسخه اول URL صفحه جزئیات را کاربر وارد می‌کند. جستجوی خودکار دسته‌ها، pagination، استخراج انبوه و تشخیص کسب‌وکار در فازهای بعدی هستند. هیچ CAPTCHA، login، محدودیت دسترسی یا کنترل حفاظتی دور زده نمی‌شود.
