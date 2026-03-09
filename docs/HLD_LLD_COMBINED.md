# Fire Alarm System — Combined High-Level and Low-Level Design

This document provides a **combined** High-Level Design (HLD) and Low-Level Design (LLD) for the full Fire Alarm system: **Frontend (React)** and **Backend (Django REST API)** as one integrated system.

---

# Part A: High-Level Design (Combined)

## A.1 System Overview

The Fire Alarm System consists of:

1. **Frontend (FE):** React SPA — login, signup, role-based dashboards (admin vs viewer), device and user management, real-time zone monitoring with optional alarm sound.
2. **Backend (BE):** Django REST API — JWT auth, users, devices, and machine (zone) telemetry; one logical row per device for zone values.

**Actors:** End users (admin, member/viewer), optional IoT/hardware (POST machine data).

## A.2 System Context

```
                    ┌──────────────────┐
                    │   End User        │
                    │   (Browser)       │
                    └────────┬─────────┘
                             │
                             │ HTTPS
                             ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     Fire Alarm System                                    │
│  ┌─────────────────────────────┐    ┌─────────────────────────────────┐ │
│  │  Frontend (React SPA)       │    │  Backend (Django REST API)        │ │
│  │  - Auth (JWT in context)    │───▶│  - /api/v1/login, signup,        │ │
│  │  - Dashboard (poll 3s)       │    │    users, devices, machine-data  │ │
│  │  - Devices / Users CRUD     │    │  - JWT auth, role-based perms   │ │
│  │  - Viewer vs Admin routes   │    │  - SQLite / MySQL                 │ │
│  └─────────────────────────────┘    └────────────────┬────────────────┘ │
│                                                         │                 │
│                                                         ▼                 │
│                                              ┌──────────────────────┐     │
│                                              │  Database            │     │
│                                              │  (SQLite / MySQL)    │     │
│                                              └──────────────────────┘     │
└────────────────────────────────────────────────────────────────────────┘
                             ▲
                             │ POST /api/v1/machine-data/
                    ┌────────┴────────┐
                    │  IoT / Hardware │
                    │  (optional)     │
                    └────────────────┘
```

## A.3 Technology Stack (Combined)

| Layer | Frontend | Backend |
|-------|----------|---------|
| **Runtime** | Browser | Python 3.x |
| **Framework** | React 18, TypeScript | Django |
| **API / HTTP** | Axios (REST client) | Django REST Framework |
| **Auth** | JWT in localStorage + AuthContext | JWT (Simple JWT), custom User model |
| **Data** | Local state, Context | SQLite / MySQL, Django ORM |
| **Build / Run** | Vite, npm | Gunicorn (production), manage.py runserver (dev) |

## A.4 End-to-End Flows

### A.4.1 Authentication

1. User opens FE → Login page.
2. FE: POST `/api/v1/login/` with email, password.
3. BE: Validate (LoginSerializer), issue JWT access + refresh, return token, refresh, role.
4. FE: Store in localStorage, AuthContext.login(), navigate to /dashboard (admin) or /dashboard/viewer (member).
5. Subsequent requests: FE adds header `Authorization: Bearer <access_token>`.
6. On 401: FE calls POST `/api/v1/token/refresh/` with refresh; on success retry request; on failure logout and redirect to /.

### A.4.2 Dashboard (Zone Monitoring)

1. User opens Dashboard (admin or viewer).
2. FE: GET `/api/v1/devices/` → list of devices.
3. FE: Poll GET `/api/v1/machine-data/latest/` every 3s → list of { device_id, zone_1..zone_8, timestamp }.
4. FE: Render table (devices × zones); zone "1" = alarm (red), "0" = OK (green). If any zone "1", play alarm sound.
5. BE: MachineData is one row per device; bulk endpoint returns all current rows.

### A.4.3 Device / User Management

1. Admin opens Devices or Users.
2. FE: GET `/api/v1/devices/` or `/api/v1/users/` for list.
3. Add: FE POST with body; BE validates (serializer), checks permissions (admin for POST), saves.
4. Edit device: FE GET `/api/v1/devices/<id>/`, form; PUT same URL. Delete: DELETE same URL.
5. Viewer routes: same GET; no POST/PUT/DELETE UI.

### A.4.4 Machine Data Ingestion (e.g. from IoT)

1. Client POST `/api/v1/machine-data/` with device_id, zone_1..zone_8 (Bearer token).
2. BE: Resolve or create Device by device_id; upsert single MachineData row for that device.
3. Next dashboard poll includes this device’s latest data.

## A.5 Security and NFRs

- **Secrets:** No hardcoded secrets; FE uses env (VITE_API_BASE_URL); BE uses env (SECRET_KEY, DB, CORS).
- **Auth:** JWT; refresh reduces re-login; FE single client with 401 handling.
- **Authorization:** BE enforces per endpoint (AllowAny, IsAuthenticated, IsAdminUser).
- **Throttling:** BE rate limits (anon, user) to reduce abuse.
- **CORS:** BE allows only configured origins in production.

---

# Part B: Low-Level Design (Combined)

## B.1 Frontend Module Map

