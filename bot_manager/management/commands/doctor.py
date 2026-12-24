import django

from django.conf import settings
from django.core.checks import run_checks
from django.core.management.base import BaseCommand
from django.db import connection, connections


class Command(BaseCommand):
    help = "Check Django, database, and project configuration."

    def handle(self, *args, **options):
        issues = run_checks()
        if issues:
            for issue in issues:
                self.stdout.write(self.style.ERROR(str(issue)))
            raise SystemExit(1)

        self.stdout.write(self.style.SUCCESS(f"Django {django.get_version()}: OK"))
        try:
            connection.ensure_connection()
        except Exception as exc:
            self.stderr.write(self.style.ERROR(f"Database: FAIL ({exc})"))
            raise SystemExit(1) from exc
        self.stdout.write(self.style.SUCCESS("Database: OK"))

        queue = getattr(settings, "Q_CLUSTER", {})
        if queue.get("workers", 0) < 1:
            self.stderr.write(self.style.ERROR("Task queue: configure at least one worker"))
            raise SystemExit(1)
        queue_database = queue.get("orm", "default")
        try:
            connections[queue_database].ensure_connection()
        except Exception as exc:
            self.stderr.write(
                self.style.ERROR(f"Task queue database '{queue_database}': FAIL ({exc})")
            )
            raise SystemExit(1) from exc
        self.stdout.write(
            self.style.SUCCESS(f"Task queue: ORM database '{queue_database}' is available")
        )
