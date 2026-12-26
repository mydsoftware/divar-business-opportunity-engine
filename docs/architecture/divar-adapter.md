# Adapter دیوار و سیاست استفاده مجدد

## تصمیم معماری
مخزن `mydsoftware/divar-browser` یک پروژه مستقل است و Fork نمی‌شود. پروژه حاضر فقط قابلیت‌های عمومی و قابل اقتباس را پس از ممیزی، در Adapter مستقل خود پیاده‌سازی می‌کند.

## قابلیت‌های قابل بررسی برای اقتباس
- چرخه‌عمر Playwright و مدیریت context/page.
- استخراج DOM و پیمایش تدریجی/Lazy Load.
- اعتبارسنجی URL آگهی و استخراج شناسه.
- رجیستری دسته‌بندی و فیلترهای جست‌وجو.
- نرمال‌سازی داده و content fingerprint.
- حذف تکراری و ثبت تاریخچه اجرا.
- مدیریت timeout، retry محدود و توقف در 429.
- تست‌های واحد برای parser و normalizer.

## اجزایی که منتقل نمی‌شوند
- رابط کاربری Tkinter.
- مدیریت پروفایل Chrome برای اشخاص مختلف.
- منطق ارسال پیام و چت.
- فایل‌های مجوز ارسال پیام و allowlist.
- state و تنظیمات اختصاصی کاربرد فعلی Divar Browser.

## روند انتقال امن
1. ثبت commit مبنای مخزن مبدأ و فهرست فایل‌های بررسی‌شده.
2. بررسی وابستگی‌ها، مجوزها، side effectها و coupling.
3. استخراج قرارداد مستقل داخلی؛ عدم import مستقیم از مسیرهای پروژه مبدأ.
4. بازنویسی یا انتقال گزینشی کد با حفظ انتساب و مجوز لازم.
5. تست parser با fixtureهای ساختگی و داده‌های مجاز.
6. تست سازگاری قرارداد و تست regression.
7. ثبت فایل‌های منتقل‌شده/بازنویسی‌شده در این سند.

## قرارداد Adapter
ورودی: URL جست‌وجوی عمومی HTTPS دیوار با مسیر `/s/`؛ سپس URLهای جزئیات `/v/` همان صفحه به‌صورت ترتیبی دریافت می‌شوند.
خروجی: مجموعه NormalizedAd به‌همراه source metadata، observed_at و collected_at.

Adapter حق ندارد مدل Business، Opportunity، Customer یا Order را مستقیماً بسازد؛ این کار به لایه‌های دامنه مربوط است.

## رفتار در برابر محدودیت منبع
- نرخ پیش‌فرض حداقل ۳ ثانیه و سقف ۲۰ درخواست در هر client.
- timeout پانزده ثانیه و حداکثر پاسخ ۳ مگابایت.
- در 429 یا 401/403/451 کلاینت متوقف می‌شود؛ retry فوری انجام نمی‌شود.
- CAPTCHA، احراز هویت یا کنترل دسترسی دور زده نمی‌شود.
- تغییرمسیر به میزبان غیرمجاز یا HTTP رد می‌شود.
- داده‌ای که منبع عمومی/مجاز بودنش روشن نیست وارد pipeline نمی‌شود.
- اجرای collector دارای سقف تعداد و امکان توقف دستی است؛ هر صفحه جزئیات نیز یک درخواست از همان سقف مصرف می‌کند.

## پیاده‌سازی فاز یک
- `backend/app/divar_adapter.py`: NormalizedAd، parser HTML/JSON-LD، client و collection service.
- `backend/app/persistence/postgres_ads.py`: ذخیره وضعیت جاری و تاریخچه تغییر محتوا.
- `backend/app/ingestion/divar.py`: اتصال client، parser و repository؛ شمارش collected/created/updated/unchanged.
- `backend/app/commands/collect_divar.py`: اجرای دستی و محدودشده از CLI؛ بدون endpoint عمومی و بدون نیاز به auth bypass.
- `backend/migrations/001_ads_and_history.sql`: schema جداول ads و ad_versions.
- `backend/tests/fixtures/`: fixtureهای جست‌وجو و جزئیات آگهی.
- `backend/tests/test_divar_phase1.py`: تست parser، fingerprint، کنترل client و repository.

