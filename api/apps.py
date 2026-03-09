import logging
import os
import sys
import threading
import time

# import sentry_sdk
from django.apps import AppConfig

logger = logging.getLogger(__name__)


def _machine_data_cleanup_loop():
    """Background loop: wait, then run machine data cleanup every N hours."""
    import api.services.machine_data_service as svc

    retention_days = int(os.environ.get("MACHINE_DATA_RETENTION_DAYS", "30"))
    interval_hours = float(os.environ.get("MACHINE_DATA_CLEANUP_INTERVAL_HOURS", "24"))
    interval_seconds = max(60, int(interval_hours * 3600))
    # Delay first run so short-lived processes (migrate, shell) exit before we run
    time.sleep(min(60, interval_seconds // 10))
    while True:
        try:
            deleted = svc.cleanup_old_machine_data(retention_days=retention_days)
            if deleted:
                logger.info("Machine data auto-cleanup: deleted %s old rows (older than %s days).", deleted, retention_days)
        except Exception as e:
            logger.exception("Machine data auto-cleanup failed: %s", e)
            # sentry_sdk.capture_exception(e)
        time.sleep(interval_seconds)


class ApiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api"
    verbose_name = "Fire Alarm API"

    def ready(self):
        if os.environ.get("MACHINE_DATA_AUTO_CLEANUP", "true").lower() in ("true", "1", "yes"):
            # Skip starting thread for one-off management commands
            if len(sys.argv) >= 2 and sys.argv[1] in (
                "migrate", "makemigrations", "shell", "test", "flush", "loaddata", "dumpdata",
                "createsuperuser", "changepassword", "collectstatic",
            ):
                return
            t = threading.Thread(target=_machine_data_cleanup_loop, daemon=True)
            t.start()
            logger.info("Machine data auto-cleanup started (retention from MACHINE_DATA_RETENTION_DAYS, interval from MACHINE_DATA_CLEANUP_INTERVAL_HOURS).")
