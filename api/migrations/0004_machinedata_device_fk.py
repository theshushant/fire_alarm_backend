# MachineData: link to Device via FK; backfill from device_id, then remove device_id.
# Use RunSQL to drop the CharField device_id column so Django doesn't drop device_ref_id
# (RemoveField("device_id") was generating DROP device_ref_id on MySQL).

from django.db import migrations, models
import django.db.models.deletion


def backfill_machinedata_device(apps, schema_editor):
    MachineData = apps.get_model("api", "MachineData")
    Device = apps.get_model("api", "Device")
    for row in MachineData.objects.all():
        device, _ = Device.objects.get_or_create(device_id=row.device_id, defaults={})
        row.device = device
        row.save(update_fields=["device"])


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0003_alter_user_password_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="machinedata",
            name="device",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="machine_data",
                to="api.device",
                db_index=True,
                db_column="device_ref_id",  # avoid duplicate column name with existing device_id
            ),
        ),
        migrations.RunPython(backfill_machinedata_device, noop),
        migrations.RemoveIndex(
            model_name="machinedata",
            name="api_machine_device__c0f16f_idx",
        ),
        # Drop the CharField device_id column explicitly; RemoveField(device_id) wrongly
        # generates DROP device_ref_id on MySQL (drops the FK column instead).
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    "ALTER TABLE api_machinedata DROP COLUMN device_id",
                    reverse_sql=migrations.RunSQL.noop,
                ),
            ],
            state_operations=[
                migrations.RemoveField(model_name="machinedata", name="device_id"),
            ],
        ),
        migrations.AlterField(
            model_name="machinedata",
            name="device",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="machine_data",
                to="api.device",
                db_index=True,
                db_column="device_ref_id",
            ),
        ),
        migrations.AddIndex(
            model_name="machinedata",
            index=models.Index(fields=["device", "-timestamp"], name="api_machine_device__timestamp_idx"),
        ),
    ]
