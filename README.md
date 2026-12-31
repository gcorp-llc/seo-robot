# SEO Auditor

ابزار مدیریت و ممیزی فنی SEO برای دامنه‌هایی که مالک آن‌ها هستید یا اجازهٔ بررسی‌شان را دارید. برنامه صفحات HTML را به‌صورت محدود و قابل‌ردیابی می‌خزد و عنوان، توضیحات متا، تعداد H1 و وضعیت HTTP را ذخیره می‌کند.

## محدوده و رفتار ایمن

- پیش از اجرا، مجوز ممیزی هر دامنه باید در Django Admin تأیید شود.
- خزش فقط در مبدأ (scheme/host/port) ثبت‌شده انجام می‌شود؛ پیوندهای خارجی و تغییرمسیرهای خارج از مبدأ نادیده گرفته می‌شوند.
- برنامه `robots.txt` را رعایت می‌کند و اگر نتواند سیاست آن را بخواند، ممیزی را متوقف می‌کند.
- هر اجرا حداکثر ۲۵ صفحه را با فاصلهٔ ثابت یک‌ثانیه‌ای بررسی می‌کند؛ فقط HTML تا سقف ۲ مگابایت خوانده می‌شود.
- هیچ بازدید مصنوعی، کلیک روی نتایج جستجو، جعل هویت مرورگر، حل CAPTCHA یا چرخش پروکسی انجام نمی‌شود.
- گزارش صفحات، یافته‌های SEO و وضعیت هر اجرا در پنل مدیریت و داشبورد نگهداری می‌شود.

## نیازمندی‌ها

- Python 3.12 یا بالاتر (در محیط توسعهٔ فعلی: Python 3.14)
- Django 6.1.4
- Node.js 20 یا بالاتر و npm برای ساخت CSS (در محیط فعلی: Node 24.20.0 و npm 11.19.0)

وابستگی‌های Python در `requirements.txt` با نسخه‌های مشخص‌شده قفل شده‌اند. نسخهٔ Django هنگام آماده‌سازی این راهنما، 6.1.4 بود.

## نصب در Windows

دستورهای زیر را از ریشهٔ پروژه در PowerShell اجرا کنید. در این راهنما از `python` استفاده می‌شود؛ وجود Python Launcher (`py`) لازم نیست.

### مرحلهٔ ۱: بررسی ابزارها

```powershell
python --version
node --version
npm --version
```

نسخهٔ Python باید 3.14 باشد. اگر `python` پیدا نشد، Python 3.14 را از نصب‌کنندهٔ رسمی نصب کنید، گزینهٔ افزودن به `PATH` را فعال کنید و یک PowerShell جدید باز کنید.

### مرحلهٔ ۲: ساخت محیط مجازی

در خروجی نصب فعلی، Python ماژول استاندارد `venv` را ندارد؛ بنابراین این دو دستور را اجرا کنید:

```powershell
python -m pip install --upgrade virtualenv
python -m virtualenv .venv
```

اگر نصب Python شما `venv` را دارد، می‌توانید به‌جای آن از `python -m venv .venv` استفاده کنید.

### مرحلهٔ ۳: نصب وابستگی‌های Python

برای اینکه مطمئن شوید از Python محیط پروژه استفاده می‌کنید، این دستورها را مستقیم اجرا کنید؛ فعال‌سازی محیط با `Activate.ps1` ضروری نیست:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### مرحلهٔ ۴: نصب و ساخت CSS

```powershell
npm ci --prefix theme\static_src
npm run build --prefix theme\static_src
```

برای بررسی وابستگی‌های npm:

```powershell
npm audit --prefix theme\static_src
```

Lockfile پروژه به‌روزرسانی شده و در بررسی فعلی هیچ آسیب‌پذیری npm گزارش نشد.

### مرحلهٔ ۵: تنظیم متغیرهای اجرای محلی

این متغیرها را در همان ترمینالی که سرور را اجرا می‌کنید تنظیم کنید:

```powershell
$env:DEBUG = "True"
$env:DJANGO_SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))")
$env:ALLOWED_HOSTS = "localhost,127.0.0.1"
Write-Host "برای ترمینال دوم، این کلید را کپی کنید: $env:DJANGO_SECRET_KEY"
```

