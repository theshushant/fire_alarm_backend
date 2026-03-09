"""
Machine data persistence via Django ORM.
Uses whatever database Django is configured with (SQLite, MySQL, etc.).
To use MySQL: set DJANGO_DB_ENGINE=mysql and MYSQL_* in env; run migrations.
One row per device enforced by unique constraint; insert path is race-safe.
Sentry: capture_exception in catch blocks; logger for breadcrumbs and events.
"""
import logging
from datetime import datetime
from datetime import timedelta
from typing import List, Optional

# import sentry_sdk
from django.db import IntegrityError, transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


def _coerce_zone(value) -> int:
    """Coerce zone value to int for IoT payloads that may send strings or null."""
    if value is None:
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def insert_machine_data(data: dict) -> bool:
    """
    Insert or update machine data for a device (keeps one logical row per device).
    Uses device_id from payload: looks up or creates Device, then links MachineData to it.
    API contract unchanged (still accepts device_id string).
    Returns True on success.
    """
    from api.models import Device, MachineData

    raw = data.get("device_id")
    device_id_str = (str(raw).strip() if raw is not None else "") or ""
    if not device_id_str:
        logger.warning("insert_machine_data: empty device_id")
        return False
    if len(device_id_str) > 100:
        logger.warning("insert_machine_data: device_id too long (max 100)")
        return False
    zone_data = {
        "zone_1": _coerce_zone(data.get("zone_1")),
        "zone_2": _coerce_zone(data.get("zone_2")),
        "zone_3": _coerce_zone(data.get("zone_3")),
        "zone_4": _coerce_zone(data.get("zone_4")),
        "zone_5": _coerce_zone(data.get("zone_5")),
        "zone_6": _coerce_zone(data.get("zone_6")),
        "zone_7": _coerce_zone(data.get("zone_7")),
        "zone_8": _coerce_zone(data.get("zone_8")),
        "timestamp": timezone.now(),
    }
    try:
        with transaction.atomic():
            device, _ = Device.objects.get_or_create(device_id=device_id_str, defaults={})
            row, created = MachineData.objects.get_or_create(
                device=device,
                defaults=zone_data,
            )
            if not created:
                for key, value in zone_data.items():
                    setattr(row, key, value)
                row.save()
        return True
    except IntegrityError:
        # Race: the other request created the row between our get and create; fetch and update
        with transaction.atomic():
            device = Device.objects.get(device_id=device_id_str)
            row = MachineData.objects.get(device=device)
            for key, value in zone_data.items():
                setattr(row, key, value)
            row.save()
        return True
    except Exception as e:
        logger.exception("Machine data insert failed: %s", e)
        # sentry_sdk.capture_exception(e)
        return False


def get_latest_machine_data_bulk() -> List[dict]:
    """
    Fetch machine data for all devices (one row per device).
    Returns list of dicts with zone_1..zone_8, device_id, timestamp.
    Devices with no data are not included; frontend can treat missing as all zeros.
    """
    from api.models import MachineData

    try:
        rows = MachineData.objects.select_related("device").order_by("device__device_id")
        return [
            {
                "device_id": row.device.device_id,
                "zone_1": str(row.zone_1),
                "zone_2": str(row.zone_2),
                "zone_3": str(row.zone_3),
                "zone_4": str(row.zone_4),
                "zone_5": str(row.zone_5),
                "zone_6": str(row.zone_6),
                "zone_7": str(row.zone_7),
                "zone_8": str(row.zone_8),
                "timestamp": row.timestamp.isoformat() if row.timestamp else None,
            }
            for row in rows
        ]
    except Exception as e:
        logger.exception("Machine data bulk get failed: %s", e)
        # sentry_sdk.capture_exception(e)
        return []


def get_devices_with_stale_or_missing_machine_data(bulk_data: List[dict]) -> List[str]:
    """
    Returns device_ids that either have no machine data or have data not updated today (server date).
    Used to raise Sentry alerts when not all devices are updated for the same day.
    """
    from api.models import Device

    today = timezone.now().date()
    data_by_device = {row["device_id"]: row for row in bulk_data}

    stale_or_missing = []
    for device in Device.objects.values_list("device_id", flat=True):
        row = data_by_device.get(device)
        if row is None:
            stale_or_missing.append(device)
            continue
        ts = row.get("timestamp")
        if not ts:
            stale_or_missing.append(device)
            continue
        try:
            if isinstance(ts, str):
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            else:
                dt = ts
            if timezone.is_naive(dt):
                dt = timezone.make_aware(dt, timezone.utc)
            row_date = dt.date()
            if row_date != today:
                stale_or_missing.append(device)
        except (TypeError, ValueError):
            stale_or_missing.append(device)
    return stale_or_missing


def get_latest_machine_data(device_id: str) -> Optional[dict]:
    """
    Fetch machine data row for device_id (one row per device).
    Returns dict with zone_1..zone_8, device_id, timestamp, or None.
    """
    from api.models import MachineData

    try:
        obj = MachineData.objects.get(device__device_id=device_id)
        return {
            "device_id": obj.device.device_id,
            "zone_1": str(obj.zone_1),
            "zone_2": str(obj.zone_2),
            "zone_3": str(obj.zone_3),
            "zone_4": str(obj.zone_4),
            "zone_5": str(obj.zone_5),
            "zone_6": str(obj.zone_6),
            "zone_7": str(obj.zone_7),
            "zone_8": str(obj.zone_8),
            "timestamp": obj.timestamp.isoformat() if obj.timestamp else None,
        }
    except MachineData.DoesNotExist:
        return None
    except Exception as e:
        logger.exception("Machine data get failed: %s", e)
        # sentry_sdk.capture_exception(e)
        return None


def cleanup_old_machine_data(retention_days: int = 30) -> int:
    """
    Delete machine data rows older than retention_days using Django ORM.
    Returns number of rows deleted.
    """
    from api.models import MachineData

    cutoff = timezone.now() - timedelta(days=retention_days)
    try:
        deleted, _ = MachineData.objects.filter(timestamp__lt=cutoff).delete()
        return deleted
    except Exception as e:
        logger.exception("Machine data cleanup failed: %s", e)
        # sentry_sdk.capture_exception(e)
        return 0
