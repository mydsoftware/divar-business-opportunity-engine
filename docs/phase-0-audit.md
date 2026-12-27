# گزارش ممیزی فاز صفر

تاریخ ممیزی: 2026-12-27  
مخزن: `mydsoftware/divar-business-opportunity-engine`  
شاخه مبنا: `main`  
Commit مبنا: `c3a71f2db7585b7bd4dbd156fbd78099e2bfc601`

## ۱. وضعیت مخزن
- مخزن عمومی و مستقل است.
- Backend اسکلت FastAPI و DTOهای Pydantic دارد.
- Frontend اسکلت Next.js/React/TypeScript دارد.
- قرارداد API v1 و مستندات دامنه/امنیت وجود دارند.
- GitHub Actions شامل CI و workflow تولید lockfile است.
- CI روی commit مبنا `c3a71f2` با نتیجه success ثبت شده است.
- آخرین درخت مخزن کامل بود و پاسخ GitHub مقدار truncated=false داشت.

## ۲. یافته‌های مهم
1. README و overview قبلی، استقرار آنلاین، PostgreSQL و Redis را مبنای اجرا معرفی می‌کردند؛ این با تصمیم Local-First جدید سازگار نیست.
2. Backend فعلی فقط دو endpoint پایه `/health` و `/api/v1` دارد؛ persistence و Worker هنوز پیاده‌سازی نشده‌اند.
3. صفحه فعلی Next.js فقط یک صفحه معرفی اولیه است و داشبورد عملیاتی محسوب نمی‌شود.
4. `docker-compose.yml` برای PostgreSQL/Redis وجود دارد؛ این سرویس‌ها نباید وابستگی اجرای مستقل محصول باشند.
5. `pyproject.toml` و `uv.lock` قبلاً Python 3.12 را محدود کرده بودند؛ Android/Termux موجود کاربر Python 3.14 دارد و باید سازگاری واقعی در CI بررسی شود.
6. یک Pull Request باز با عنوان Windows native PostgreSQL وجود دارد. به دلیل تصمیم SQLite Local-First، این PR نباید بدون بازطراحی دیتابیس به main ادغام شود. کارهای مفید آن فقط پس از تطبیق با معماری جدید قابل استفاده‌اند.
7. Issue فاز یک قبلی PostgreSQL را به‌عنوان persistence هدف ذکر کرده است و باید با SQLite محلی بازنویسی شود.

## ۳. تصمیم معماری مصوب
- یک Web UI مشترک با Next.js Static Export.
- یک FastAPI Local Server در هر دستگاه.
- سرور، فایل‌های Static و API را از یک Origin ارائه می‌کند.
- آدرس پیش‌فرض `http://127.0.0.1:8000`.
- SQLite مستقل در هر نصب، با WAL و migration نسخه‌دار.
- صف Job پایدار روی SQLite و Worker محلی.
- فایل‌ها و تنظیمات در فضای خصوصی همان دستگاه.
- Node.js فقط در زمان build؛ نه در runtime محصول.
- عدم نیاز به PostgreSQL، Redis، Docker یا سرور مرکزی برای اجرای مستقل.
- عدم همگام‌سازی خودکار داده بین Windows و Android.
- دسترسی LAN در MVP غیرفعال؛ bind پیش‌فرض loopback.

## ۴. امنیت
- Host/Origin validation و دفاع در برابر DNS rebinding باید پیش از ارائه قابلیت‌های تغییردهنده state پیاده‌سازی و تست شوند.
- CORS wildcard مجاز نیست.
- عملیات state-changing نیازمند کنترل Origin/CSRF است.
- فایل خصوصی نباید زیر مسیر Static قرار بگیرد.
- Secret محلی در اولین اجرا تولید می‌شود و نباید در Git یا log قرار گیرد.
- محدودیت‌های Android در اجرای پس‌زمینه باید در راهنمای عملیاتی صریح باشند.
- دریافت داده از منبع بیرونی نیازمند اینترنت است؛ خود داشبورد و هسته محلی باید بدون اینترنت قابل اجرا باشند.

## ۵. وضعیت تست و محدودیت گزارش
- CI مبنا روی commit `c3a71f2`: موفق.
- تست‌های موجود Backend در CI اجرا شده‌اند؛ این به معنی وجود تست persistence نیست.
- مستندات امنیت پرداخت، بازبینی طراحی هستند؛ پرداخت و تحویل فایل هنوز پیاده‌سازی نشده‌اند.
- npm audit در گزارش commit مبنا صفر آسیب‌پذیری داشته است؛ باید در CI جدید تکرار شود.
- Windows/Android runtime هنوز روی دستگاه واقعی این فاز نصب و اجرا نشده است.
- هیچ ادعایی درباره اجرای واقعی سرور روی Android یا Windows در این گزارش وجود ندارد.

## ۶. وضعیت lockfile
- محدوده Python در metadata فایل uv.lock با pyproject.toml هم‌راستا شده است؛ اعتبار نهایی آن منوط به اجرای دوباره CI روی head فعلی PR است.

## ۷. موارد باقی‌مانده برای بستن فاز صفر
- پشتیبانی Python 3.12 و 3.14 در manifest، lockfile و CI.
- اطمینان از Static Export و build وب.
- موفقیت همه jobهای CI پس از تغییرات.
- به‌روزرسانی issue فاز یک و تعیین تکلیف PR قدیمی PostgreSQL.

## نتیجه
بخش طراحی و مستندسازی Local-First انجام شده است؛ اما فاز صفر تا تأیید CI پس از تغییرات وابستگی و build بسته محسوب نمی‌شود. پیاده‌سازی runtime و smoke test دستگاه‌ها در فاز یک قرار می‌گیرند.
