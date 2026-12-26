# قراردادهای داده دامنه

## NormalizedAd
| فیلد | نوع | توضیح |
|---|---|---|
| id | UUID | شناسه داخلی |
| source | enum | فعلاً divar |
| source_record_id | string | شناسه آگهی در منبع |
| source_url | HTTPS URL | پیوند عمومی |
| title | string | عنوان عمومی |
| description | text? | متن عمومی |
| category_path | string[] | مسیر دسته یا نامشخص |
| location | object? | شهر/استان عمومی در صورت مشاهده |
| observed_at | datetime | زمان مشاهده |
| collected_at | datetime | زمان دریافت |
| content_fingerprint | SHA-256 | اثرانگشت محتوای نرمال‌شده |

مدل immutable و strict است. فیلد تماس یا داده خصوصی ندارد.

## Persistence
- `ads`: یک رکورد جاری برای هر ترکیب source و source_record_id.
- `ad_versions`: snapshot هر نسخه محتوا با version_number و fingerprint یکتا.
- مشاهده بدون تغییر، نسخه جدید نمی‌سازد و last_seen_at را به‌روز می‌کند.
- تغییر محتوا، نسخه جدید ثبت می‌کند؛ تاریخچه قبلی حذف یا overwrite نمی‌شود.
- SQL در `backend/migrations/001_ads_and_history.sql` قرار دارد.

## سایر موجودیت‌ها
Business، BusinessAdLink، Opportunity، Customer/Consent، Service/Order، Payment، Referral/Commission و GeneratedAsset مطابق قراردادهای قبلی فاز صفر باقی می‌مانند. این جداول در فاز یک ساخته نشده‌اند.
