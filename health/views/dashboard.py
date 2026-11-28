import json

import pandas as pd
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from health.services.constants import METRIC_COLORS, METRICS
from health.views.mixins import get_health_context


def dashboard_view(request):
    context = get_health_context()
    selected = request.GET.getlist("metric") or METRICS
    chart_payload = _build_chart_payload(context["df"], selected)

    context.update(
        {
            "page_title": "Dashboard",
            "active_nav": "dashboard",
            "metrics": METRICS,
            "selected_metrics": selected,
            "has_chart_data": not context["df"].empty and bool(selected),
            "chart_payload_json": json.dumps(chart_payload),
            "metric_colors_json": json.dumps(METRIC_COLORS),
        }
    )
    return render(request, "health/dashboard.html", context)


@require_GET
def chart_data_api(request):
    context = get_health_context()
    selected = request.GET.getlist("metric") or METRICS
    return JsonResponse(_build_chart_payload(context["df"], selected))


def _build_chart_payload(df, selected_metrics):
    if df.empty:
        return {"labels": [], "series": []}

    df_sorted = df.sort_values("Date").set_index("Date")
    df_weekly = df_sorted.resample("W").mean(numeric_only=True).reset_index()

    labels = [d.strftime("%Y-%m-%d") for d in df_weekly["Date"]]
    series = []
    for metric in selected_metrics:
        if metric not in df_weekly.columns:
            continue
        series.append(
            {
                "name": metric,
                "values": [
                    round(float(v), 2) if pd.notna(v) else None
                    for v in df_weekly[metric].tolist()
                ],
            }
        )
    return {"labels": labels, "series": series}