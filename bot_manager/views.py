from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django_q.tasks import async_task

from .models import BotJob, CrawledLink, SiteConfig


@staff_member_required(login_url="/admin/login/")
def dashboard(request):
    sites = SiteConfig.objects.all().order_by("name")
    jobs = BotJob.objects.select_related("site").order_by("-started_at")[:10]
    return render(
        request,
        "bot_manager/dashboard.html",
        {
            "sites": sites,
            "jobs": jobs,
            "audited_pages": CrawledLink.objects.count(),
            "recent_pages": CrawledLink.objects.select_related("site")
            .order_by("-discovered_at")[:10],
        },
    )


@staff_member_required(login_url="/admin/login/")
@require_POST
def start_audit(request, site_id):
    site = get_object_or_404(SiteConfig, pk=site_id)
    if not site.audit_authorized:
        messages.error(
            request,
            "برای شروع، مجوز ممیزی این سایت را در پنل مدیریت تأیید کنید.",
        )
        return redirect("dashboard")

    job = BotJob.objects.create(
        site=site,
        status="pending",
        current_step="در انتظار شروع ممیزی",
    )
    try:
        async_task("bot_manager.tasks.run_site_audit_task", job.id)
    except Exception as exc:
        job.status = "failed"
        job.current_step = "صف وظایف در دسترس نیست"
        job.log = str(exc)
        job.save(update_fields=["status", "current_step", "log"])
        messages.error(request, f"ارسال ممیزی به صف ناموفق بود: {exc}")
    else:
        messages.success(request, "ممیزی SEO به صف اضافه شد.")
    return redirect("dashboard")


@staff_member_required(login_url="/admin/login/")
def job_status(request, job_id):
    """وضعیت لحظه‌ای یک عملیات - برای Polling جاوااسکریپت."""
    job = get_object_or_404(BotJob, pk=job_id)
    return JsonResponse(
        {
            "status": job.get_status_display(),
            "status_code": job.status,
            "progress": job.progress,
            "current_step": job.current_step,
            "finished": job.status in ("completed", "failed"),
        }
    )
