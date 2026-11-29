import datetime

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from health.models import HealthRecord

PASSWORD = "Strong-Test-Pass-2026"
PLAIN_STATIC = override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})


def make_user(name="alice"):
    return get_user_model().objects.create_user(name, password=PASSWORD)


def add_days(user, days=20, start=datetime.date(2025, 1, 1), **overrides):
    values = {"food": 2100, "exercise": 35, "water": 2300, "sleep": 7.5, "weight": 72, "height": 175}
    values.update(overrides)
    return [HealthRecord.objects.create(user=user, date=start + datetime.timedelta(days=i), **values) for i in range(days)]


class BaseTest(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = make_user("alice")
        self.bob = make_user("bob")

    def login(self, user=None):
        self.client.force_login(user or self.alice)
