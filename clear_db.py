"""Clear all health records using the Django ORM."""

import os
import sys

import django

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "smarthealthcare.settings")
django.setup()

from health.models import HealthRecord  # noqa: E402

if __name__ == "__main__":
    count, _ = HealthRecord.objects.all().delete()
    print(f"Deleted {count} health record(s).")