### مرحلهٔ ۶: آماده‌سازی دیتابیس و کاربر مدیر

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py doctor
```

### مرحلهٔ ۷: اجرای برنامه

در ترمینال اول:

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

در ترمینال دوم، از همان پوشهٔ پروژه، متغیرهای محیطی مرحلهٔ ۵ را دوباره تنظیم کنید؛ مقدار `DJANGO_SECRET_KEY` را همان کلید کپی‌شده بگذارید:

```powershell
$env:DEBUG = "True"
$env:DJANGO_SECRET_KEY = "همان-کلید-ترمینال-اول"
$env:ALLOWED_HOSTS = "localhost,127.0.0.1"
.\.venv\Scripts\python.exe manage.py qcluster
```

**رفع خطاهای رایج PowerShell**

- `py is not recognized`: طبیعی است اگر Python Launcher نصب نباشد؛ دستورهای این راهنما با `python` کار می‌کنند.
- `Activate.ps1 is not recognized`: محیط مجازی ساخته نشده است. مرحلهٔ ۲ را کامل کنید؛ یا بدون فعال‌سازی از `.\.venv\Scripts\python.exe` استفاده کنید.
- `No module named venv`: مرحلهٔ ۲ را با `virtualenv` تکرار کنید.
- اگر فعال‌سازی اختیاری را ترجیح می‌دهید، فقط پس از ساخت موفق محیط اجرا کنید: `.\.venv\Scripts\Activate.ps1`. اما دستورهای مستقیم بالا به تغییر Execution Policy نیاز ندارند.
- هشدار PostCSS دربارهٔ `@property --radialprogress` هنگام ساخت CSS در این پروژه غیرمسدودکننده است؛ build با کد خروج موفق تمام می‌شود و فایل CSS ساخته می‌شود.

در سرور واقعی، `DEBUG=False`، یک کلید محرمانهٔ قوی و `ALLOWED_HOSTS` دقیق تنظیم کنید؛ کلید محرمانه را در مخزن قرار ندهید. پس از پیکربندی و آزمودن TLS در وب‌سرور/پروکسی معکوس، `SECURE_SSL_REDIRECT=True` را فعال کنید. HSTS (`SECURE_HSTS_SECONDS`) را فقط پس از اطمینان از HTTPS کامل دامنه فعال کنید.

## نشانی‌های دسترسی

داشبورد در `http://127.0.0.1:8000/` و پنل مدیریت در `http://127.0.0.1:8000/admin/` در دسترس است. ورود اولیه/رمز ثابت در پروژه تعریف نشده است؛ از `createsuperuser` استفاده کنید.

## نحوهٔ کار

1. در پنل مدیریت، یک `SiteConfig` بسازید.
2. `main_url` و `articles_url` را در یک مبدأ وارد کنید.
3. مالکیت یا اجازهٔ ممیزی را با گزینهٔ «اجازهٔ ممیزی این سایت تأیید شده است؟» تأیید کنید.
4. از داشبورد «شروع ممیزی» را انتخاب کنید.
5. پیشرفت اجرا، لاگ‌ها و یافته‌های صفحات را در داشبورد یا بخش‌های `Bot jobs` و `Crawled links` پنل مدیریت ببینید.

کاربر staff باید وارد شده باشد. اجراها با POST و CSRF محافظت می‌شوند. در صورت توقف صف، وضعیت و جزئیات خطا در رکورد عملیات ثبت می‌شود.

## خط فرمان و بررسی سلامت

```powershell
.\.venv\Scripts\python.exe manage.py audit_site --site-id 1
.\.venv\Scripts\python.exe manage.py audit_site --all
.\.venv\Scripts\python.exe main.py --site-id 1
.\.venv\Scripts\python.exe manage.py test bot_manager
```

`--all` فقط سایت‌هایی را اجرا می‌کند که مجوزشان صریحاً تأیید شده باشد. فرمان قدیمی شبیه‌سازی مرورگر و بازدید، جای خود را به ممیزی محدود و مجاز داده است.

## پایگاه داده و صف

SQLite با timeout بیست‌ثانیه‌ای، انتخاب پیش‌فرض توسعه است. برای محیط چندکاربره، PostgreSQL پشتیبانی می‌شود. پس از نصب وابستگی‌ها، متغیرهای زیر را تنظیم و سپس migrationها را اجرا کنید:

```powershell
$env:DB_ENGINE = "postgresql"
$env:DB_NAME = "seo_robot"
$env:DB_USER = "seo_robot"
$env:DB_PASSWORD = "رمز-قوی-و-مدیریت‌شده"
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "5432"
.\.venv\Scripts\python.exe manage.py migrate
```

از دیتابیس پیش از ارتقا نسخه پشتیبان بگیرید؛ `migrate` ساختار را به‌روز می‌کند، اما انتقال خودکار دادهٔ SQLite به PostgreSQL انجام نمی‌دهد. صف Django-Q2 در پیکربندی فعلی از همان دیتابیس ORM استفاده می‌کند.

## نوت‌بوک (Google Colab)

فایل `seo_auditor.ipynb` همان موتور ممیزی را از داخل Google Colab اجرا می‌کند: دریافت مخزن، نصب وابستگی‌ها، بررسی سلامت پروژه، انتخاب سایت با فرم، اجرای ممیزی، مشاهدهٔ لاگ و یافته‌های SEO صفحات. دیتابیس در کولب SQLite است و جدول‌ها خودکار ساخته می‌شوند؛ با پایان نشست، داده‌ها از بین می‌رود. GPU لازم نیست. اگر مخزن خصوصی است، در Secrets کولب مقدار `GITHUB_TOKEN` بسازید. برای اجرای محلی، نوت‌بوک را از ریشهٔ پروژه با `.venv` اجرا کنید. ممیزی فقط برای سایت‌هایی با مجوز تأییدشده اجرا می‌شود.

## فرانت‌اند

منبع CSS در `theme/static_src/` است. پس از تغییرات، `npm run build --prefix theme\static_src` را اجرا کنید. Browser Reload فقط در حالت توسعه فعال است.
