from django.contrib import admin

from .models import (
    BotJob,
    CrawledLink,
    Device,
    JobLog,
    Keyword,
    Proxy,
    ProxySource,
    SearchEngine,
    SiteConfig,
)


class KeywordInline(admin.TabularInline):
    model = Keyword
    extra = 1


@admin.register(SiteConfig)
class SiteConfigAdmin(admin.ModelAdmin):
    list_display = ("name", "main_url", "audit_authorized", "created_at")
    list_filter = ("audit_authorized",)
    search_fields = ("name", "main_url")
    readonly_fields = ("created_at",)
    inlines = (KeywordInline,)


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


@admin.register(SearchEngine)
class SearchEngineAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_editable = ("is_active",)
    ordering = ("name",)


@admin.register(ProxySource)
class ProxySourceAdmin(admin.ModelAdmin):
    list_display = ("url", "last_sync")
    readonly_fields = ("last_sync",)


@admin.register(Proxy)
class ProxyAdmin(admin.ModelAdmin):
    list_display = ("url", "is_active", "latency_ms", "status_code", "last_checked")
    list_filter = ("is_active",)
    search_fields = ("url",)
    readonly_fields = ("last_checked", "status_code", "latency_ms")


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_editable = ("is_active",)
    search_fields = ("name",)
