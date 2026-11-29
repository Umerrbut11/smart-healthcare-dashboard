from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from health.services.constants import VALUE_RANGES
from health.services.utils import calculate_bmi


def _range(field):
    low, high = VALUE_RANGES[field]
    return [MinValueValidator(low), MaxValueValidator(high)]


class HealthRecord(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="health_records")
    date = models.DateField()
    food = models.FloatField(help_text="Daily food calories (kcal)", validators=_range("food"))
    exercise = models.FloatField(help_text="Exercise minutes", validators=_range("exercise"))
    water = models.FloatField(help_text="Water intake in ml", validators=_range("water"))
    sleep = models.FloatField(help_text="Sleep hours", validators=_range("sleep"))
    weight = models.FloatField(help_text="Weight in kg", validators=_range("weight"))
    height = models.FloatField(help_text="Height in cm", validators=_range("height"))
    bmi = models.FloatField(editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date"]
        verbose_name = "Health Record"
        verbose_name_plural = "Health Records"
        constraints = [models.UniqueConstraint(fields=["user", "date"], name="one_record_per_user_per_day")]

    def __str__(self):
        return f"{self.user} {self.date} (BMI: {self.bmi})"

    def save(self, *args, **kwargs):
        self.bmi = calculate_bmi(self.weight, self.height)
        super().save(*args, **kwargs)
