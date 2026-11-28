from django.shortcuts import render

from health.views.mixins import get_health_context


def analysis_view(request):
    context = get_health_context()
    context.update(
        {
            "page_title": "Analysis & Predictions",
            "active_nav": "analysis",
        }
    )
    return render(request, "health/analysis.html", context)
