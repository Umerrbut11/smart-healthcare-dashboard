import datetime

import pandas as pd
from django.test import TestCase
from django.urls import reverse

from health.models import HealthRecord
from health.services.analysis import analyze_trend
from health.services.ml import _compute_risk_label
from health.services.utils import calculate_bmi


class BmiTests(TestCase):
    def test_bmi_formula(self):
        self.assertEqual(calculate_bmi(70, 175), 22.86)

    def test_bmi_is_saved_automatically(self):
        record = HealthRecord.objects.create(
            date=datetime.date(2026, 1, 1), food=2000, exercise=30, water=2500, sleep=7, weight=80, height=180
        )
        self.assertEqual(record.bmi, 24.69)


class AnalysisTests(TestCase):
    def test_trend_needs_three_points(self):
        self.assertEqual(analyze_trend(pd.Series([1, 2])), "Insufficient data")

    def test_trend_directions(self):
        self.assertEqual(analyze_trend(pd.Series([100, 100, 120])), "Worsening")
        self.assertEqual(analyze_trend(pd.Series([100, 100, 80])), "Improving")
        self.assertEqual(analyze_trend(pd.Series([100, 100, 100])), "Stable")

    def test_risk_labels(self):
        healthy = {"Food": 2000, "Exercise": 60, "Water": 2500, "Sleep": 7.5, "BMI": 22}
        risky = {"Food": 3000, "Exercise": 10, "Water": 1000, "Sleep": 5, "BMI": 32}
        self.assertEqual(_compute_risk_label(healthy), 0)
        self.assertEqual(_compute_risk_label(risky), 2)


class PageTests(TestCase):
    def setUp(self):
        for day in range(10):
            HealthRecord.objects.create(
                date=datetime.date(2026, 1, 1) + datetime.timedelta(days=day),
                food=2000 + day * 50, exercise=30, water=2500, sleep=7, weight=75, height=175,
            )

    def test_main_pages_load(self):
        for name in ["input", "dashboard", "analysis", "advice", "reminders", "database"]:
            response = self.client.get(reverse(f"health:{name}"))
            self.assertEqual(response.status_code, 200, name)

    def test_delete_requires_post(self):
        record = HealthRecord.objects.first()
        url = reverse("health:delete_record", args=[record.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertFalse(HealthRecord.objects.filter(pk=record.pk).exists())
