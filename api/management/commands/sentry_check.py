"""
Verify Sentry and .env: run after manage.py has loaded .env.
Usage: python manage.py sentry_check [--debug]
(Sentry code is currently commented out; this command reports disabled state.)
"""
import os
from pathlib import Path

from django.core.management.base import BaseCommand
# import sentry_sdk  # Sentry commented out


class Command(BaseCommand):
    help = "Print whether Sentry is initialized and SENTRY_DSN is set (after .env loaded by manage.py)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--debug",
            action="store_true",
            help="Print CWD and .env path (from manage.py location).",
        )

    def handle(self, *args, **options):
        if options.get("debug"):
            # manage.py loads from Path(__file__).resolve().parent for manage.py
            manage_dir = Path(__file__).resolve().parent.parent.parent  # api/management/commands -> project root
            env_path = manage_dir / ".env"
            self.stdout.write(f"CWD: {Path.cwd()}")
            self.stdout.write(f".env path (project root): {env_path}")
            self.stdout.write(f".env exists: {env_path.exists()}")
        dsn_set = bool(os.environ.get("SENTRY_DSN"))
        # initialized = sentry_sdk.is_initialized()  # Sentry commented out
        self.stdout.write(f"SENTRY_DSN set: {dsn_set}")
        self.stdout.write("Sentry initialized: False (Sentry code commented out)")
