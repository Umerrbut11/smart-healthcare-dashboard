from django.db import models

from health.services.utils import calculate_bmi


class HealthRecord(models.Model):
    date = models.DateField(unique=True)
    food = models.FloatField(help_text="Daily food calories")
    exercise = models.FloatField(help_text="Exercise minutes")
    water = models.FloatField(help_text="Water intake in ml")
    sleep = models.FloatField(help_text="Sleep hours")
    weight = models.FloatField(help_text="Weight in kg")
    height = models.FloatField(help_text="Height in cm")
    bmi = models.FloatField(editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date"]
        verbose_name = "Health Record"
        verbose_name_plural = "Health Records"

    def __str__(self):
        return f"{self.date} (BMI: {self.bmi})"

    def save(self, *args, **kwargs):
        self.bmi = calculate_bmi(self.weight, self.height)
        super().save(*args, **kwargs)
