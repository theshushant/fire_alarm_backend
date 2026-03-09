"""
Run machine data cleanup manually (e.g. from cron if auto-cleanup is disabled).
Usage: python manage.py cleanup_machine_data [--days 30]
"""
import os

from django.core.management.base import BaseCommand

from api.services.machine_data_service import cleanup_old_machine_data


class Command(BaseCommand):
    help = "Delete machine data rows older than N days (default from MACHINE_DATA_RETENTION_DAYS or 30)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=None,
            help="Retention in days; overrides MACHINE_DATA_RETENTION_DAYS env.",
        )

    def handle(self, *args, **options):
        days = options.get("days")
        if days is None:
            days = int(os.environ.get("MACHINE_DATA_RETENTION_DAYS", "30"))
        deleted = cleanup_old_machine_data(retention_days=days)
        self.stdout.write(self.style.SUCCESS(f"Deleted {deleted} machine data rows older than {days} days."))
