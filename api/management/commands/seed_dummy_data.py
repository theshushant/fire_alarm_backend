"""
One-off seed: create demo device and initial machine data rows for testing.
Usage: python manage.py seed_dummy_data
"""
import random
from django.core.management.base import BaseCommand
from api.models import Device
from api.services.machine_data_service import insert_machine_data


DEMO_DEVICE_ID = "DEMO-001"


class Command(BaseCommand):
    help = "Create demo device DEMO-001 and seed initial machine data rows."

    def add_arguments(self, parser):
        parser.add_argument(
            "--rows",
            type=int,
            default=20,
            help="Number of machine data rows to create (default: 20).",
        )

    def handle(self, *args, **options):
        n = options["rows"]
        device, created = Device.objects.get_or_create(
            device_id=DEMO_DEVICE_ID,
            defaults={},
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created device: {DEMO_DEVICE_ID}"))
        else:
            self.stdout.write(f"Device {DEMO_DEVICE_ID} already exists.")

        for i in range(n):
            data = {
                "device_id": DEMO_DEVICE_ID,
                "zone_1": random.choice([0, 0, 0, 1]),
                "zone_2": random.choice([0, 0, 0, 1]),
                "zone_3": random.choice([0, 0, 0, 1]),
                "zone_4": random.choice([0, 0, 0, 1]),
                "zone_5": random.choice([0, 0, 0, 1]),
                "zone_6": random.choice([0, 0, 0, 1]),
                "zone_7": random.choice([0, 0, 0, 1]),
                "zone_8": random.choice([0, 0, 0, 1]),
            }
            if insert_machine_data(data):
                self.stdout.write(f"  Inserted row {i + 1}/{n}")
            else:
                self.stderr.write(self.style.ERROR(f"  Failed to insert row {i + 1}"))

        self.stdout.write(self.style.SUCCESS(f"Seeded {n} machine data rows for {DEMO_DEVICE_ID}. Done."))
