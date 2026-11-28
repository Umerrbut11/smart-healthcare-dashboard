from django.core.management.base import BaseCommand

from health.models import HealthRecord


class Command(BaseCommand):
    help = "Delete all health records from the database."

    def handle(self, *args, **options):
        count, _ = HealthRecord.objects.all().delete()
        self.stdout.write(
            self.style.SUCCESS(f"Deleted {count} health record(s).")
        )