| Module | Path | Responsibility |
|--------|------|----------------|
| API client | `src/api/client.ts` | Axios instance, baseURL from env, auth header, 401 → refresh/retry or logout |
| Auth context | `src/context/AuthContext.tsx` | token, refresh, role in state + localStorage; login/logout; isAdmin |
| Protected route | `src/components/ProtectedRoute.tsx` | Require auth; if adminOnly and !isAdmin → redirect to viewer |
| Layout / Nav / Sidebar | `src/components/*` | Shell and role-aware navigation |
| Pages | `src/pages/*` | Login, Dashboard, DashboardViewer, Devices, DevicesViewer, AddDevice, EditDevice, Users, UsersViewer, AddUser |
| Types | `src/types/index.ts` | User, Device, ZoneData, LoginResponse, Role |
| App | `src/App.tsx` | AuthProvider, BrowserRouter, Routes (as per HLD route matrix) |

## B.2 Backend Module Map

| Module | Path | Responsibility |
|--------|------|----------------|
| Models | `api/models.py` | Company, User (custom), Device, MachineData |
| Serializers | `api/serializers.py` | Validation and create/update for User, Device, SignUp, Login |
| Views | `api/views.py` | Health, Login, SignUp, UserList, DeviceList/Detail, MachineData, MachineDataLatestBulk, Dashboard |
| Permissions | `api/permissions.py` | IsAdminUser, IsAuthenticatedReadOnly |
| Machine data service | `api/services/machine_data_service.py` | insert_machine_data, get_latest_machine_data, get_latest_machine_data_bulk, cleanup |
| URL config | `config/urls.py`, `api/urls.py` | Root and /api/v1/* routes |
| Settings | `config/settings/base.py`, development, production | App config, DRF, JWT, DB, logging |

## B.3 API Contract (Key Endpoints)

| Method | Path | Auth | Request / Response (summary) |
|--------|------|------|------------------------------|
| GET | /api/v1/health/ | No | → { status: "ok" } |
| POST | /api/v1/login/ | No | { email, password } → { token, refresh, role } |
| POST | /api/v1/token/refresh/ | No | { refresh } → { access } |
| POST | /api/v1/signup/ | No | { user_id, name, email, password, role? } → { message, user_id } |
| GET | /api/v1/signup/<user_id>/ | Yes | → User object |
| DELETE | /api/v1/signup/<user_id>/ | Admin | → 204 |
| GET/POST | /api/v1/users/ | Yes (POST admin) | GET → User[]; POST body → User |
| GET/POST | /api/v1/devices/ | Yes (POST admin) | GET → Device[]; POST { device_id } → Device |
| GET/PUT/DELETE | /api/v1/devices/<id>/ | Yes (PUT/DELETE admin) | Device CRUD |
| POST | /api/v1/machine-data/ | Yes | { device_id, zone_1..zone_8? } → { message } |
| GET | /api/v1/machine-data/<device_id>/ | Yes | → { message, data: ZoneData } |
| GET | /api/v1/machine-data/latest/ | Yes | → { message, data: ZoneData[] } |
| GET | /api/v1/dashboard/ | Yes | → { message } |

## B.4 Data Model (Backend — Summary)

- **Company:** id (UUID), name, created_at.
- **User:** id (UUID), user_id, name, email, password (hashed), role, company_id, is_admin, is_active, date_joined. USERNAME_FIELD = email.
- **Device:** id (UUID), device_id (unique), company_id, created_at.
- **MachineData:** id (UUID), device_id (FK to Device), zone_1..zone_8 (int), timestamp. Unique per device; CASCADE on device delete.

## B.5 Configuration (Combined)

| Component | Variable | Purpose |
|-----------|----------|---------|
| FE | VITE_API_BASE_URL | Backend base URL (e.g. https://api.example.com) |
| BE | DJANGO_SETTINGS_MODULE | config.settings.development / production |
| BE | DJANGO_SECRET_KEY | Django secret |
| BE | ALLOWED_HOSTS | Comma-separated hosts |
| BE | CORS_ALLOWED_ORIGINS | Allowed origins for FE |
| BE | DJANGO_DB_ENGINE | sqlite / mysql |
| BE | MYSQL_* | DB name, user, password, host, port (if MySQL) |

## B.6 Deployment (Combined)

- **Frontend:** `npm run build` → serve `dist/` (e.g. Nginx, CDN). Set VITE_API_BASE_URL to backend URL.
- **Backend:** `gunicorn config.wsgi:application --bind 0.0.0.0:8000`; use production settings and env.
- **Database:** SQLite file or MySQL; run migrations; optional Docker Compose for local MySQL.
- **Optional:** Alarm sound at FE `public/alarm_sound.mp3` for dashboard.

---

For more detail on **Frontend only**, see `fire_alarm_frontend/docs/HLD_FRONTEND.md` and `fire_alarm_frontend/docs/LLD_FRONTEND.md`.  
For **Backend only**, see `fire_alarm_backend/docs/HLD_BACKEND.md` and `fire_alarm_backend/docs/LLD_BACKEND.md`.
