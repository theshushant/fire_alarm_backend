"""
Create 50 demo devices (DEMO-001 through DEMO-050) and optionally seed initial machine data.
Usage: python manage.py seed_50_devices [--rows 5]
"""
import random
from django.core.management.base import BaseCommand
from api.models import Device
from api.services.machine_data_service import insert_machine_data


def device_id(i: int) -> str:
    return f"DEMO-{i:03d}"


class Command(BaseCommand):
    help = "Create 50 demo devices (DEMO-001 .. DEMO-050) and optional initial machine data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--rows",
            type=int,
            default=0,
            help="Initial machine data rows per device (default: 0, no initial data).",
        )

    def handle(self, *args, **options):
        n_devices = 50
        rows_per_device = max(0, options["rows"])
        created_count = 0
        for i in range(1, n_devices + 1):
            did = device_id(i)
            _, created = Device.objects.get_or_create(device_id=did, defaults={})
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"  Created device: {did}"))
        self.stdout.write(self.style.SUCCESS(f"Devices: {created_count} new, {n_devices - created_count} already existed."))

        if rows_per_device == 0:
            self.stdout.write(self.style.SUCCESS("Done. Run run_dummy_realtime_all to add real-time entries."))
            return

        self.stdout.write(f"Seeding {rows_per_device} machine data rows per device...")
        for i in range(1, n_devices + 1):
            did = device_id(i)
            for r in range(rows_per_device):
                data = {
                    "device_id": did,
                    "zone_1": random.choice([0, 0, 0, 1]),
                    "zone_2": random.choice([0, 0, 0, 1]),
                    "zone_3": random.choice([0, 0, 0, 1]),
                    "zone_4": random.choice([0, 0, 0, 1]),
                    "zone_5": random.choice([0, 0, 0, 1]),
                    "zone_6": random.choice([0, 0, 0, 1]),
                    "zone_7": random.choice([0, 0, 0, 1]),
                    "zone_8": random.choice([0, 0, 0, 1]),
                }
                insert_machine_data(data)
            self.stdout.write(f"  {did}: {rows_per_device} rows")
        self.stdout.write(self.style.SUCCESS("Done."))