### قرارداد NormalizedAd
شناسه منبع، URL عمومی، title، description، category_path، location عمومی، observed_at، collected_at و content_fingerprint. فیلد تماس یا اطلاعات خصوصی در قرارداد وجود ندارد.

### Dedup و history
کلید یکتا `(source, source_record_id)` است. fingerprint از title، description، category_path و location ساخته می‌شود. مشاهده بدون تغییر فقط last_seen_at را به‌روز می‌کند؛ تغییر محتوا snapshot جدید می‌سازد. fingerprint می‌تواند در نسخه‌های غیرمتوالی تکرار شود؛ version_number کلید ترتیب است.

## گزارش ممیزی اولیه مخزن مبدأ
مخزن مبدأ در زمان ممیزی:
- Repository: `mydsoftware/divar-browser`
- Branch: `main`
- Tree commit: `6d6fe466f361e171f43289328f8aae8c6ca7dcf7`
- درخت مخزن کامل بود و API مقدار `truncated=false` برگرداند.

| فایل | یافته | تصمیم |
|---|---|---|
| `browser/dom.py` | اسکریپت‌های DOM برای شناسایی لینک‌های /v/، استخراج متن کارت، وضعیت اسکرول و انتظار محتوای جدید | منطق DOM قابل بازطراحی؛ selectorها شکننده و نیازمند fixture هستند |
| `core/ads.py` | اعتبارسنجی میزبان/مسیر، استخراج شناسه، حذف URL تکراری، محدودیت تعداد و تشخیص 429 | نامزد بازنویسی گزینشی و تست واحد |
| `categories/registry.py` | رجیستری metadata دسته‌بندی و اعتبارسنجی فیلدها | ساختار قابل تبدیل؛ پوشش فعلی بازار تجاری ملی کامل نیست |
| `filters/spec.py` | اعتبارسنجی URL، کلمات شامل/مستثنا و فیلترهای ذخیره‌شده | قواعد عمومی قابل اقتباس؛ قرارداد جدید مستقل است |
| `filters/engine.py` | نرمال‌سازی متن و تطبیق محلی کلمات کلیدی | الگوریتم ساده قابل استفاده پس از تست |
| `database/history.py` | SQLite و statusهای پردازش پیام | مستقیماً منتقل نشود؛ schema وابسته به پیام‌رسانی است |
| `browser/worker.py` | Worker بزرگ با مسئولیت‌های ترکیبی مرورگر، SQLite، فیلتر، تأیید پیام و UI events | منتقل نشود؛ فقط الگوی توقف و timeout بازطراحی شود |
| `messaging/consent.py` | allowlist مخصوص مجوز ارسال پیام | منتقل نشود؛ رضایت سفارش/ارجاع مدل جداگانه است |
| `requirements.txt` | وابستگی اصلی Playwright | فقط در صورت نیاز و با نسخه pin شده |
| `.github/workflows/tests.yml` | CI مبتنی بر unittest/Tkinter | کپی نشود |

## محدودیت تست و اقتباس
هیچ کد اجرایی از مخزن مبدأ کپی نشده است. سرویس ingestion خروجی parser را به repository متصل می‌کند؛ endpoint عمومی برای اجرای collector اضافه نشده، چون لایه احراز هویت/مجوز ادمین هنوز در فازهای بعدی است. تست parser و ingestion از fixtureهای HTML استفاده می‌کند و scraping زنده دیوار در CI اجرا نمی‌شود. تست repository هم با fake و هم با PostgreSQL 16 واقعی در CI اجرا شده است. درایور psycopg 3 در extra اختیاری postgres تعریف شده و با uv.lock مدیریت می‌شود.
