import pandas as pd
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from health.services.analysis import summary_cards
from health.services.constants import METRIC_COLORS, METRIC_UNITS, METRICS
from health.services.data import dataframe_from_records


def _selected(request):
    # Only known metric names are accepted; anything else is ignored.
    asked = request.GET.getlist("metric")
    if not asked:
        return METRICS
    return [m for m in asked if m in METRICS]


def dashboard_view(request):
    df = dataframe_from_records(request.user)
    context = {
        "page_title": "Dashboard",
        "active_nav": "dashboard",
        "metrics": METRICS,
        "record_count": len(df),
        "has_chart_data": not df.empty,
        "cards": summary_cards(df) if not df.empty else [],
        "chart_payload": build_chart_payload(df, METRICS),
        "chart_meta": {"colors": METRIC_COLORS, "units": METRIC_UNITS},
    }
    return render(request, "health/dashboard.html", context)


@require_GET
def chart_data_api(request):
    df = dataframe_from_records(request.user)
    return JsonResponse(build_chart_payload(df, _selected(request)))


def build_chart_payload(df, selected_metrics):
    """Daily values (for short ranges) and weekly averages (for long ranges)."""
    if df.empty:
        return {"labels": [], "series": [], "daily": {"labels": [], "series": []}}
    df_sorted = df.sort_values("Date").set_index("Date")
    weekly = df_sorted.resample("W").mean(numeric_only=True).reset_index()

    def pack(frame):
        series = [{"name": m, "values": [round(float(v), 2) if pd.notna(v) else None for v in frame[m].tolist()]}
                  for m in selected_metrics if m in frame.columns]
        return {"labels": [d.strftime("%Y-%m-%d") for d in frame["Date"]], "series": series}

    result = pack(weekly)
    result["daily"] = pack(df_sorted.reset_index().tail(120))
    return result


# Kept so older imports keep working.
_build_chart_payload = build_chart_payload
