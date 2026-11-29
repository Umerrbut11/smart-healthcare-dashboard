from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from health.models import HealthRecord


class Command(BaseCommand):
    help = "Delete one user's health records (or everyone's with --all)."

    def add_arguments(self, parser):
        parser.add_argument("--user", help="Username whose records will be deleted.")
        parser.add_argument("--all", action="store_true", help="Delete every user's records.")

    def handle(self, *args, **options):
        if options["all"]:
            records = HealthRecord.objects.all()
        elif options["user"]:
            if not get_user_model().objects.filter(username=options["user"]).exists():
                raise CommandError(f"No user called {options['user']!r}.")
            records = HealthRecord.objects.filter(user__username=options["user"])
        else:
            raise CommandError("Give --user <name> or --all.")
        count, _ = records.delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted {count} health record(s)."))
