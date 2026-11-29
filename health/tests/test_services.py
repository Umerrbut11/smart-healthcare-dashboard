import datetime
from unittest.mock import patch

import pandas as pd
from django.test import SimpleTestCase

from health.services import ml
from health.services.analysis import analyze_trend, build_advice_lines, predict_risk, summary_cards
from health.services.data import dataframe_from_records
from health.services.ml import compute_risk_label, load_or_train_models, train_risk_model
from health.services.utils import calculate_bmi

from .helpers import BaseTest, add_days


class BmiTests(SimpleTestCase):
    def test_formula(self):
        self.assertEqual(calculate_bmi(70, 175), 22.86)

    def test_zero_height_is_refused(self):
        with self.assertRaises(ValueError):
            calculate_bmi(70, 0)


class TrendTests(SimpleTestCase):
    def week(self, first, second):
        return pd.Series([first] * 7 + [second] * 7)

    def test_needs_three_points(self):
        self.assertEqual(analyze_trend(pd.Series([1, 2]), "Exercise"), "Insufficient data")

    def test_more_exercise_is_improving(self):
        """Bug fix: the old code called any increase 'Worsening', even for exercise and water."""
        self.assertEqual(analyze_trend(self.week(20, 40), "Exercise"), "Improving")
        self.assertEqual(analyze_trend(self.week(2500, 1500), "Water"), "Worsening")

    def test_food_and_sleep_use_the_healthy_range(self):
        self.assertEqual(analyze_trend(self.week(3200, 2600), "Food"), "Improving")   # moving down toward range
        self.assertEqual(analyze_trend(self.week(1800, 1300), "Food"), "Worsening")   # dropping below range
        self.assertEqual(analyze_trend(self.week(5, 7), "Sleep"), "Improving")
        self.assertEqual(analyze_trend(self.week(8, 11), "Sleep"), "Worsening")

    def test_small_changes_are_stable(self):
        self.assertEqual(analyze_trend(self.week(100, 101), "Exercise"), "Stable")


class RiskLabelTests(SimpleTestCase):
    def test_rule(self):
        healthy = {"Food": 2000, "Exercise": 60, "Water": 2500, "Sleep": 7.5, "BMI": 22}
        risky = {"Food": 3000, "Exercise": 10, "Water": 1000, "Sleep": 5, "BMI": 32}
        self.assertEqual(compute_risk_label(healthy), 0)
        self.assertEqual(compute_risk_label(risky), 2)


class ModelTests(BaseTest):
    def test_models_need_five_records(self):
        add_days(self.alice, days=4)
        df = dataframe_from_records(self.alice)
        self.assertEqual(load_or_train_models(df, self.alice), (None, None))

    def test_confidence_is_a_real_probability(self):
        """Bug fix: 'confidence' used to be the rounding error of a regressor (e.g. 6%)."""
        add_days(self.alice, days=10)
        add_days(self.alice, days=10, start=datetime.date(2025, 3, 1), food=3200, exercise=5, water=900, sleep=5)
        df = dataframe_from_records(self.alice)
        model = train_risk_model(df)
        label, confidence = predict_risk(df.iloc[-1], model, return_confidence=True)
        self.assertIn(label, ["Moderate", "High"])
        self.assertGreater(confidence, 0.5)
        self.assertLessEqual(confidence, 1.0)

    def test_one_risk_level_only_still_works(self):
        add_days(self.alice, days=8)
        df = dataframe_from_records(self.alice)
        label, confidence = predict_risk(df.iloc[-1], train_risk_model(df), return_confidence=True)
        self.assertEqual((label, confidence), ("Low", 1.0))

    def test_models_retrain_when_data_changes(self):
        """Bug fix: old models were saved once to disk and never retrained."""
        add_days(self.alice, days=6)
        with patch("health.services.ml.train_bmi_model", wraps=ml.train_bmi_model) as trainer:
            load_or_train_models(dataframe_from_records(self.alice), self.alice)
            load_or_train_models(dataframe_from_records(self.alice), self.alice)
            self.assertEqual(trainer.call_count, 1, "unchanged data uses the cached model")
            add_days(self.alice, days=1, start=datetime.date(2025, 6, 1))
            load_or_train_models(dataframe_from_records(self.alice), self.alice)
            self.assertEqual(trainer.call_count, 2, "new data retrains the model")

    def test_models_are_per_user(self):
        add_days(self.alice, days=6)
        add_days(self.bob, days=6, weight=95)
        with patch("health.services.ml.train_bmi_model", wraps=ml.train_bmi_model) as trainer:
            load_or_train_models(dataframe_from_records(self.alice), self.alice)
            load_or_train_models(dataframe_from_records(self.bob), self.bob)
        self.assertEqual(trainer.call_count, 2, "each user gets a model trained on their own data")


class AdviceTests(BaseTest):
    def test_advice_never_says_exercise_less(self):
        """Bug fix: the old advice said 'Exercise: trend increasing. Aim to decrease'."""
        add_days(self.alice, days=7, exercise=20)
        add_days(self.alice, days=7, start=datetime.date(2025, 2, 1), exercise=60)
        df = dataframe_from_records(self.alice)
        texts = " ".join(a["text"] for a in build_advice_lines(df, df.iloc[-1], None))
        self.assertNotIn("decrease", texts.lower())
        self.assertIn("Great job", texts)

    def test_low_water_gets_a_warning(self):
        add_days(self.alice, days=7, water=1200)
        df = dataframe_from_records(self.alice)
        levels = {a["level"] for a in build_advice_lines(df, df.iloc[-1], None) if "ml" in a["text"]}
        self.assertEqual(levels, {"warn"})

    def test_summary_cards(self):
        add_days(self.alice, days=7, exercise=15)
        cards = {c["metric"]: c for c in summary_cards(dataframe_from_records(self.alice))}
        self.assertEqual(cards["Exercise"]["status"], "under")
        self.assertEqual(cards["Exercise"]["progress"], 50)
        self.assertEqual(cards["Water"]["status"], "good")
