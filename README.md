# Fire Alarm Backend (Django)

Production-ready Django REST API for the fire alarm system: users, devices, and machine (zone) telemetry.

## What this codebase fixes

- **No hardcoded secrets**: `SECRET_KEY`, DB and external DB credentials come from environment variables.
- **Single auth model**: Custom `User` with email login and role (`admin` / `member`); JWT for API auth.
- **Correct machine data schema**: `MachineData.device_id` is not unique so multiple rows per device are allowed.
- **No duplicate URLs**: One place for each endpoint; no repeated or conflicting routes.
- **Explicit permissions**: Admin-only for user/device write; authenticated read for dashboard and machine data.
- **Structured logging**: Uses `logging` instead of `print()` for errors and info.
- **Optional external DB**: Machine data can be read/written from an external MySQL via env (e.g. existing hardware DB).

## Setup

```bash
cd fire_alarm_backend
python -m venv venv
source venv/bin/activate   # or Windows: venv\Scripts\activate
pip install -r requirements/development.txt
cp .env.example .env      # edit .env with your values
export DJANGO_SETTINGS_MODULE=config.settings.development
python manage.py migrate
python manage.py createsuperuser  # optional
python manage.py runserver
```

API base: `http://127.0.0.1:8000/api/v1/`

### MySQL (local)

To use MySQL instead of SQLite, run MySQL via Docker and point Django at it:

```bash
docker compose up -d mysql
```

Ensure `.env` has `DJANGO_DB_ENGINE=mysql` and the `MYSQL_*` vars (see `.env.example`; defaults match the Docker MySQL user `fire_alarm` / password `fire_alarm`). Then:

```bash
python manage.py migrate
```

### Dummy / real-time data

- **One-off seed** (demo device + initial rows):
  ```bash
  python manage.py seed_dummy_data
  ```
  Creates device `DEMO-001` and 20 machine data rows. Use `--rows 50` for more.

- **Real-time simulation** (ongoing inserts every few seconds):
  ```bash
  python manage.py run_dummy_realtime
  ```
  Run in a separate terminal; inserts a new row for `DEMO-001` every 5s. Use `--interval 3` or `--device OTHER-ID` as needed. Stop with Ctrl+C.

- **50 devices** (DEMO-001 .. DEMO-050):
  ```bash
  python manage.py seed_50_devices
  ```
  Creates 50 devices. Use `--rows 5` to seed 5 initial machine data rows per device.

- **Real-time for all 50 devices** (one row per device every N seconds):
  ```bash
  python manage.py run_dummy_realtime_all
  ```
  Run in a separate terminal; each cycle inserts one row for each of the 50 devices. Use `--interval 5` (default). Stop with Ctrl+C.

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/v1/health/` | No | Health check |
| POST | `/api/v1/login/` | No | Login; returns `token`, `refresh`, `role` |
| POST | `/api/v1/signup/` | No | Register; body: `user_id`, `name`, `email`, `password`, `role` |
| GET | `/api/v1/signup/<user_id>/` | Yes | Get user by user_id |
| DELETE | `/api/v1/signup/<user_id>/` | Admin | Delete user |
| GET/POST | `/api/v1/users/` | Admin | List / create users |
| GET/POST | `/api/v1/devices/` | Yes (POST admin) | List / create devices |
| GET/PUT/DELETE | `/api/v1/devices/<id>/` | Yes (PUT/DELETE admin) | Device detail |
| POST | `/api/v1/machine-data/` | Yes | Insert machine data |
| GET | `/api/v1/machine-data/<device_id>/` | Yes | Latest data for device |
| GET | `/api/v1/dashboard/` | Yes | Role-based welcome message |

Use header: `Authorization: Bearer <access_token>` for protected endpoints.

## Production

- Set `DJANGO_SETTINGS_MODULE=config.settings.production`
- Set `DJANGO_SECRET_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`
- Use MySQL by setting `MYSQL_NAME`, `MYSQL_USER`, `MYSQL_PASSWORD`, etc.
- Run with gunicorn: `gunicorn config.wsgi:application --bind 0.0.0.0:8000`
