import logging

import pandas as pd
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from health.forms import HealthEntryForm, ImportDataForm
from health.models import HealthRecord
from health.services.constants import REQUIRED_IMPORT_COLUMNS
from health.services.utils import calculate_bmi
from health.views.mixins import get_health_context

logger = logging.getLogger(__name__)


@require_http_methods(["GET", "POST"])
def input_view(request):
    entry_form = HealthEntryForm()
    import_form = ImportDataForm()

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "submit_entry":
            entry_form = HealthEntryForm(request.POST)
            if entry_form.is_valid():
                entry_form.save()
                messages.success(request, "Entry saved successfully.")
                return redirect("health:input")
            messages.error(request, "Please correct the errors below.")

        elif action == "import_file":
            import_form = ImportDataForm(request.POST, request.FILES)
            if import_form.is_valid():
                uploaded = import_form.cleaned_data["file"]
                try:
                    if uploaded.name.lower().endswith(".csv"):
                        df_import = pd.read_csv(uploaded, encoding="utf-8")
                    else:
                        df_import = pd.read_excel(uploaded, engine="openpyxl")

                    if not all(col in df_import.columns for col in REQUIRED_IMPORT_COLUMNS):
                        messages.error(request, "File is missing required columns.")
                    else:
                        created = 0
                        for _, row in df_import.iterrows():
                            date_value = pd.to_datetime(row["Date"]).date()
                            HealthRecord.objects.update_or_create(
                                date=date_value,
                                defaults={
                                    "food": float(row["Food"]),
                                    "exercise": float(row["Exercise"]),
                                    "water": float(row["Water"]),
                                    "sleep": float(row["Sleep"]),
                                    "weight": float(row["Weight"]),
                                    "height": float(row["Height"]),
                                    "bmi": calculate_bmi(
                                        float(row["Weight"]), float(row["Height"])
                                    ),
                                },
                            )
                            created += 1
                        messages.success(
                            request, f"Imported {created} records successfully."
                        )
                        return redirect("health:input")
                except Exception as exc:
                    logger.error("Import failed: %s", exc)
                    messages.error(request, f"Failed to import data: {exc}")

    context = get_health_context()
    context.update(
        {
            "entry_form": entry_form,
            "import_form": import_form,
            "page_title": "Log Health Data",
            "active_nav": "input",
        }
    )
    return render(request, "health/input.html", context)
