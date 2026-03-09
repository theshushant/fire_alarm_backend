"""
Long-running: insert dummy machine data every few seconds to simulate real-time data.
Usage: python manage.py run_dummy_realtime [--device DEMO-001] [--interval 5]
Run in a separate terminal while using the app; stop with Ctrl+C.
"""
import random
import time
from django.core.management.base import BaseCommand
from api.models import Device
from api.services.machine_data_service import insert_machine_data


class Command(BaseCommand):
    help = "Continuously insert dummy machine data for a demo device (real-time simulation)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--device",
            type=str,
            default="DEMO-001",
            help="Device ID to send data for (default: DEMO-001).",
        )
        parser.add_argument(
            "--interval",
            type=float,
            default=5.0,
            help="Seconds between inserts (default: 5).",
        )

    def handle(self, *args, **options):
        device_id = options["device"]
        interval = max(1.0, float(options["interval"]))

        device, created = Device.objects.get_or_create(device_id=device_id, defaults={})
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created device: {device_id}"))

        self.stdout.write(
            self.style.SUCCESS(
                f"Inserting dummy machine data for {device_id} every {interval}s. Stop with Ctrl+C."
            )
        )
        count = 0
        try:
            while True:
                count += 1
                data = {
                    "device_id": device_id,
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
                    self.stdout.write(f"  [{count}] inserted at {time.strftime('%H:%M:%S')}")
                else:
                    self.stderr.write(self.style.ERROR(f"  [{count}] insert failed"))
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write(self.style.SUCCESS(f"\nStopped. Inserted {count} rows total."))
