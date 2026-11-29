from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from health.views.advice import advice_view
from health.views.analysis import analysis_view
from health.views.auth import RateLimitedLoginView, signup_view
from health.views.dashboard import chart_data_api, dashboard_view
from health.views.database import database_view, delete_record_view
from health.views.input import input_view
from health.views.reminders import reminders_view

__all__ = [
    "RateLimitedLoginView", "advice_view", "analysis_view", "chart_data_api", "dashboard_view", "database_view",
    "delete_record_view", "home_redirect", "input_view", "reminders_view", "signup_view", "toggle_theme",
]


def home_redirect(request):
    return redirect("health:dashboard")


@require_POST
def toggle_theme(request):
    request.session["dark_mode"] = not request.session.get("dark_mode", False)
    target = request.POST.get("next") or request.META.get("HTTP_REFERER", "")
    # Only go back to a page on this site (stops redirects to other websites).
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        target = "health:dashboard"
    return redirect(target)
