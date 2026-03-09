"""
Base Django settings for fire_alarm_backend.
All environment-agnostic and shared settings live here.
Fixes: No hardcoded secrets; SECRET_KEY and DB credentials come from environment
in development.py / production.py to prevent accidental commit of credentials.
"""
import logging
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# BASE_DIR: project root (parent of config/)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load .env from project root so SENTRY_DSN, DB vars, etc. are set when running manage.py
load_dotenv(BASE_DIR / ".env")

# ---------------------------------------------------------------------------
# Security (overridden in production)
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-in-production")
DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() in ("true", "1", "yes")
ALLOWED_HOSTS = ["*"]  # allow all hosts; no env required

# ---------------------------------------------------------------------------
# Application definition
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "corsheaders",
    "rest_framework",
    # rest_framework_simplejwt does not require INSTALLED_APPS entry
    # Local
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Custom user model — fixes: single auth model; no dependency on Django's
# default User (username); we use email + custom fields like role.
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "api.User"

# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ---------------------------------------------------------------------------
# Database — base config; actual credentials from env in env-specific settings.
# Fix: No hardcoded DB password in source code.
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# ---------------------------------------------------------------------------
# Password validation — keeps default Django validators for strength.
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static files (leading slash so admin CSS/JS resolve correctly in production)
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# ---------------------------------------------------------------------------
# Default primary key
# ---------------------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# REST Framework — JWT auth, throttling, parsers.
# Fix: Explicit auth so all APIViews get consistent auth; throttle to reduce
# brute-force and abuse; no default permission so we set per-view.
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/hour",
        "user": "10000/hour",  # dashboard polls every 2s; 200/hour was too low
    },
}

# ---------------------------------------------------------------------------
# Simple JWT — tokens valid for 100 years (effectively lifetime; no expiry in practice).
# ---------------------------------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=365 * 100),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=365 * 100),
}

# ---------------------------------------------------------------------------
# Logging — console + file. See docs/LOGGING.md for where and how to view logs.
# ---------------------------------------------------------------------------
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": LOG_DIR / "django.log",
            "maxBytes": 5 * 1024 * 1024,  # 5 MB
            "backupCount": 5,
            "formatter": "verbose",
        },
        "file_error": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": LOG_DIR / "django_error.log",
            "maxBytes": 5 * 1024 * 1024,
            "backupCount": 5,
            "formatter": "verbose",
            "level": "ERROR",
        },
    },
    "root": {
        "handlers": ["console", "file", "file_error"],
        "level": "INFO",
    },
    "loggers": {
        "api": {
            "level": "INFO",
            "propagate": False,
            "handlers": ["console", "file", "file_error"],
        },
    },
}

# ---------------------------------------------------------------------------
# Sentry — error and logging tracking (only when SENTRY_DSN is set). COMMENTED OUT.
# ---------------------------------------------------------------------------
# _sentry_dsn = os.environ.get("SENTRY_DSN")
# if _sentry_dsn:
#     import sentry_sdk
#     from sentry_sdk.integrations.django import DjangoIntegration
#     from sentry_sdk.integrations.logging import LoggingIntegration
#
#     sentry_sdk.init(
#         dsn=_sentry_dsn,
#         environment=os.environ.get("SENTRY_ENVIRONMENT", "development"),
#         integrations=[
#             DjangoIntegration(),
#             LoggingIntegration(
#                 level=logging.INFO,  # capture INFO and above as breadcrumbs
#                 event_level=logging.WARNING,  # send WARNING and above as Sentry events
#             ),
#         ],
#         traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
#         send_default_pii=False,
#     )
