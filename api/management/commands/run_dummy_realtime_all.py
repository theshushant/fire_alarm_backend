"""
Insert real-time machine data for all demo devices (DEMO-001 .. DEMO-050) every N seconds.
Creates the 50 devices if they don't exist, then each interval inserts one row per device.
Usage: python manage.py run_dummy_realtime_all [--interval 5]
Run in a separate terminal; stop with Ctrl+C.
"""
import random
import time
from django.core.management.base import BaseCommand
from api.models import Device
from api.services.machine_data_service import insert_machine_data


def device_id(i: int) -> str:
    return f"DEMO-{i:03d}"


def ensure_50_devices():
    for i in range(1, 51):
        Device.objects.get_or_create(device_id=device_id(i), defaults={})


def make_row(did: str) -> dict:
    return {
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


class Command(BaseCommand):
    help = "Insert machine data for all 50 demo devices every N seconds (real-time simulation)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--interval",
            type=float,
            default=5.0,
            help="Seconds between each full cycle (one row per device per cycle) (default: 5).",
        )

    def handle(self, *args, **options):
        interval = max(1.0, float(options["interval"]))
        ensure_50_devices()
        device_ids = [device_id(i) for i in range(1, 51)]

        self.stdout.write(
            self.style.SUCCESS(
                f"Inserting machine data for all 50 devices every {interval}s. Stop with Ctrl+C."
            )
        )
        cycle = 0
        try:
            while True:
                cycle += 1
                ok = 0
                for did in device_ids:
                    if insert_machine_data(make_row(did)):
                        ok += 1
                self.stdout.write(
                    f"  [cycle {cycle}] {time.strftime('%H:%M:%S')} — inserted {ok}/50 rows"
                )
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.SUCCESS(f"\nStopped. Completed {cycle} cycles (50 rows per cycle).")
            )
