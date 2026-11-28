from django.shortcuts import redirect

from health.views.advice import advice_view
from health.views.analysis import analysis_view
from health.views.dashboard import chart_data_api, dashboard_view
from health.views.database import database_view, delete_record_view
from health.views.input import input_view
from health.views.reminders import reminders_view

__all__ = [
    "advice_view",
    "analysis_view",
    "chart_data_api",
    "dashboard_view",
    "database_view",
    "delete_record_view",
    "home_redirect",
    "input_view",
    "reminders_view",
    "toggle_theme",
]


def home_redirect(request):
    return redirect("health:dashboard")


def toggle_theme(request):
    dark_mode = request.session.get("dark_mode", False)
    request.session["dark_mode"] = not dark_mode
    referrer = request.META.get("HTTP_REFERER")
    if referrer:
        return redirect(referrer)
    return redirect("health:dashboard")
