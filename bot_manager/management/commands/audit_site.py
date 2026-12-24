from django.core.management.base import BaseCommand, CommandError
from bot_manager.models import SiteConfig, BotJob
from bot_manager.tasks import run_site_audit_task


class Command(BaseCommand):
    help = "Audit an authorized site with the same crawler used by the dashboard."

    def add_arguments(self, parser):
        parser.add_argument("--site-id", type=int, help="SiteConfig id to audit.")
        parser.add_argument("--all", action="store_true", help="Audit all authorized sites.")

    def handle(self, *args, **options):
        site_id = options.get("site_id")
        run_all = options.get("all")

        if run_all:
            sites = list(SiteConfig.objects.filter(audit_authorized=True))
            if not sites:
                raise CommandError("No sites are authorized for auditing.")
            for site in sites:
                self._audit_site(site)
            self.stdout.write(self.style.SUCCESS("All authorized site audits finished."))
            return

        if not site_id:
            raise CommandError("Provide --site-id or --all.")
        try:
            site = SiteConfig.objects.get(id=site_id)
        except SiteConfig.DoesNotExist as exc:
            raise CommandError(f"Site {site_id} not found") from exc
        if not site.audit_authorized:
            raise CommandError("This site is not authorized for auditing.")
        self._audit_site(site)

    def _audit_site(self, site):
        job = BotJob.objects.create(
            site=site,
            status="pending",
            current_step="در انتظار شروع ممیزی",
        )
        self.stdout.write(f"Auditing site {site.id} (job {job.id})...")
        run_site_audit_task(job.id)
        job.refresh_from_db()
        if job.status == "failed":
            raise CommandError(f"Audit failed for site {site.id}; inspect job {job.id}.")
        self.stdout.write(self.style.SUCCESS(f"Audit completed for site {site.id}."))
