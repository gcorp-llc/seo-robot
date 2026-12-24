from django.db import models

class SiteConfig(models.Model):
    name = models.CharField(max_length=255, verbose_name="نام سایت")
    main_url = models.URLField(verbose_name="آدرس اصلی سایت")
    articles_url = models.URLField(verbose_name="آدرس بخش مقالات")
    audit_authorized = models.BooleanField(
        default=False,
        verbose_name="اجازهٔ ممیزی این سایت تأیید شده است؟",
        help_text="فقط دامنه‌هایی را فعال کنید که مالک آن هستید یا اجازهٔ ممیزی آن‌ها را دارید.",
    )
    search_engines_enabled = models.BooleanField(default=True, verbose_name="جستجو در موتورهای جستجو فعال باشد؟")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "تنظیمات سایت"
        verbose_name_plural = "تنظیمات سایت‌ها"

    def __str__(self):
        return self.name

class Keyword(models.Model):
    site = models.ForeignKey(SiteConfig, related_name='keywords', on_delete=models.CASCADE)
    word = models.CharField(max_length=255, verbose_name="کلمه کلیدی")

    class Meta:
        verbose_name = "کلمه کلیدی"
        verbose_name_plural = "کلمات کلیدی"

    def __str__(self):
        return self.word

class SearchEngine(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام موتور جستجو")
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "موتور جستجو"
        verbose_name_plural = "موتورهای جستجو"

    def __str__(self):
        return self.name

class ProxySource(models.Model):
    url = models.URLField(verbose_name="لینک دریافت لیست پروکسی")
    last_sync = models.DateTimeField(auto_now=True, verbose_name="آخرین همگام‌سازی")

    class Meta:
        verbose_name = "منبع پروکسی"
        verbose_name_plural = "منابع پروکسی"

    def __str__(self):
        return self.url

class Proxy(models.Model):
    url = models.CharField(max_length=255, verbose_name="URL پروکسی (e.g. http://user:pass@ip:port)")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    last_checked = models.DateTimeField(auto_now=True, verbose_name="آخرین بررسی")
    status_code = models.IntegerField(null=True, blank=True, verbose_name="کد وضعیت")
    success_count = models.IntegerField(default=0, verbose_name="تعداد موفق")
    failure_count = models.IntegerField(default=0, verbose_name="تعداد ناموفق")

    class Meta:
        verbose_name = "پروکسی"
        verbose_name_plural = "پروکسی‌ها"

    def __str__(self):
        return self.url

class Device(models.Model):
    name = models.CharField(max_length=255, verbose_name="نام دستگاه")
    config_json = models.JSONField(verbose_name="تنظیمات دستگاه (JSON)")
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "دستگاه"
        verbose_name_plural = "دستگاه‌ها"

    def __str__(self):
        return self.name

class BotJob(models.Model):
    STATUS_CHOICES = [
        ('pending', 'در انتظار'),
        ('running', 'در حال اجرا'),
        ('completed', 'تکمیل شده'),
        ('failed', 'ناموفق'),
    ]
    site = models.ForeignKey(SiteConfig, on_delete=models.CASCADE, verbose_name="سایت")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="وضعیت")
    progress = models.IntegerField(default=0, verbose_name="پیشرفت")
    current_step = models.CharField(max_length=255, blank=True, verbose_name="مرحله فعلی")
    started_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان شروع")
    finished_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان پایان")
    log = models.TextField(blank=True, verbose_name="لاگ")
    dry_run = models.BooleanField(default=False, verbose_name="اجرای آزمایشی (بدون مرورگر)")
    scheduled_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان برنامه‌ریزی شده")

    class Meta:
        verbose_name = "ممیزی SEO"
        verbose_name_plural = "ممیزی‌های SEO"
        indexes = [models.Index(fields=["-started_at"], name="botjob_started_idx")]

    def __str__(self):
        return f"Job for {self.site.name} at {self.started_at}"

class CrawledLink(models.Model):
    site = models.ForeignKey(SiteConfig, related_name='crawled_links', on_delete=models.CASCADE)
    url = models.URLField(max_length=500, verbose_name="آدرس")
    is_visited = models.BooleanField(default=False, verbose_name="بازدید شده")
    status_code = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="وضعیت HTTP")
    page_title = models.CharField(max_length=500, blank=True, verbose_name="عنوان صفحه")
    meta_description = models.CharField(max_length=1000, blank=True, verbose_name="توضیحات متا")
    h1_count = models.PositiveSmallIntegerField(default=0, verbose_name="تعداد تیترهای H1")
    discovered_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان کشف")

    class Meta:
        verbose_name = "لینک کرال شده"
        verbose_name_plural = "لینک‌های کرال شده"
        indexes = [
            models.Index(
                fields=["site", "-discovered_at"],
                name="crawled_site_date_idx",
            )
        ]

    def __str__(self):
        return self.url


class JobLog(models.Model):
    LEVEL_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
    ]
    job = models.ForeignKey(BotJob, related_name='logs', on_delete=models.CASCADE, verbose_name="عملیات")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="زمان")
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='info', verbose_name="سطح")
    message = models.TextField(verbose_name="پیام")

    class Meta:
        verbose_name = "لاگ عملیات"
        verbose_name_plural = "لاگ‌های عملیات"
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.job_id}: {self.message[:50]}"


class VisitLog(models.Model):
    site = models.ForeignKey(SiteConfig, related_name='visits', on_delete=models.CASCADE, verbose_name="سایت")
    url = models.URLField(max_length=1000, verbose_name="آدرس")
    domain = models.CharField(max_length=255, blank=True, verbose_name="دامنه")
    proxy_url = models.CharField(max_length=255, blank=True, verbose_name="پروکسی")
    success = models.BooleanField(default=False, verbose_name="موفق")
    duration = models.FloatField(default=0, verbose_name="مدت (ثانیه)")
    visited_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان بازدید")

    class Meta:
        verbose_name = "بازدید"
        verbose_name_plural = "بازدیدها"
        ordering = ['-visited_at']

    def __str__(self):
        return self.url
