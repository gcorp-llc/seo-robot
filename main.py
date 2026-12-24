"""Compatibility entry point for the authorized SEO auditor."""

import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "seo_admin.settings")

from django.core.management import execute_from_command_line


if __name__ == "__main__":
    execute_from_command_line(["manage.py", "audit_site", *sys.argv[1:]])
