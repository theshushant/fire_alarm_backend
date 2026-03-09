"""
Development settings: relaxed security, CORS allow all for local frontend,
optional MySQL via env. Fix: Separate dev config so production never
accidentally runs with DEBUG=True or CORS allow all.
"""
from .base import *  # noqa: F401, F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

# CORS: allow frontend dev server (and any origin in dev only).
# Fix: Production must use CORS_ALLOWED_ORIGINS with explicit list.
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# Throttling: disable in dev so dashboard polling and normal use don't hit 429.
REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = []

# Optional: use MySQL in dev if env vars set (e.g. MYSQL_NAME, MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST, MYSQL_PORT).
import os
_db_engine = os.environ.get("DJANGO_DB_ENGINE", "sqlite")
if _db_engine == "mysql":
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("MYSQL_NAME", "fire_alarm"),
        "USER": os.environ.get("MYSQL_USER", "root"),
        "PASSWORD": os.environ.get("MYSQL_PASSWORD", ""),
        "HOST": os.environ.get("MYSQL_HOST", "127.0.0.1"),
        "PORT": os.environ.get("MYSQL_PORT", "3306"),
        "OPTIONS": {
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            "connect_timeout": 10,
        },
    }
