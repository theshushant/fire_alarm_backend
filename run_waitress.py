"""
Run Django with Waitress for IIS HttpPlatformHandler.
IIS sets PORT via environment variable; this script starts the WSGI app on that port.
Usage (on Windows): venv\\Scripts\\python.exe run_waitress.py
"""
import os
import sys

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

from waitress import serve
from config.wsgi import application

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    serve(application, host="127.0.0.1", port=port)
