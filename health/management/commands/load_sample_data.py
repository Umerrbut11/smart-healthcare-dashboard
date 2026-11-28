from pathlib import Path

import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand

from health.models import HealthRecord
from health.services.utils import calculate_bmi


class Command(BaseCommand):
    help = "Load sample health data from the bundled CSV file."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            default=str(settings.BASE_DIR / "health_dashboard_800rows.csv"),
            help="Path to CSV file to import.",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["file"])
        if not csv_path.exists():
            self.stderr.write(self.style.ERROR(f"File not found: {csv_path}"))
            return

        df = pd.read_csv(csv_path)
        created = 0
        for _, row in df.iterrows():
            date_value = pd.to_datetime(row["Date"]).date()
            _, was_created = HealthRecord.objects.update_or_create(
                date=date_value,
                defaults={
                    "food": float(row["Food"]),
                    "exercise": float(row["Exercise"]),
                    "water": float(row["Water"]),
                    "sleep": float(row["Sleep"]),
                    "weight": float(row["Weight"]),
                    "height": float(row["Height"]),
                    "bmi": calculate_bmi(float(row["Weight"]), float(row["Height"])),
                },
            )
            if was_created:
                created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Loaded data from {csv_path.name}. New records created: {created}."
            )
        )
