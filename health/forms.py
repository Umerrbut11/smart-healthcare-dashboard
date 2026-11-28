from django import forms

from health.models import HealthRecord


class HealthEntryForm(forms.ModelForm):
    class Meta:
        model = HealthRecord
        fields = [
            "date",
            "food",
            "exercise",
            "water",
            "sleep",
            "weight",
            "height",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "food": forms.NumberInput(attrs={"class": "form-control", "step": "0.1"}),
            "exercise": forms.NumberInput(attrs={"class": "form-control", "step": "0.1"}),
            "water": forms.NumberInput(attrs={"class": "form-control", "step": "0.1"}),
            "sleep": forms.NumberInput(attrs={"class": "form-control", "step": "0.1"}),
            "weight": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.1", "value": "70"}
            ),
            "height": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.1", "value": "170"}
            ),
        }

    def clean_height(self):
        height = self.cleaned_data["height"]
        if height <= 0:
            raise forms.ValidationError("Height must be greater than zero.")
        return height


class ImportDataForm(forms.Form):
    file = forms.FileField(
        label="Excel or CSV file",
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".csv,.xlsx"}),
    )


class ReminderSettingsForm(forms.Form):
    reminder_time = forms.TimeField(
        label="Reminder time (24h)",
        widget=forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
    )
    enabled = forms.BooleanField(
        label="Enable daily reminder",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    sound_enabled = forms.BooleanField(
        label="Enable notification sound",
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
