import datetime

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from health.models import HealthRecord
from health.services.constants import VALUE_RANGES


def _number(field, step, placeholder):
    low, high = VALUE_RANGES[field]
    return forms.NumberInput(attrs={"class": "form-control", "step": step, "min": low, "max": high,
                                    "placeholder": placeholder})


class HealthEntryForm(forms.ModelForm):
    class Meta:
        model = HealthRecord
        fields = ["date", "food", "exercise", "water", "sleep", "weight", "height"]
        labels = {"food": "Food (kcal)", "exercise": "Exercise (min)", "water": "Water (ml)",
                  "sleep": "Sleep (hours)", "weight": "Weight (kg)", "height": "Height (cm)"}
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
            "food": _number("food", "1", "e.g. 2100"),
            "exercise": _number("exercise", "1", "e.g. 30"),
            "water": _number("water", "50", "e.g. 2500"),
            "sleep": _number("sleep", "0.5", "e.g. 7.5"),
            "weight": _number("weight", "0.1", "e.g. 70"),
            "height": _number("height", "0.1", "e.g. 170"),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if not self.is_bound:
            self.initial.setdefault("date", timezone.localdate())
            last = HealthRecord.objects.filter(user=user).order_by("-date").first() if user else None
            if last:  # weight and height rarely change, so start from the last values
                self.initial.setdefault("weight", last.weight)
                self.initial.setdefault("height", last.height)

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date > timezone.localdate():
            raise forms.ValidationError("The date cannot be in the future.")
        if date < datetime.date(1900, 1, 1):
            raise forms.ValidationError("Please enter a real date.")
        return date

    def save(self, commit=True):
        """Saving the same day again updates that day instead of failing."""
        data = {f: self.cleaned_data[f] for f in self.Meta.fields if f != "date"}
        record, _ = HealthRecord.objects.update_or_create(user=self.user, date=self.cleaned_data["date"], defaults=data)
        return record

    def validate_unique(self):
        # Handled in save() with update_or_create (one record per user per day).
        pass


class ImportDataForm(forms.Form):
    file = forms.FileField(
        label="Excel or CSV file",
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".csv,.xlsx"}),
    )


class ReminderSettingsForm(forms.Form):
    reminder_time = forms.TimeField(label="Reminder time",
                                    widget=forms.TimeInput(attrs={"type": "time", "class": "form-control"}))
    enabled = forms.BooleanField(label="Enable daily reminder", required=False,
                                 widget=forms.CheckboxInput(attrs={"class": "form-check-input", "role": "switch"}))
    sound_enabled = forms.BooleanField(label="Show a desktop notification", required=False, initial=True,
                                       widget=forms.CheckboxInput(attrs={"class": "form-check-input", "role": "switch"}))


class SignUpForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
        self.fields["username"].help_text = "Letters, numbers and @/./+/-/_ only."
