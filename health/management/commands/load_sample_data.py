from pathlib import Path

import pandas as pd
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from health.models import HealthRecord
from health.services.importer import ImportProblem, clean_rows


class Command(BaseCommand):
    help = "Load the bundled 800-day sample file into one user's records."

    def add_arguments(self, parser):
        parser.add_argument("--user", required=True, help="Username that will own the sample data.")
        parser.add_argument("--file", default=str(settings.BASE_DIR / "health_dashboard_800rows.csv"),
                            help="Path to a CSV file.")

    def handle(self, *args, **options):
        try:
            user = get_user_model().objects.get(username=options["user"])
        except get_user_model().DoesNotExist as exc:
            raise CommandError(f"No user called {options['user']!r}. Sign up in the app first.") from exc
        path = Path(options["file"])
        if not path.exists():
            raise CommandError(f"File not found: {path}")
        try:
            rows = clean_rows(pd.read_csv(path))
        except ImportProblem as problem:
            raise CommandError(str(problem)) from problem
        created = 0
        for row in rows:
            date = row.pop("date")
            _, was_created = HealthRecord.objects.update_or_create(user=user, date=date, defaults=row)
            created += was_created
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(rows)} rows for {user.username} ({created} new)."))
