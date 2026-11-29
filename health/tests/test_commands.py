from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError

from health.models import HealthRecord

from .helpers import BaseTest, add_days


class CommandTests(BaseTest):
    def test_load_sample_data_for_a_user(self):
        call_command("load_sample_data", "--user", "alice", stdout=StringIO())
        self.assertEqual(HealthRecord.objects.filter(user=self.alice).count(), 800)
        self.assertEqual(HealthRecord.objects.filter(user=self.bob).count(), 0)

    def test_unknown_user(self):
        with self.assertRaises(CommandError):
            call_command("load_sample_data", "--user", "nobody", stdout=StringIO())

    def test_clear_one_user(self):
        add_days(self.alice, days=3)
        add_days(self.bob, days=2)
        call_command("clear_health_data", "--user", "alice", stdout=StringIO())
        self.assertEqual(HealthRecord.objects.count(), 2)

    def test_clear_needs_a_target(self):
        with self.assertRaises(CommandError):
            call_command("clear_health_data", stdout=StringIO())
