# Low-Level Design (LLD) — Fire Alarm Backend

## 1. Module Structure

```
config/
├── urls.py              # Root: admin/, api/v1/ → api.urls
├── settings/
│   ├── base.py          # Common settings, DRF, JWT, logging
│   ├── development.py  # Debug, SQLite/MySQL from env
│   └── production.py   # Security, allowed hosts, CORS
├── wsgi.py
└── asgi.py

api/
├── models.py            # Company, User (custom), Device, MachineData
├── serializers.py       # User, Device, Company, MachineData, SignUp, Login
├── views.py             # All API views (health, auth, users, devices, machine data, dashboard)
├── urls.py              # api/v1/* route list
├── permissions.py       # IsAdminUser, IsAuthenticatedReadOnly
├── admin.py             # Django admin registration
├── services/
│   └── machine_data_service.py  # insert, get latest, get bulk, cleanup
└── management/commands/
    ├── seed_dummy_data.py
    ├── seed_50_devices.py
    ├── run_dummy_realtime.py
    ├── run_dummy_realtime_all.py
    └── cleanup_machine_data.py
```

## 2. Models (api/models.py)

### 2.1 Company

- **id:** UUID, PK, default uuid.uuid4, editable=False  
- **name:** CharField(max_length=255)  
- **created_at:** DateTimeField(auto_now_add=True)  
- **Meta:** ordering ["name"]

### 2.2 User (AbstractBaseUser)

- **id:** UUID, PK  
- **user_id:** CharField(max_length=32, unique=True)  
- **name:** CharField(max_length=255)  
- **email:** EmailField(unique=True) — USERNAME_FIELD  
- **password:** CharField(max_length=128) — hashed via set_password  
- **role:** CharField(max_length=32, default="member") — admin | member  
- **company:** ForeignKey(Company, null=True, blank=True, on_delete=SET_NULL, related_name="users")  
- **is_admin:** BooleanField(default=False)  
- **is_active:** BooleanField(default=True)  
- **date_joined:** DateTimeField(auto_now_add=True)  
- **Manager:** UserManager; create_user(user_id, email, name, password, role, company); create_superuser sets is_admin=True  
- **has_perm / has_module_perms:** Return is_admin  
- **is_staff:** Property → is_admin  

### 2.3 Device

- **id:** UUID, PK  
- **device_id:** CharField(max_length=100, unique=True)  
- **company:** ForeignKey(Company, null=True, blank=True, on_delete=SET_NULL, related_name="devices")  
- **created_at:** DateTimeField(auto_now_add=True)  
- **Meta:** ordering ["device_id"]

### 2.4 MachineData

- **id:** UUID, PK  
- **device:** ForeignKey(Device, on_delete=CASCADE, related_name="machine_data", db_index=True, db_column="device_ref_id")  
- **zone_1 .. zone_8:** IntegerField(default=0)  
- **timestamp:** DateTimeField(auto_now_add=True)  
- **Meta:** ordering ["-timestamp"]; UniqueConstraint(fields=["device"], name="unique_machinedata_per_device"); Index(fields=["device", "-timestamp"])  
- **device_id:** Property → device.device_id (for API compatibility)

## 3. Serializers (api/serializers.py)

### 3.1 CompanySerializer

- ModelSerializer; fields id, name, created_at; read_only id, created_at.

### 3.2 UserSerializer

- ModelSerializer; fields user_id, name, email, password, role, company; company as nested CompanySerializer read_only; password write_only, required=False in extra_kwargs.
- **create:** Pop password and company; User.objects.create_user(..., password=password, company=company).
- **update:** Optional password update via set_password; save.

### 3.3 DeviceSerializer

- ModelSerializer; fields id, device_id, company, created_at; company read_only; read_only id, created_at.

### 3.4 MachineDataSerializer

- ModelSerializer; fields id, device_id, zone_1..zone_8, timestamp; read_only id, timestamp.

### 3.5 SignUpSerializer

- Serializer; fields user_id, name, email, password (write_only, min_length=5), role (default "member").
- **validate_user_id / validate_email:** Uniqueness checks; ValidationError if exists.
- **create:** User.objects.create_user(...).

### 3.6 LoginSerializer

- Serializer; fields email, password (write_only).
- **validate:** Look up User by email; check is_active; check_password; set data["user"]; else ValidationError.

## 4. Permissions (api/permissions.py)

### 4.1 IsAdminUser

- **has_permission(request, view):** request.user authenticated and request.user.role == "admin".

### 4.2 IsAuthenticatedReadOnly

- **has_permission:** If not authenticated → False; if GET/HEAD/OPTIONS → True; else admin only.

## 5. Views (api/views.py) — Detail

### 5.1 HealthView

- **Permission:** AllowAny. **GET:** Return {"status": "ok"}, 200.

