# Machine Data API – Runtime Bugs & Error Risks (IoT Flow)

This document lists potential runtime bugs and errors when machine data is sent from IoT devices to `POST /api/v1/machine-data/`.

---

## Flow Summary

1. IoT device sends `POST /api/v1/machine-data/` with JSON body (`device_id`, `zone_1`–`zone_8`).
2. View checks auth (JWT), validates `device_id`, calls `insert_machine_data(data)`.
3. Service: get_or_create Device by `device_id`, then get-or-create/update single MachineData row.

---

## Fixed in This Pass


| Issue                          | Risk                                                                      | Fix                                                   |
| ------------------------------ | ------------------------------------------------------------------------- | ----------------------------------------------------- |
| **Device detail URL**          | `devices/<int:pk>/` but `Device.id` is UUID → 404 or wrong device         | URL changed to `devices/<uuid:pk>/`.                  |
| **Empty/whitespace device_id** | `device_id: ""` or `" "` passed through → DB/validation errors            | View and service reject empty/whitespace; return 400. |
| **device_id too long**         | `device_id` > 100 chars → `IntegrityError` or truncation                  | View returns 400; service returns False if len > 100. |
| **Non-string device_id**       | IoT sends `device_id: 12345` → `.strip()` AttributeError                  | View coerces to string with `str(device_id)`.         |
| **Zone as string/null**        | `zone_1: "5"` or `null` → ValidationError on save                         | Service uses `_coerce_zone()` to int; None → 0.       |
| **MultipleObjectsReturned**    | Race creates two MachineData rows for same device → `.get(device)` raises | Service catches, updates latest row.                  |


---

## Remaining Risks & Mitigations

### 1. Authentication (401)

- **Risk:** Machine data POST requires `IsAuthenticated`. IoT must send a valid JWT in `Authorization: Bearer <token>`.
- **Error:** Missing or invalid token → **401 Unauthorized**.
- **Mitigation:** Use a dedicated API key or device credential (e.g. API key in header) and a custom permission class for machine-data POST; or issue long-lived tokens per device and document how devices obtain/refresh them.

### 2. Request body not JSON (415 / 400)

- **Risk:** Default parser is `JSONParser` only. If IoT sends `Content-Type: application/x-www-form-urlencoded` or body is invalid JSON, `request.data` may be empty or parsing fails.
- **Error:** **415 Unsupported Media Type** or empty `data` → "device_id is required" 400.
- **Mitigation:** Document that clients must send `Content-Type: application/json` and valid JSON; optionally add `FormParser` and normalize `device_id` from form if needed.

### 3. Race – two rows per device (one-time violation of “one row per device”)

- **Risk:** Two concurrent POSTs for same new device: both see no MachineData, both create → two rows. Later `.get(device)` can raise `MultipleObjectsReturned` (now handled by updating latest).
- **Mitigation:** Add a DB unique constraint on `MachineData.device` (one row per device) and use get-or-create/update in a transaction with `select_for_update()` or handle `IntegrityError` and retry; optionally a periodic cleanup to merge duplicates.

### 4. Database errors (500)

- **Risk:** DB down, timeout, disk full, or unique constraint violation (e.g. after adding unique on device) → exception in service.
- **Error:** **500 Internal Server Error**; message "Failed to store machine data."
- **Mitigation:** Service already catches exception and returns False; view returns 500. Add retries, health checks, and monitoring; consider returning 503 if DB is known unavailable.

### 5. Throttling (429)

- **Risk:** In production, throttling may be enabled. Many devices sharing one user token could hit rate limit.
- **Error:** **429 Too Many Requests**.
- **Mitigation:** Use separate credentials per device or a dedicated “device” auth that has higher throttle limits or is excluded from throttling for machine-data POST.

### 6. GET by device_id – no data (200 with defaults)

- **Behavior:** GET `/api/v1/machine-data/<device_id>/` when no row exists returns **200 OK** with the same response shape: `data.device_id`, `data.zone_1`–`zone_8` (all `"0"`), `data.timestamp` (null). Frontend can treat missing data as zeros without special-casing 404.

### 7. Device created automatically on POST

- **Risk:** Any unknown `device_id` in POST creates a new `Device` via `get_or_create`. No pre-registration required.
- **Implication:** Admin may see many auto-created devices; consider requiring devices to be pre-registered (e.g. only update MachineData if Device exists) if that matches product requirements.

---

## Quick checklist for IoT clients

- Send `Content-Type: application/json`.
- Include `Authorization: Bearer <access_token>` (or future API key).
- Body: `{ "device_id": "<string, 1–100 chars>", "zone_1": 0, ... }` (zones can be numbers or numeric strings).
- Handle 400 (validation), 401 (auth), 429 (throttle), 500 (server error).

