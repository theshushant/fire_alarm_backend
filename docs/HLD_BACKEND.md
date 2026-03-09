# High-Level Design (HLD) — Fire Alarm Backend

## 1. Overview

The Fire Alarm Backend is a **Django REST API** that provides authentication, user and device management, and machine (zone) telemetry for the fire alarm system. It uses a **custom User model** (email as username, role-based access), **JWT** for API auth, and supports **SQLite** (default) or **MySQL** for persistence. Machine data can be ingested from IoT/hardware and read by the frontend for real-time dashboards.

## 2. Goals and Scope

| Goal | Description |
|------|-------------|
| **Auth** | Email/password login; JWT access + refresh tokens; role: admin vs member |
| **Users** | Signup (self), admin add user, list users, get/delete by user_id |
| **Devices** | CRUD; unique device_id; optional company association |
| **Machine data** | One logical row per device (zones 1–8 + timestamp); POST to ingest, GET latest single or bulk |
| **Security** | No hardcoded secrets; env-based config; explicit permissions per endpoint |
| **Operability** | Health check, structured logging, optional MySQL, Docker Compose for local DB |

**Out of scope (for this HLD):** WebSocket streaming, message queues, multi-tenant isolation beyond company FK.

## 3. Architecture

### 3.1 High-Level Block Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     Clients (Frontend / IoT)                      │
└─────────────────────────────────────────────────────────────────┘
                                  │
                                  │ HTTP/REST (JSON, JWT)
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Django Application                             │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │  URL Router (config/urls → api/urls)                         │  │
│  │  /api/v1/health/, login/, signup/, users/, devices/,         │  │
│  │  machine-data/, machine-data/latest/, dashboard/             │  │
│  └─────────────────────────────┬───────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼───────────────────────────────┐  │
│  │  API Views (api/views.py)                                    │  │
│  │  HealthView, LoginView, SignUpView, UserListView,            │  │
│  │  DeviceListView, DeviceDetailView, MachineDataView,          │  │
│  │  MachineDataLatestBulkView, DashboardView                    │  │
│  └─────────────────────────────┬───────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼───────────────────────────────┐  │
│  │  Serializers (api/serializers.py)                            │  │
│  │  Validation, create/update, password hashing                  │  │
│  └─────────────────────────────┬───────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼───────────────────────────────┐  │
│  │  Permissions (api/permissions.py)                            │  │
│  │  IsAdminUser, IsAuthenticatedReadOnly                        │  │
│  └─────────────────────────────────────────────────────────────┘  │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │  Services (api/services/machine_data_service.py)             │  │
│  │  insert_machine_data, get_latest_machine_data,                │  │
│  │  get_latest_machine_data_bulk, cleanup_old_machine_data       │  │
│  └─────────────────────────────┬───────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼───────────────────────────────┐  │
│  │  Models (api/models.py)                                     │  │
│  │  Company, User, Device, MachineData                          │  │
│  └─────────────────────────────┬───────────────────────────────┘  │
└────────────────────────────────┼────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│  Database (SQLite default / MySQL via env)                        │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Technology Stack

| Layer | Technology |
|-------|------------|
| **Framework** | Django 4.x / 5.x |
| **API** | Django REST Framework |
| **Auth** | JWT (djangorestframework-simplejwt), custom User model |
| **DB** | SQLite (default), MySQL (optional via env) |
| **Config** | Environment variables; settings split: base, development, production |

### 3.3 Design Principles

- **No hardcoded secrets:** SECRET_KEY, DB credentials, CORS origins from env.
- **Single auth model:** Custom User (email, role); no duplicate auth backends.
- **Explicit permissions:** Per-view or per-method; admin for write, authenticated for read where applicable.
- **Service layer for machine data:** Views delegate to `machine_data_service`; no raw SQL in views.
- **Structured logging:** `logging` module instead of print; configurable handlers.

## 4. Data Model (Conceptual)

