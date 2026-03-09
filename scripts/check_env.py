#!/usr/bin/env python
"""
Debug .env loading. Run from project root: python scripts/check_env.py
No Django – only prints cwd, .env path, and SENTRY_DSN after load_dotenv.
"""
import os
from pathlib import Path

cwd = Path.cwd()
env_by_cwd = cwd / ".env"
env_by_file = Path(__file__).resolve().parent.parent / ".env"

print("CWD:", cwd)
print(".env (cwd) exists:", env_by_cwd.exists(), " path:", env_by_cwd)
print(".env (by __file__) exists:", env_by_file.exists(), " path:", env_by_file)

from dotenv import load_dotenv
for path in (env_by_cwd, env_by_file):
    if path.exists():
        load_dotenv(path, override=True)
        break

val = os.environ.get("SENTRY_DSN")
print("SENTRY_DSN set:", bool(val))
if val:
    print("SENTRY_DSN (first 50 chars):", val[:50] + "...")
