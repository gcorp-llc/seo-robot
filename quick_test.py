"""Run the focused SEO auditor test suite."""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "seo_admin.settings")

from django.core.management import execute_from_command_line


if __name__ == "__main__":
    execute_from_command_line(["manage.py", "test", "bot_manager"])
