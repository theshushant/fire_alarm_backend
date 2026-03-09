# Settings package: use base + environment-specific module.
# Fix: Single entry point for settings; DJANGO_SETTINGS_MODULE should point to
# config.settings.development or config.settings.production to avoid mixing dev/prod config.
