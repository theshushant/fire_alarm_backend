# Config package for fire_alarm_backend Django project.
# Load .env first so DJANGO_DB_ENGINE, SENTRY_DSN, etc. are set before settings or PyMySQL init.
import os
from pathlib import Path

from dotenv import load_dotenv

# Try cwd first (when running from project root), then project root from this file
_cwd_env = Path.cwd() / ".env"
_file_root_env = Path(__file__).resolve().parent.parent / ".env"
for _path in (_cwd_env, _file_root_env):
    if _path.exists():
        load_dotenv(_path, override=True)
        break

# Use PyMySQL as MySQLdb when Django is configured to use MySQL (env: DJANGO_DB_ENGINE=mysql).
if os.environ.get("DJANGO_DB_ENGINE") == "mysql":
    import pymysql
    pymysql.install_as_MySQLdb()