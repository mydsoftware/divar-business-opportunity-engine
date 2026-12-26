# قراردادهای داده دامنه

## شناسه‌ها و زمان
- شناسه رکوردها: UUIDv7 یا UUIDv4.
- زمان‌ها: UTC با timezone صریح.
- هر رکورد واردشده از منبع بیرونی باید `source`، `source_record_id`، `source_url` در صورت مجاز بودن، `observed_at` و `collected_at` داشته باشد.

## Ad / NormalizedAd
| فیلد | نوع مفهومی | توضیح |
|---|---|---|
| id | UUID | شناسه داخلی |
| source | enum | منبع داده؛ فعلاً divar |
| source_record_id | string | شناسه آگهی در منبع |
| source_url | URL | پیوند عمومی آگهی |
| title | string | عنوان مشاهده‌شده |
| description | text? | متن عمومی آگهی |
| category_path | string[] | مسیر دسته‌بندی |
| location | object? | شهر/استان در حد داده عمومی |
| observed_at | datetime | زمان مشاهده |
| collected_at | datetime | زمان دریافت |
| content_fingerprint | SHA-256 | اثرانگشت نرمال‌شده برای deduplication |

NormalizedAd در `backend/app/divar_adapter.py` به‌صورت مدل strict پیاده‌سازی شده است. داده تماس خصوصی در این مدل وجود ندارد.

## Ad persistence و history
- جدول `ads`: یک رکورد جاری برای هر ترکیب source و source_record_id.
- جدول `ad_versions`: snapshot هر نسخه محتوایی با version_number.
- مشاهده بدون تغییر محتوا تاریخچه جدید نمی‌سازد و فقط last_seen_at را به‌روز می‌کند.
- تغییر محتوا، نسخه جدید ثبت می‌کند؛ نسخه‌های قبلی overwrite نمی‌شوند.
- fingerprint می‌تواند در طول زمان تکرار شود؛ شماره نسخه برای هر آگهی یکتا است.
- جزئیات SQL در `backend/migrations/001_ads_and_history.sql`.

## Business
| فیلد | نوع مفهومی | توضیح |
|---|---|---|
| id | UUID | شناسه داخلی |
| display_name | string? | نام نمایشی مستند به شواهد |
| category | string? | دسته فعالیت |
| geographic_scope | object? | محدوده جغرافیایی عمومی |
| evidence | JSON | شواهد انتساب آگهی‌ها |
| created_at | datetime | زمان ایجاد |

## BusinessAdLink
پیوند چندبه‌چند آگهی و کسب‌وکار، همراه با confidence، روش تطبیق و شواهد. انتساب قطعی بدون شواهد کافی ممنوع است.

## Opportunity
| فیلد | نوع مفهومی | توضیح |
|---|---|---|
| id | UUID | شناسه |
| business_id | UUID | کسب‌وکار |
| service_code | enum | یکی از خدمات |
| score | integer 0..100 | اولویت بررسی |
| score_version | string | نسخه الگوریتم |
| reasons | JSON[] | دلایل قابل توضیح |
| status | enum | new/reviewed/qualified/dismissed/converted |
| assessed_at | datetime | زمان ارزیابی |

امتیاز، احتمال قطعی خرید یا نیاز اثبات‌شده نیست.

## Customer & Consent
اطلاعات مشتری فقط در زمان ورود داوطلبانه او به فرایند سفارش دریافت می‌شود. رضایت باید شامل purpose، channel، status، captured_at، source و withdrawal_at باشد. داده تماس آگهی‌دهندگان نباید به‌صورت بانک تماس وارد این موجودیت شود.

## Service & Order
Service شامل code، version، price، deposit_percent، input_schema، output_schema و فعال/غیرفعال بودن است. Order باید نسخه قیمت و شرایط زمان خرید را snapshot کند تا تغییر بعدی تعرفه سفارش قبلی را تغییر ندهد.

## Payment
- provider_reference
- order_id
- amount_minor
- currency
- payment_kind: deposit/balance/refund
- status
- idempotency_key
- verified_at

وضعیت پرداخت فقط با تأیید سمت سرور از درگاه یا ثبت مستند پرداخت مجاز تغییر می‌کند؛ redirect مرورگر به‌تنهایی اثبات پرداخت نیست.

## Referral & Commission
ارجاع فقط پس از درخواست و رضایت مشتری ثبت می‌شود. commission_rate/amount، provider، referral_status و شواهد پذیرش سفارش باید قابل حسابرسی باشد.

## GeneratedAsset
شامل order_id، asset_type، object_key، checksum، generation_version، quality_status، created_at و release_status. لینک فایل باید زمان‌دار و پس از احراز مجوز تولید شود.

## وضعیت‌های سفارش
```text
DRAFT
PENDING_DEPOSIT
DEPOSIT_PAID
PROCESSING
QUALITY_REVIEW
AWAITING_BALANCE
PAID
DELIVERED
COMPLETED
CANCELLED
REFUNDED
FAILED
```

## قواعد یکپارچگی
- پرداخت تکراری با idempotency_key خنثی شود.
- مبلغ پرداخت‌شده هرگز از داده ارسالی مرورگر پذیرفته نشود.
- مجموع پرداخت‌های موفق، مانده سفارش را تعیین کند.
- فایل نهایی قبل از مجاز شدن release قابل دریافت نباشد.
- تغییر قیمت سرویس روی سفارش ثبت‌شده اثر نگذارد.
- حذف/عدم تماس مشتری باید در تمام گردش‌کارهای بعدی اعمال شود.
