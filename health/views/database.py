from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from health.models import HealthRecord


def database_view(request):
    records = HealthRecord.objects.filter(user=request.user).order_by("-date")
    query = request.GET.get("q", "").strip()[:7]
    if query:
        records = records.filter(date__startswith=query)  # e.g. "2025-03" shows March 2025
    page = Paginator(records, 25).get_page(request.GET.get("page"))
    return render(request, "health/database.html", {
        "page_title": "My Records", "active_nav": "database", "page": page, "query": query,
        "record_count": HealthRecord.objects.filter(user=request.user).count(),
    })


@require_POST
def delete_record_view(request, record_id):
    # Looking the record up together with the user means nobody can delete another person's data.
    record = get_object_or_404(HealthRecord, pk=record_id, user=request.user)
    date = record.date
    record.delete()
    messages.success(request, f"Record for {date:%d %b %Y} deleted.")
    return redirect("health:database")
