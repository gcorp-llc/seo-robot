from django.contrib import admin

from .models import BotJob, CrawledLink, JobLog, SiteConfig


@admin.register(SiteConfig)
class SiteConfigAdmin(admin.ModelAdmin):
    list_display = ("name", "main_url", "audit_authorized", "created_at")
    list_filter = ("audit_authorized",)
    search_fields = ("name", "main_url")
    readonly_fields = ("created_at",)


class JobLogInline(admin.TabularInline):
    model = JobLog
    extra = 0
    can_delete = False
    readonly_fields = ("timestamp", "level", "message")
    ordering = ("timestamp",)

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(BotJob)
class BotJobAdmin(admin.ModelAdmin):
    list_display = ("site", "status", "progress", "started_at", "finished_at")
    list_filter = ("status", "started_at")
    search_fields = ("site__name", "site__main_url")
    readonly_fields = (
        "status",
        "progress",
        "current_step",
        "started_at",
        "finished_at",
        "log",
    )
    inlines = (JobLogInline,)


@admin.register(CrawledLink)
class CrawledLinkAdmin(admin.ModelAdmin):
    list_display = ("url", "site", "status_code", "h1_count", "discovered_at")
    list_filter = ("site", "status_code")
    search_fields = ("url", "page_title", "meta_description")
    readonly_fields = (
        "site",
        "url",
        "is_visited",
        "status_code",
        "page_title",
        "meta_description",
        "h1_count",
        "discovered_at",
    )
