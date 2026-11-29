"""
Create test users and data for security/pentest.py (local database only):

    python manage.py shell < security/make_pen_env.py
"""
import datetime
import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model

from health.models import HealthRecord

assert settings.DATABASES["default"]["NAME"] != "", "Use a local database."
User = get_user_model()
out = {}
for name in ("pen_alice", "pen_bob", "pen_victim"):
    User.objects.filter(username=name).delete()
    user = User.objects.create_user(name, password="Pen-Test-Strong-2026!")
    out[name.replace("pen_", "")] = {"username": name, "password": "Pen-Test-Strong-2026!"}

alice = User.objects.get(username="pen_alice")
bob = User.objects.get(username="pen_bob")
start = datetime.date(2025, 1, 1)
for i in range(20):
    HealthRecord.objects.create(user=alice, date=start + datetime.timedelta(days=i), food=2100, exercise=35,
                                water=2300, sleep=7.5, weight=72, height=175)
bob_record = HealthRecord.objects.create(user=bob, date=datetime.date(2019, 6, 15), food=1800, exercise=20,
                                         water=1500, sleep=6, weight=90, height=170)
out["alice"]["marker_date"] = "Jan. 1, 2025"
out["bob"]["record_id"] = bob_record.id
out["bob"]["only_date"] = "2019-06"
Path("security/pen_env.json").write_text(json.dumps(out, indent=2))
print("Wrote security/pen_env.json")