### 5.2 LoginView

- **Permission:** AllowAny. **POST:** LoginSerializer; on success _tokens_for_user(user); return token, refresh, role, 200.

### 5.3 SignUpView

- **Permission:** AllowAny. **POST:** SignUpSerializer.save(); return message, user_id, 201. **GET (optional user_id):** If user_id: get User by user_id, return UserSerializer.data else 404; else list all users (authenticated). **DELETE user_id:** Admin only; delete user by user_id; 204 or 404.

### 5.4 UserListView

- **Permission:** IsAuthenticated. **GET:** All users, UserSerializer(many=True). **POST:** Admin only; UserSerializer; save with company=request.user.company; 201.

### 5.5 DeviceListView

- **Permission:** IsAuthenticated; POST additionally requires IsAdminUser (get_permissions). **GET:** All devices, DeviceSerializer(many=True). **POST:** Admin; validate device_id unique; save with company; 201 or 400.

### 5.6 DeviceDetailView

- **Permission:** IsAuthenticated. **GET pk:** Device by pk; 200 or 404. **PUT pk:** Admin; DeviceSerializer(partial=True); 200 or 404. **DELETE pk:** Admin; device.delete() (CASCADE machine_data); 204 or 404.

### 5.7 MachineDataView

- **Permission:** IsAuthenticated. **POST:** device_id required (non-empty, max 100 chars); insert_machine_data(request.data); 201 or 400/500. **GET device_id:** get_latest_machine_data(device_id); if None return default zones "1", timestamp null with message; else return data; Cache-Control no-store.

### 5.8 MachineDataLatestBulkView

- **Permission:** IsAuthenticated. **GET:** get_latest_machine_data_bulk(); return { message, data }; Cache-Control no-store.

### 5.9 DashboardView

- **Permission:** IsAuthenticated. **GET:** role from user; admin → "Welcome Admin! Full access."; else "Welcome to the Dashboard. View-only access."

## 6. URL Configuration

### 6.1 config/urls.py

- path("admin/", admin.site.urls)  
- path("api/v1/", include("api.urls"))

### 6.2 api/urls.py

- health/ → HealthView  
- login/ → LoginView  
- token/refresh/ → TokenRefreshView (simplejwt)  
- signup/ → SignUpView  
- signup/<str:user_id>/ → SignUpView  
- users/ → UserListView  
- devices/ → DeviceListView  
- devices/<uuid:pk>/ → DeviceDetailView  
- machine-data/ → MachineDataView  
- machine-data/latest/ → MachineDataLatestBulkView  
- machine-data/<str:device_id>/ → MachineDataView  
- dashboard/ → DashboardView  

## 7. Machine Data Service (api/services/machine_data_service.py)

### 7.1 _coerce_zone(value)

- Return int; None or invalid → 0.

### 7.2 insert_machine_data(data: dict) -> bool

- device_id from data (strip, max 100); zone_1..zone_8 from data via _coerce_zone; timestamp now.
- get_or_create Device by device_id; get_or_create MachineData by device with defaults=zone_data; if not created, update row and save.
- On IntegrityError (race), get device and row, update and save.
- Return True on success, False on exception; log errors.

### 7.3 get_latest_machine_data_bulk() -> List[dict]

- MachineData.objects.select_related("device").order_by("device__device_id"). Return list of dicts: device_id (from device.device_id), zone_1..zone_8 (str), timestamp (isoformat or None). On exception return [].

### 7.4 get_latest_machine_data(device_id: str) -> Optional[dict]

- MachineData.objects.get(device__device_id=device_id); return dict same shape; DoesNotExist or exception → None.

### 7.5 cleanup_old_machine_data(retention_days: int = 30) -> int

- Delete MachineData where timestamp < now - retention_days; return deleted count.

## 8. Settings (config/settings/base.py) — Highlights

- AUTH_USER_MODEL = "api.User"
- REST_FRAMEWORK: JWTAuthentication; IsAuthenticated default permission; JSONParser; throttle anon/user.
- SIMPLE_JWT: ACCESS_TOKEN_LIFETIME (e.g. 24h), REFRESH_TOKEN_LIFETIME (e.g. 7d).
- LOGGING: console handler, root and api loggers.

Development/production override DEBUG, ALLOWED_HOSTS, DATABASES (MySQL if env set), CORS, SECRET_KEY.

## 9. Management Commands

- **seed_dummy_data:** Create demo device and N machine data rows.  
- **seed_50_devices:** Create DEMO-001..DEMO-050 devices; optional rows per device.  
- **run_dummy_realtime:** Periodic insert for one device (interval configurable).  
- **run_dummy_realtime_all:** Periodic insert one row per device.  
- **cleanup_machine_data:** Call service cleanup_old_machine_data (retention_days).
