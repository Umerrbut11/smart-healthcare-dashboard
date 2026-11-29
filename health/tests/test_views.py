import datetime

from django.urls import reverse
from django.utils import timezone

from health.models import HealthRecord

from .helpers import PLAIN_STATIC, BaseTest, add_days

ENTRY = {"action": "submit_entry", "date": "2025-02-01", "food": 2000, "exercise": 30, "water": 2000,
         "sleep": 7, "weight": 70, "height": 170}


@PLAIN_STATIC
class PageTests(BaseTest):
    def test_empty_states(self):
        self.login()
        for name in ["dashboard", "analysis", "advice", "database", "input", "reminders"]:
            self.assertEqual(self.client.get(reverse(f"health:{name}")).status_code, 200, name)
        self.assertContains(self.client.get(reverse("health:dashboard")), "No data yet")

    def test_pages_with_data(self):
        add_days(self.alice, days=30)
        self.login()
        for name in ["dashboard", "analysis", "advice", "database", "input", "reminders"]:
            self.assertEqual(self.client.get(reverse(f"health:{name}")).status_code, 200, name)
        dashboard = self.client.get(reverse("health:dashboard"))
        self.assertEqual(len(dashboard.context["cards"]), 4)
        self.assertContains(dashboard, 'id="chart-data"')

    def test_all_five_metrics_are_charted(self):
        """Bug fix: the old dashboard drew only 4 of the 5 metrics (BMI was dropped)."""
        add_days(self.alice, days=14)
        self.login()
        names = [s["name"] for s in self.client.get(reverse("health:chart_data")).json()["series"]]
        self.assertEqual(names, ["Food", "Exercise", "Water", "Sleep", "BMI"])

    def test_database_pagination_and_month_filter(self):
        add_days(self.alice, days=60)
        self.login()
        page = self.client.get(reverse("health:database")).context["page"]
        self.assertEqual(len(page.object_list), 25)
        filtered = self.client.get(reverse("health:database"), {"q": "2025-02"}).context["page"]
        self.assertEqual(filtered.paginator.count, 28)

    def test_error_messages_use_bootstrap_danger_colour(self):
        """Bug fix: error messages had the class alert-error, which Bootstrap does not style."""
        self.login()
        response = self.client.post(reverse("health:input"), dict(ENTRY, sleep=30))
        self.assertContains(response, "alert-danger")


@PLAIN_STATIC
class EntryTests(BaseTest):
    def test_save_entry(self):
        self.login()
        response = self.client.post(reverse("health:input"), ENTRY)
        self.assertRedirects(response, reverse("health:input"))
        record = HealthRecord.objects.get(user=self.alice)
        self.assertEqual(record.bmi, 24.22)

    def test_same_day_updates(self):
        self.login()
        self.client.post(reverse("health:input"), ENTRY)
        self.client.post(reverse("health:input"), dict(ENTRY, food=2500))
        self.assertEqual(HealthRecord.objects.filter(user=self.alice).count(), 1)
        self.assertEqual(HealthRecord.objects.get(user=self.alice).food, 2500)

    def test_two_users_can_log_the_same_day(self):
        """Bug fix: the date used to be unique for the whole database."""
        for user in (self.alice, self.bob):
            self.login(user)
            self.client.post(reverse("health:input"), ENTRY)
        self.assertEqual(HealthRecord.objects.filter(date="2025-02-01").count(), 2)

    def test_out_of_range_values_rejected(self):
        self.login()
        for field, bad in [("sleep", 30), ("food", -5), ("height", 0), ("weight", 1000), ("water", 99999)]:
            response = self.client.post(reverse("health:input"), dict(ENTRY, **{field: bad}))
            self.assertEqual(response.status_code, 200, field)
            self.assertTrue(response.context["entry_form"].errors.get(field), field)
        self.assertEqual(HealthRecord.objects.count(), 0)

    def test_future_date_rejected(self):
        self.login()
        tomorrow = timezone.localdate() + datetime.timedelta(days=1)
        response = self.client.post(reverse("health:input"), dict(ENTRY, date=tomorrow.isoformat()))
        self.assertIn("future", str(response.context["entry_form"].errors))

    def test_form_prefills_last_weight_and_height(self):
        add_days(self.alice, days=1, weight=81.5, height=180)
        self.login()
        form = self.client.get(reverse("health:input")).context["entry_form"]
        self.assertEqual((form.initial["weight"], form.initial["height"]), (81.5, 180))

    def test_reminder_settings_saved(self):
        self.login()
        self.client.post(reverse("health:reminders"), {"reminder_time": "20:30", "enabled": "on"})
        response = self.client.get(reverse("health:reminders"))
        self.assertEqual(response.context["reminder_config"], {"enabled": True, "time": "20:30", "notify": False})
