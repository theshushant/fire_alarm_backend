"""
Production settings: no DEBUG, secure cookies, optional MySQL.
Minimal config: allow all hosts and all CORS origins by default (no env required).
"""
from .base import *  # noqa: F401, F403
import os

DEBUG = False
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("DJANGO_SECRET_KEY must be set in production")

# Allow all hosts; no ALLOWED_HOSTS env required.
ALLOWED_HOSTS = ["*"]

# Allow all CORS origins; no CORS_ALLOWED_ORIGINS env required.
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# Database: use MySQL in production when MYSQL_NAME is set; else keep base default.
if os.environ.get("MYSQL_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ["MYSQL_NAME"],
            "USER": os.environ.get("MYSQL_USER", "root"),
            "PASSWORD": os.environ["MYSQL_PASSWORD"],
            "HOST": os.environ.get("MYSQL_HOST", "127.0.0.1"),
            "PORT": os.environ.get("MYSQL_PORT", "3306"),
            "OPTIONS": {
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
                "connect_timeout": 10,
            },
        }
    }

# Security headers and cookies.
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = os.environ.get("SECURE_SSL_REDIRECT", "false").lower() in ("true", "1", "yes")
