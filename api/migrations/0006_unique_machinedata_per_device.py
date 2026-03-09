# Dedupe MachineData per device (keep latest by timestamp), then add unique constraint
# to prevent race duplicates when IoT posts concurrently.

from django.db import migrations, models
from django.db.models import Max


def dedupe_machinedata_per_device(apps, schema_editor):
    """Keep one MachineData per device (latest by timestamp); delete the rest."""
    MachineData = apps.get_model("api", "MachineData")
    # For each device, keep one row (latest by timestamp), delete the rest
    latest = MachineData.objects.values("device").annotate(max_ts=Max("timestamp"))
    for row in latest:
        device_id = row["device"]
        max_ts = row["max_ts"]
        # Keep one row (e.g. one with this timestamp); delete others for this device
        to_keep = MachineData.objects.filter(device_id=device_id, timestamp=max_ts).first()
        if to_keep is None:
            continue
        MachineData.objects.filter(device_id=device_id).exclude(pk=to_keep.pk).delete()


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0005_uuid_primary_keys"),
    ]

    operations = [
        migrations.RunPython(dedupe_machinedata_per_device, noop),
        migrations.AddConstraint(
            model_name="machinedata",
            constraint=models.UniqueConstraint(
                fields=("device",),
                name="unique_machinedata_per_device",
            ),
        ),
    ]
