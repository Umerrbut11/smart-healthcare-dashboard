from django.shortcuts import render

from health.services.analysis import build_advice_lines
from health.views.mixins import get_health_context


def advice_view(request):
    context = get_health_context()
    advice_lines = []

    if not context["df"].empty:
        latest = context["df"].sort_values("Date").iloc[-1]
        advice_lines = build_advice_lines(
            context["df"], latest, context["risk_model"]
        )

    context.update(
        {
            "page_title": "Health Advice",
            "active_nav": "advice",
            "advice_lines": advice_lines,
        }
    )
    return render(request, "health/advice.html", context)
