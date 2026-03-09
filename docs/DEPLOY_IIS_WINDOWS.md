# Deploying Fire Alarm Backend and Frontend on Windows with IIS

This guide walks you through hosting the **Django backend** and **Vite/React frontend** on Windows using Internet Information Services (IIS).

---

## Architecture Overview

- **Backend**: Django app runs behind IIS via **HttpPlatformHandler**; a Python WSGI server (Waitress) handles requests.
- **Frontend**: Built React app (static files) served by IIS; **URL Rewrite** sends all routes to `index.html` for client-side routing.
- **Options**: Either two IIS sites (e.g. `api.yoursite.com` and `yoursite.com`) or one site with the frontend as default and the backend as a virtual application (e.g. `/api`).

---

## Prerequisites

1. **Windows Server** or **Windows 10/11 Pro** with IIS enabled.
2. **IIS**: Turn on via *Turn Windows features on or off* → *Internet Information Services* → enable:
   - Web Management Tools → IIS Management Console
   - World Wide Web Services → Application Development → **CGI** (needed for HttpPlatformHandler setup)
   - World Wide Web Services → Common HTTP Features (Default Document, Static Content, etc.)
3. **Python 3.10+**: Install from [python.org](https://www.python.org/downloads/). Check **"Add Python to PATH"**.
4. **Node.js 18+**: Install from [nodejs.org](https://nodejs.org/) (for building the frontend).
5. **HttpPlatformHandler**: Download and install from [GitHub - HttpPlatformHandler](https://www.iis.net/downloads/microsoft/httpplatformhandler) (or search "HttpPlatformHandler IIS"). This forwards IIS requests to your Python process.
6. **URL Rewrite**: Install from [IIS URL Rewrite](https://www.iis.net/downloads/microsoft/url-rewrite) (needed for the frontend SPA).

---

## Part 1: Backend (Django) on IIS

### 1.1 Prepare the backend folder

Copy or clone the backend to the server, e.g.:

```text
C:\inetpub\fire_alarm_backend
```

### 1.2 Python virtual environment and dependencies

Open **Command Prompt** or **PowerShell** as Administrator (or a user that will run the app), then:

```cmd
cd C:\inetpub\fire_alarm_backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements\windows-iis.txt
```

**Note**: Use **`requirements\windows-iis.txt`** on Windows (includes Waitress). The Linux `production.txt` uses Gunicorn, which does not run on Windows.

### 1.3 Environment variables

Create a `.env` file in the backend root (same folder as `manage.py`):

```env
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_SECRET_KEY=your-strong-secret-key-min-50-chars
DJANGO_DEBUG=false
ALLOWED_HOSTS=localhost,127.0.0.1,your-server-name,api.yourdomain.com

# If using MySQL (recommended for production):
MYSQL_NAME=fire_alarm
MYSQL_USER=fire_alarm
MYSQL_PASSWORD=your-db-password
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306

# CORS: allow your frontend origin (no trailing slash)
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Optional: HTTPS redirect
SECURE_SSL_REDIRECT=false
```

For **SQLite** (simpler, not recommended for production), omit the `MYSQL_*` variables and ensure migrations are applied (see below).

### 1.4 Database and static files

```cmd
venv\Scripts\activate
python manage.py migrate
python manage.py collectstatic --noinput
```

Create a superuser if needed:

```cmd
python manage.py createsuperuser
```

### 1.5 Run script for HttpPlatformHandler

IIS will start a process and pass the port via environment variable. Create a startup script that runs Waitress.

Create **`run_waitress.py`** in the backend root (same folder as `manage.py`):

```python
# run_waitress.py - Run Django with Waitress for IIS HttpPlatformHandler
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
```

Use the **`web.config`** from the backend `deploy` folder (see below) so that IIS sets `PORT` and runs:

```cmd
venv\Scripts\python.exe run_waitress.py
```

### 1.6 Backend web.config

Place **`web.config`** in the backend root (e.g. `C:\inetpub\fire_alarm_backend\web.config`). A sample is in `deploy/web.config` in the repo; contents should be like:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <system.webServer>
    <handlers>
      <add name="httpPlatformHandler" path="*" verb="*" modules="httpPlatformHandler" resourceType="Unspecified" />
    </handlers>
    <httpPlatform processPath="C:\inetpub\fire_alarm_backend\venv\Scripts\python.exe"
                   arguments="run_waitress.py"
                   startupTimeLimit="20"
                   startupRetryCount="3"
                   stdoutLogEnabled="true"
                   stdoutLogFile="C:\inetpub\fire_alarm_backend\logs\stdout.log">
      <environmentVariables>
        <environmentVariable name="PORT" value="%HTTP_PLATFORM_PORT%" />
        <environmentVariable name="DJANGO_SETTINGS_MODULE" value="config.settings.production" />
      </environmentVariables>
    </httpPlatform>
  </system.webServer>
</configuration>
```

- Adjust **processPath** and **arguments** if your path or script name differ.
- Create the **logs** folder: `C:\inetpub\fire_alarm_backend\logs` (IIS will write stdout there).
- The **PORT** is provided by IIS via `%HTTP_PLATFORM_PORT%`.

### 1.7 Create the IIS site (backend)

1. Open **IIS Manager** → **Sites** → **Add Website**.
2. **Site name**: e.g. `FireAlarmAPI`.
3. **Physical path**: `C:\inetpub\fire_alarm_backend`.
4. **Binding**: e.g. `http`, port **8080** (or a host header like `api.yourdomain.com`).
5. Ensure the **Application Pool**:
   - **.NET CLR version**: *No Managed Code* (Python app).
   - **Identity**: e.g. *ApplicationPoolIdentity* or a dedicated user that has read access to the backend folder and (if used) the database.

Test: open `http://localhost:8080/api/v1/` (or your binding). You should get a 401 or the API response, not a 500.

---

## Part 2: Frontend (Vite/React) on IIS

### 2.1 Build the frontend with API URL

On your dev machine or the server (with Node.js installed):

```cmd
cd C:\path\to\fire_alarm_frontend
```

Create a `.env.production` (or set env when building):

```env
VITE_API_BASE_URL=https://api.yourdomain.com
```

If backend is on the same server and you use a single host with a virtual app (e.g. `/api`), use:

```env
VITE_API_BASE_URL=https://yourdomain.com
```

Then build:

```cmd
npm ci
npm run build
```

This produces the **`dist`** folder.

### 2.2 Copy build output to the server

Copy the entire **`dist`** folder to the server, e.g.:

```text
C:\inetpub\fire_alarm_frontend
```

Ensure **`web.config`** is present in that folder (for SPA rewrite). The frontend repo includes a sample in `public/web.config` that is copied into `dist` when you build; if you copy `dist` manually, copy `public/web.config` into `dist` as well.

### 2.3 Frontend web.config (SPA rewrite)

IIS must serve `index.html` for all routes so React Router works. The **`web.config`** in the frontend **`public`** folder (so it ends up in `dist`) should look like:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <system.webServer>
    <rewrite>
      <rules>
        <rule name="SPA" stopProcessing="true">
          <match url=".*" />
          <conditions logicalGrouping="MatchAll">
            <add input="{REQUEST_FILENAME}" matchType="IsFile" negate="true" />
            <add input="{REQUEST_FILENAME}" matchType="IsDirectory" negate="true" />
          </conditions>
          <action type="Rewrite" url="/" />
        </rule>
      </rules>
    </rewrite>
    <staticContent>
      <mimeMap fileExtension=".json" mimeType="application/json" />
    </staticContent>
  </system.webServer>
</configuration>
```

### 2.4 Create the IIS site (frontend)

1. **Sites** → **Add Website**.
2. **Site name**: e.g. `FireAlarmWeb`.
3. **Physical path**: `C:\inetpub\fire_alarm_frontend` (the folder that contains `index.html` and `assets/` from the build).
4. **Binding**: e.g. port **80** and/or host header `yourdomain.com`.

Ensure the site has read access to the folder. Test: `http://yourdomain.com/` should show the app and API calls should go to `VITE_API_BASE_URL`.

---

## Part 3: Single domain with /api as application (optional)

If you want one domain, e.g. `https://yourdomain.com` for the app and `https://yourdomain.com/api` for the backend:

1. Create the **frontend** site as the main site on port 80/443.
2. **Backend**: Create an **Application** under that site:
   - Right-click the site → **Add Application**.
   - **Alias**: `api`.
   - **Physical path**: `C:\inetpub\fire_alarm_backend`.
   - Use the same `web.config` and run script as above.
3. In Django, ensure the app is mounted at `/api` (e.g. in IIS the application path is `/api`, so requests to `https://yourdomain.com/api/...` go to Django). Your Django `urls.py` may be at root; then the full path would be `https://yourdomain.com/api/api/v1/...` unless you adjust Django’s root URL config. Typically you’d have the backend site or application so that Django’s root is at `/api`, e.g. `https://yourdomain.com/api/v1/...`.
4. Set **CORS** and **ALLOWED_HOSTS** to include `yourdomain.com`.
5. Frontend **VITE_API_BASE_URL**: `https://yourdomain.com` (so the client calls `https://yourdomain.com/api/v1/...`).

---

## Part 4: Checklist and troubleshooting

- **IIS**: HttpPlatformHandler and URL Rewrite installed; Application Pool *No Managed Code* for the Django site.
- **Backend**: `.env` with `DJANGO_SETTINGS_MODULE=config.settings.production`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`; `logs` folder exists; `run_waitress.py` and `web.config` paths correct.
- **Frontend**: Built with correct `VITE_API_BASE_URL`; `dist` contains `index.html` and `web.config`; site points to that folder.
- **Permissions**: App pool identity can read backend and frontend folders and (if used) the database.
- **Firewall**: Ports 80/443 (and 8080 if used) allowed.
- **Errors**: Check Event Viewer (Windows Logs → Application), IIS Failed Request Tracing, and `C:\inetpub\fire_alarm_backend\logs\stdout.log`.

---

## Summary

| Step | Backend | Frontend |
|------|---------|----------|
| Runtime | Python + Waitress | Static files (built with Vite) |
| IIS role | HttpPlatformHandler → `python run_waitress.py` | Static site + URL Rewrite for SPA |
| Config | `web.config` + `.env` | `web.config` in `dist` (from `public/`) |
| Build | `migrate`, `collectstatic` | `npm run build` with `VITE_API_BASE_URL` set |

After following these steps, the backend and frontend should run on Windows IIS. For production, use HTTPS (bind a certificate in IIS) and keep `SECURE_SSL_REDIRECT` and CORS aligned with your domains.