- **Company:** Id (UUID), name, created_at. Users and devices can belong to a company.
- **User:** Id (UUID), user_id (unique), name, email (unique, USERNAME_FIELD), password (hashed), role (admin/member), company (FK), is_admin, is_active, date_joined.
- **Device:** Id (UUID), device_id (unique), company (FK nullable), created_at.
- **MachineData:** Id (UUID), device (FK to Device), zone_1..zone_8 (int), timestamp. **One row per device** (UniqueConstraint on device); insert path upserts that row.

## 5. Key Flows

### 5.1 Login

1. POST `/api/v1/login/` with email, password.
2. LoginSerializer validates; returns user in validated_data.
3. View generates JWT access + refresh via `RefreshToken.for_user(user)`.
4. Response: `token`, `refresh`, `role`.

### 5.2 Signup / User Management

- **Signup:** POST `/api/v1/signup/` (AllowAny); SignUpSerializer creates user via `User.objects.create_user`.
- **List users:** GET `/api/v1/users/` (authenticated).
- **Add user (admin):** POST `/api/v1/users/` (admin); UserSerializer; company from request.user.company.
- **Get user:** GET `/api/v1/signup/<user_id>/`; **Delete:** DELETE same (admin only).

### 5.3 Device CRUD

- **List:** GET `/api/v1/devices/` (authenticated).
- **Create:** POST `/api/v1/devices/` (admin); device_id unique check; company from request.user.
- **Detail:** GET/PUT/DELETE `/api/v1/devices/<uuid:pk>/` (GET any auth; PUT/DELETE admin). CASCADE delete removes related MachineData.

### 5.4 Machine Data

- **Ingest:** POST `/api/v1/machine-data/` with device_id, zone_1..zone_8 (optional). Service resolves or creates Device by device_id; upserts single MachineData row per device.
- **Latest by device:** GET `/api/v1/machine-data/<device_id>/`; returns one record or default (all zones "1", timestamp null) with message.
- **Bulk latest:** GET `/api/v1/machine-data/latest/`; returns list of latest row per device (for dashboard polling). Responses use `Cache-Control: no-store` to avoid caching.

### 5.5 Dashboard

- GET `/api/v1/dashboard/` (authenticated); returns role-based welcome message (admin vs member).

## 6. API Endpoint Summary

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/v1/health/` | No | Health check |
| POST | `/api/v1/login/` | No | Login; returns token, refresh, role |
| POST | `/api/v1/signup/` | No | Register |
| GET | `/api/v1/signup/<user_id>/` | Yes | Get user |
| DELETE | `/api/v1/signup/<user_id>/` | Admin | Delete user |
| POST | `/api/v1/token/refresh/` | No | Refresh access token (body: refresh) |
| GET/POST | `/api/v1/users/` | Yes (POST admin) | List / create users |
| GET/POST | `/api/v1/devices/` | Yes (POST admin) | List / create devices |
| GET/PUT/DELETE | `/api/v1/devices/<id>/` | Yes (PUT/DELETE admin) | Device detail |
| POST | `/api/v1/machine-data/` | Yes | Insert machine data |
| GET | `/api/v1/machine-data/<device_id>/` | Yes | Latest data for device |
| GET | `/api/v1/machine-data/latest/` | Yes | Latest data for all devices (bulk) |
| GET | `/api/v1/dashboard/` | Yes | Role-based welcome |

## 7. Security and Configuration

- **JWT:** Access token lifetime (e.g. 24h), refresh (e.g. 7 days) in settings.
- **CORS:** Allowed origins from env in production.
- **Throttling:** Anon and user rate limits in DRF settings (e.g. anon 30/hour, user 10000/hour for polling).
- **Database:** Default SQLite; MySQL via `DJANGO_DB_ENGINE=mysql` and `MYSQL_*` env vars; Docker Compose for local MySQL.

## 8. Deployment View

- **WSGI:** Gunicorn (e.g. `gunicorn config.wsgi:application --bind 0.0.0.0:8000`).
- **Settings:** `DJANGO_SETTINGS_MODULE=config.settings.production`.
- **Env:** SECRET_KEY, ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS, DB vars. Optional: Sentry, file logging.
